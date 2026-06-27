"""
中国人寿活动报名自动化脚本 (并发版)
conda activate crawlAI && python auto_register_concurrent.py

改动:
  - 降低行间冷却: 1-3 秒 (原 3-8 秒)
  - 4 并发 worker 同时处理
  - 其余功能完全不变
"""

import asyncio
import base64
import csv
import json
import logging
import random
import re
import sys
import threading
import time as _time
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote
from urllib.request import Request, urlopen
from urllib.error import URLError

from playwright.async_api import async_playwright, Page

# ==================== CONFIG ====================
CONFIG = {
    "urls": [
        # 请替换为实际的活動 URL（已脱敏）
        "https://activity.example.com/activitydetail/html/feedbackDetail.html?actId=YOUR_ACT_ID&phone=YOUR_PHONE&salesmenName=YOUR_NAME&opId=YOUR_OP_ID&channel=YOUR_CHANNEL&branchNo=YOUR_BRANCH&deep=1&uniqueId=YOUR_UNIQUE_ID",
    ],
    "name": "",
    "phone": "",
    "use_csv": True,
    "csv_file": str(Path(__file__).parent / "chinese_names_42000.csv"),
    "csv_start_row": 0,
    "csv_max_rows":None,                      # 最大数量
    "csv_progress_file": str(Path(__file__).parent / "logs" / "csv_progress.txt"),
    "captcha_save_path": str(Path(__file__).parent / "captcha" / "captcha.png"),
    "timeout": 30000,
    # "headless": False,
    "headless": True,
    "captcha_mode": "auto",
    "captcha_max_retries": 5,
    "auto_submit": True,
    "submit_texts": ["提交", "立即报名", "确认报名", "确认提交", "提交报名", "确定"],
    "log_file": str(Path(__file__).parent / "logs" / "run_log.txt"),
    "result_csv": str(Path(__file__).parent / "logs" / "run_result.csv"),
    # === 并发参数 ===
    "concurrency": 8,                        # 并发 worker 数量 (i7-11800H/16GB 甜点)
    "cooldown_min": 1.0,                     # 行间冷却下限 (秒)
    "cooldown_max": 3.0,                     # 行间冷却上限 (秒)
}

API_CONFIG = {
    "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
    "api_key": "YOUR_DASHSCOPE_API_KEY",  # 请设置为你的API Key
    "model": "qwen-vl-max",
}

SCREENSHOT_DIR = Path(__file__).parent / "screenshots"


# ==================== HELPERS ====================

def url_label(url: str) -> str:
    name = unquote(re.search(r'salesmenName=([^&]+)', url).group(1)) if 'salesmenName' in url else "?"
    deep = re.search(r'deep=(\d+)', url).group(1) if 'deep' in url else "?"
    return f"{name[:4]}_d{deep}"


class Logger:
    """线程安全的 Logger，支持并发写入结果 CSV"""
    _logger = None
    _result_file = None
    _url_stats = {}
    _lock = threading.Lock()

    @classmethod
    def setup(cls, log_path, result_csv_path):
        cls._result_file = result_csv_path
        cls._url_stats = {}
        cls._logger = logging.getLogger("auto_concurrent")
        cls._logger.setLevel(logging.DEBUG)
        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(logging.Formatter("%(asctime)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))
        cls._logger.addHandler(fh)
        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(logging.INFO)
        ch.setFormatter(logging.Formatter("%(message)s"))
        cls._logger.addHandler(ch)
        if not Path(result_csv_path).exists():
            with open(result_csv_path, "w", encoding="utf-8") as f:
                f.write("时间,姓名,手机号,状态,成功URL,详情,验证码,尝试URL数,重试轮数\n")

    @classmethod
    def info(cls, msg):
        cls._logger and cls._logger.info(msg)

    @classmethod
    def debug(cls, msg):
        cls._logger and cls._logger.debug(msg)

    @classmethod
    def log_result(cls, name, phone, success, detail="", captcha="", url="", url_count=0, retry_count=0):
        """线程安全的结果记录"""
        status = "SUCCESS" if success else "FAIL"
        lbl = url_label(url) if url else "-"
        cls.info(f"[{status}] {name} {phone} | URL: {lbl} | {detail}")
        with cls._lock:
            if cls._result_file:
                with open(cls._result_file, "a", encoding="utf-8") as f:
                    f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S},{name},{phone},"
                            f"{status},{lbl},{detail},{captcha},{url_count},{retry_count}\n")
            if url:
                lbl2 = url_label(url)
                cls._url_stats[lbl2] = cls._url_stats.get(lbl2, 0) + (1 if success else 0)

    @classmethod
    def log_summary(cls, total, success, fail, results):
        cls.info("=" * 60)
        cls.info(f"  共 {total} 条 | 成功 {success} | 失败 {fail}")
        cls.info("=" * 60)
        with cls._lock:
            if cls._url_stats:
                cls.info("  URL 统计:")
                for k, v in sorted(cls._url_stats.items(), key=lambda x: -x[1]):
                    cls.info(f"    {k}: {v} 条")
        cls.info("-" * 60)
        for r in results:
            tag = "+" if r["success"] else "-"
            cls.info(f"  [{tag}] {r['name']} {r['phone']} | {r['detail']}")


# ==================== HUMAN BEHAVIOR ====================

class Human:
    @staticmethod
    async def delay(min_ms=100, max_ms=800):
        await asyncio.sleep((min_ms + (max_ms - min_ms) * random.betavariate(2, 5)) / 1000.0)

    @staticmethod
    async def click(page: Page, locator):
        try:
            await locator.click(force=True, timeout=5000)
        except Exception:
            pass

    @staticmethod
    async def type(page: Page, locator, text: str):
        await locator.focus()
        await Human.delay(150, 400)
        await locator.fill("")
        await Human.delay(50, 150)
        if any(ord(c) > 127 for c in text):
            await page.keyboard.insert_text(text)
            await asyncio.sleep(random.uniform(0.3, 0.8))
        else:
            for ch in text:
                await locator.press(ch)
                await asyncio.sleep(random.uniform(0.04, 0.18))
                if random.random() < 0.1:
                    await asyncio.sleep(random.uniform(0.2, 0.5))

    @staticmethod
    async def scroll(page: Page, n=2):
        for _ in range(random.randint(1, n)):
            d = random.randint(100, 400)
            for _ in range(random.randint(3, 8)):
                await page.mouse.wheel(0, d // random.randint(3, 8))
                await asyncio.sleep(random.uniform(0.03, 0.1))
            await Human.delay(300, 1200)
        if random.random() < 0.4:
            await page.mouse.wheel(0, random.randint(-150, -30))


# ==================== BROWSER ====================

async def new_browser(playwright_obj):
    ua = random.choice([
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    ])
    browser = await playwright_obj.chromium.launch(
        headless=CONFIG["headless"],
        args=["--no-sandbox", "--disable-gpu"],
    )
    context = await browser.new_context(
        viewport={"width": 1366, "height": 768},
        user_agent=ua,
        ignore_https_errors=True,
        locale="zh-CN",
        timezone_id="Asia/Shanghai",
    )
    await context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', { get: () => false });
        window.chrome = { runtime: {}, loadTimes: function(){}, csi: function(){}, app: {} };
    """)
    page = await context.new_page()
    page.on("pageerror", lambda err: None)
    return browser, context, page


# ==================== AI CAPTCHA ====================

def ai_recognize(image_path: str, retries=3) -> str:
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    ext = Path(image_path).suffix.lower().lstrip(".")
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg"}.get(ext, "image/png")
    payload = {
        "model": API_CONFIG["model"],
        "max_tokens": 20,
        "temperature": 0.0,
        "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
            {"type": "text", "text": "识别验证码字符，只返回字符本身，不要解释、空格、标点或引号"},
        ]}],
    }
    for attempt in range(retries):
        try:
            req = Request(API_CONFIG["base_url"], data=json.dumps(payload).encode(),
                          headers={"Content-Type": "application/json",
                                   "Authorization": f"Bearer {API_CONFIG['api_key']}"}, method="POST")
            with urlopen(req, timeout=30) as r:
                res = json.loads(r.read().decode())
            if "choices" in res and res["choices"]:
                return re.sub(r'[\s\n\r"\'`]', '', res["choices"][0]["message"]["content"].strip())
        except Exception as e:
            if attempt < retries - 1:
                _time.sleep((attempt + 1) * 2)
            else:
                raise RuntimeError(f"AI failed: {e}")


# ==================== CSV ====================

def load_completed(result_csv: str) -> set:
    done = set()
    try:
        with open(result_csv, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("状态", "").strip() == "SUCCESS":
                    done.add((r["姓名"].strip(), r["手机号"].strip()))
    except FileNotFoundError:
        pass
    return done


def load_csv(filepath: str, start=0, limit=None, skip_set=None) -> list:
    skip_set = skip_set or set()
    data, skipped = [], 0
    with open(filepath, encoding="utf-8") as f:
        for i, r in enumerate(csv.DictReader(f)):
            if i < start:
                continue
            n, p = r.get("姓名", "").strip(), r.get("手机号", "").strip()
            if not n or not p:
                continue
            if (n, p) in skip_set:
                skipped += 1
                continue
            data.append((n, p, i))
            if limit and len(data) >= limit:
                break
    if skipped:
        Logger.info(f"  [去重] 跳过 {skipped} 条已完成")
    return data


def save_progress(path: str, row: int):
    with open(path, "w") as f:
        f.write(str(row))


def load_progress(path: str) -> int:
    try:
        with open(path) as f:
            return int(f.read().strip())
    except Exception:
        return 0


# ==================== PAGE ACTIONS ====================

async def agree(page: Page) -> bool:
    for s in ["#agree", ".agree-checked", 'div:has-text("已阅读并同意")']:
        try:
            loc = page.locator(s).first
            if await loc.count() > 0:
                if await loc.is_checked():
                    return True
                await Human.scroll(page, 1)
                await Human.click(page, loc)
                return True
        except Exception:
            continue
    return False


async def submit(page: Page) -> bool:
    for t in CONFIG["submit_texts"]:
        for s in [f'button:has-text("{t}")', f'a:has-text("{t}")',
                  'button[type="submit"]', 'input[type="submit"]', '#submit']:
            try:
                loc = page.locator(s).first
                if await loc.count() > 0:
                    await Human.scroll(page, 1)
                    await Human.click(page, loc)
                    return True
            except Exception:
                continue
    return False


# ==================== CORE ====================

async def process_one_url(page: Page, current_url: str, current_name: str,
                          current_phone: str) -> (bool, str, str):
    """对一个URL执行完整流程，返回 (成功, 详情, 验证码)"""
    captcha_code = ""

    # Step 1: Open
    await page.goto(current_url, wait_until="domcontentloaded", timeout=CONFIG["timeout"])
    await Human.delay(2000, 4000)
    await page.wait_for_load_state("networkidle", timeout=CONFIG["timeout"])

    # Step 2: Check for form / click button
    has_form = await page.locator("#list-block").count() > 0

    if not has_form:
        clicked = False
        for s in ['a:has-text("我要报名")', "a.button.button-fill.newColor",
                   'a[style*="#45c473"]', 'a.button:has-text("报名")']:
            try:
                loc = page.locator(s).first
                if await loc.count() > 0:
                    await Human.click(page, loc)
                    clicked = True
                    break
            except Exception:
                continue

        if not clicked:
            body = (await page.text_content("body") or "")[:200]
            return (False, f"no button: {body[:80]}", "")

        await Human.delay(2000, 4000)
        await page.wait_for_load_state("networkidle", timeout=CONFIG["timeout"])
        try:
            await page.wait_for_selector("#list-block", timeout=10000)
            has_form = True
        except Exception:
            body = (await page.text_content("body") or "")[:200]
            if "404" in body or "Not Found" in body:
                return (False, "404 after click", "")
            return (False, f"no form: {body[:80]}", "")

    # Step 3: Fill name + phone
    for sel, val in [('input[placeholder="姓名"]', current_name),
                      ('input[placeholder="手机号码"]', current_phone)]:
        loc = page.locator(sel).first
        if await loc.count() > 0:
            await Human.type(page, loc, val)

    # Step 4: Captcha loop
    captcha_img = page.locator(".imageCode img.showImageCode").first
    captcha_input = page.locator("input.imageCodeInput").first

    for round_num in range(CONFIG["captcha_max_retries"]):
        # Download
        src = await captcha_img.get_attribute("src")
        if src and src.startswith("data:image/"):
            b64 = re.sub(r"^data:image/\w+;base64,", "", src)
            with open(CONFIG["captcha_save_path"], "wb") as f:
                f.write(base64.b64decode(b64))
        elif src and src.startswith("http"):
            r = await page.request.get(src)
            with open(CONFIG["captcha_save_path"], "wb") as f:
                f.write(await r.body())
        else:
            await captcha_img.screenshot(path=CONFIG["captcha_save_path"])

        # Recognize
        try:
            captcha_code = ai_recognize(CONFIG["captcha_save_path"])
            if not captcha_code or len(captcha_code) < 3:
                await Human.click(page, captcha_img)
                await Human.delay(1000, 2000)
                continue
        except Exception as e:
            Logger.debug(f"  AI: {e}")
            await Human.click(page, captcha_img)
            await Human.delay(1000, 2000)
            continue

        # Fill captcha
        await captcha_input.wait_for(state="visible", timeout=3000)
        await Human.type(page, captcha_input, captcha_code)

        # Agree + Submit
        if not CONFIG["auto_submit"]:
            return (True, "manual", captcha_code)

        await agree(page)
        await Human.delay(300, 800)

        if not await submit(page):
            return (False, "no submit btn", captcha_code)

        # Check result
        await Human.delay(1500, 3000)
        body = await page.text_content("body") or ""
        err_kw = ["验证码错误", "验证码不正确", "验证码输入错误", "验证码有误", "图形验证码错误", "请重新输入"]
        if any(kw in body for kw in err_kw):
            await Human.click(page, captcha_img)
            await Human.delay(1000, 2000)
            continue
        if any(kw in body for kw in ["成功", "已报名", "报名成功", "提交成功", "恭喜"]):
            return (True, "success", captcha_code)
        return (True, "submitted", captcha_code)

    return (False, "captcha exhausted", captcha_code)


# ==================== CONCURRENT WORKER ====================

class SharedState:
    """并发 worker 间共享的状态"""
    def __init__(self, urls):
        self.url_counts = {url_label(u): 0 for u in urls}
        self.success = 0
        self.fail = 0
        self.results = []
        self.max_csv_line = -1
        self.lock = asyncio.Lock()


async def worker(worker_id: int, playwright_obj, queue: asyncio.Queue,
                 state: SharedState, urls: list, total: int):
    """
    并发 worker：从队列取人 → 依次尝试 URL → 记录结果 → 循环
    """
    while True:
        # 取下一人
        try:
            person_name, person_phone, csv_line = queue.get_nowait()
        except asyncio.QueueEmpty:
            break

        Logger.info(f"\n{'='*50}")
        Logger.info(f"  [W{worker_id}] {person_name} {person_phone}  (队列剩余 ~{queue.qsize()})")
        Logger.info(f"{'='*50}")

        # 获取 URL 排序（加锁读 url_counts）
        async with state.lock:
            sorted_urls = sorted(urls, key=lambda u: state.url_counts.get(url_label(u), 0))

        Logger.info(f"  URL: {' → '.join([f'{url_label(u)}({state.url_counts.get(url_label(u),0)})' for u in sorted_urls])}")

        row_success = False
        captcha_code = ""

        for url_idx, current_url in enumerate(sorted_urls):
            if row_success:
                break

            Logger.debug(f"  [W{worker_id}][{url_label(current_url)}] trying...")
            browser, context, page = await new_browser(playwright_obj)
            try:
                ok, detail, captcha_code = await process_one_url(
                    page, current_url, person_name, person_phone)
                if ok:
                    row_success = True
                    async with state.lock:
                        state.url_counts[url_label(current_url)] = \
                            state.url_counts.get(url_label(current_url), 0) + 1
                        state.success += 1
                    Logger.log_result(person_name, person_phone, True,
                                     detail=detail, captcha=captcha_code or "?",
                                     url=current_url, url_count=url_idx + 1)
                    async with state.lock:
                        state.results.append({"name": person_name, "phone": person_phone,
                                              "success": True, "detail": detail})
                        if csv_line > state.max_csv_line:
                            state.max_csv_line = csv_line
                            save_progress(CONFIG["csv_progress_file"], csv_line + 1)
                else:
                    Logger.debug(f"  [W{worker_id}][{url_label(current_url)}] {detail}")
            except Exception as e:
                Logger.debug(f"  [W{worker_id}][{url_label(current_url)}] err: {e}")
            finally:
                await browser.close()

            if not row_success and url_idx < len(sorted_urls) - 1:
                await asyncio.sleep(random.uniform(1, 3))

        if not row_success:
            async with state.lock:
                state.fail += 1
            Logger.log_result(person_name, person_phone, False, detail="all URLs exhausted")
            async with state.lock:
                state.results.append({"name": person_name, "phone": person_phone,
                                       "success": False, "detail": "all URLs"})

        queue.task_done()

        # 行间冷却
        cooldown = random.uniform(CONFIG["cooldown_min"], CONFIG["cooldown_max"])
        await asyncio.sleep(cooldown)


# ==================== MAIN ====================

async def main():
    # Dirs
    for d in ["screenshots", "captcha", "logs"]:
        Path(__file__).parent.joinpath(d).mkdir(parents=True, exist_ok=True)
    Logger.setup(CONFIG["log_file"], CONFIG["result_csv"])

    # CSV data
    completed = load_completed(CONFIG["result_csv"])
    csv_rows = []
    if CONFIG.get("use_csv"):
        csv_rows = load_csv(CONFIG["csv_file"], start=CONFIG.get("csv_start_row", 0),
                           limit=CONFIG.get("csv_max_rows"), skip_set=completed)
        saved = load_progress(CONFIG["csv_progress_file"])
        if saved > CONFIG.get("csv_start_row", 0):
            csv_rows = load_csv(CONFIG["csv_file"], start=saved,
                               limit=CONFIG.get("csv_max_rows"), skip_set=completed)
    if not csv_rows:
        csv_rows = [("示例姓名", "13800138000", -1)]

    urls = CONFIG["urls"]
    total = len(csv_rows)
    state = SharedState(urls)
    concurrency = min(CONFIG["concurrency"], total)  # v3: 移除 URL 数量硬限制

    Logger.info("=" * 60)
    Logger.info(f"  中国人寿活动报名自动化脚本 (并发版)")
    Logger.info(f"  数据量: {total} 条 | URL 池: {len(urls)} 个 | 并发: {concurrency}")
    Logger.info(f"  冷却: {CONFIG['cooldown_min']}-{CONFIG['cooldown_max']}s")
    Logger.info("=" * 60)

    # API check
    if CONFIG["captcha_mode"] == "auto":
        Logger.info("[预检] API...")
        try:
            p = {"model": API_CONFIG["model"], "max_tokens": 5, "messages": [{"role": "user", "content": "OK"}]}
            r = Request(API_CONFIG["base_url"], data=json.dumps(p).encode(),
                       headers={"Content-Type": "application/json",
                                "Authorization": f"Bearer {API_CONFIG['api_key']}"}, method="POST")
            with urlopen(r, timeout=15) as resp:
                Logger.info("  API OK" if "choices" in json.loads(resp.read()) else "  API WARN")
        except Exception as e:
            Logger.info(f"  API FAIL: {e}")

    # 填充任务队列
    queue = asyncio.Queue()
    for row in csv_rows:
        await queue.put(row)

    # 启动并发 worker
    async with async_playwright() as p:
        workers = [
            asyncio.create_task(worker(i, p, queue, state, urls, total))
            for i in range(concurrency)
        ]
        await asyncio.gather(*workers)

    Logger.log_summary(total, state.success, state.fail, state.results)


if __name__ == "__main__":
    import time
    t1 = time.time()
    asyncio.run(main())
    print(f'总耗时：{round(time.time()-t1, 1)}s')
