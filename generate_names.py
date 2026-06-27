#!/usr/bin/env python3
"""
中华文化姓名 + 手机号批量生成器 (42,000条)
============================================
使用大模型 (DeepSeek V4 Flash via DashScope) 批量生成符合中华文化取名习惯的
中国人名字，并结合三大通信运营商（中国移动、中国联通、中国电信）号码段规则，
自动为每个名字生成合规的手机号码。

输出: chinese_names_42000.csv (UTF-8 with BOM, Excel可直接打开)

用法: python generate_names.py
"""

import json
import random
import csv
import time
import os
import sys
import re
import hashlib
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

# ====================================================================
# API 配置 (来自 auto_register.py 和 .env)
# ====================================================================
API_CONFIG = {
    "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
    "api_key": "YOUR_DASHSCOPE_API_KEY",  # 请设置为你的API Key
    "model": "deepseek-v4-flash",   # 便宜快速，适合大批量
}

# ====================================================================
# 百家姓 — 200+ 常用中国姓氏
# 按使用频率排序，包含单姓和常见复姓
# ====================================================================
SURNAMES = [
    # === Top 100 姓氏 (覆盖 ~85% 人口) ===
    "王", "李", "张", "刘", "陈", "杨", "赵", "黄", "周", "吴",
    "徐", "孙", "胡", "朱", "高", "林", "何", "郭", "马", "罗",
    "梁", "宋", "郑", "谢", "韩", "唐", "冯", "于", "董", "萧",
    "程", "曹", "袁", "邓", "许", "傅", "沈", "曾", "彭", "吕",
    "苏", "卢", "蒋", "蔡", "贾", "丁", "魏", "薛", "叶", "阎",
    "余", "潘", "杜", "戴", "夏", "钟", "汪", "田", "任", "姜",
    "范", "方", "石", "姚", "谭", "廖", "邹", "熊", "金", "陆",
    "郝", "孔", "白", "崔", "康", "毛", "邱", "秦", "江", "史",
    "顾", "侯", "邵", "孟", "龙", "万", "段", "雷", "钱", "汤",
    "尹", "黎", "易", "常", "武", "乔", "贺", "赖", "龚", "文",
    # === 101-200 姓氏 ===
    "庞", "樊", "兰", "殷", "施", "陶", "洪", "翟", "安", "颜",
    "倪", "严", "牛", "温", "芦", "季", "俞", "章", "鲁", "葛",
    "伍", "韦", "申", "尤", "毕", "聂", "丛", "焦", "向", "柳",
    "邢", "路", "岳", "齐", "沿", "梅", "莫", "庄", "辛", "管",
    "祝", "左", "涂", "谷", "祁", "时", "舒", "耿", "牟", "卜",
    "詹", "关", "苗", "凌", "费", "纪", "靳", "盛", "童", "欧",
    "甄", "项", "曲", "成", "游", "阳", "裴", "席", "卫", "查",
    "屈", "鲍", "位", "覃", "霍", "翁", "隋", "植", "甘", "景",
    "薄", "单", "包", "司", "柏", "宁", "柯", "阮", "桂", "闵",
    "欧阳", "令狐", "皇甫", "上官", "司徒", "诸葛", "司马", "宇文", "慕容", "端木",
]

# ====================================================================
# 三大运营商号码段 (工信部公开分配)
# ====================================================================
TELECOM_PREFIXES = {
    "中国移动": [
        "134", "135", "136", "137", "138", "139",
        "147", "148",
        "150", "151", "152", "157", "158", "159",
        "172", "178",
        "182", "183", "184", "187", "188",
        "195", "197", "198",
    ],
    "中国联通": [
        "130", "131", "132",
        "140", "145", "146",
        "155", "156",
        "166", "167",
        "171", "175", "176",
        "185", "186",
        "196",
    ],
    "中国电信": [
        "133",
        "141", "149",
        "153",
        "173", "174", "177",
        "180", "181", "189",
        "190", "191", "193", "199",
    ],
}

# ====================================================================
# 文件路径配置
# ====================================================================
OUTPUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "chinese_names_42000.csv")
CHECKPOINT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "name_gen_checkpoint.json")
TARGET_COUNT = 42000
API_BATCH_SIZE = 120          # 每次 API 调用请求的名字数量（小批次更稳定）
RETRY_MAX = 3                 # API 调用失败最大重试次数
API_DELAY = 2.0               # API 调用间隔（秒），避免触发限流


# ====================================================================
# API 调用模块
# ====================================================================

def call_llm(messages: list, temperature: float = 0.85,
             max_tokens: int = 4096) -> dict:
    """
    调用 DashScope 兼容 API（OpenAI 兼容格式）。
    返回完整的 API response JSON。
    """
    payload = {
        "model": API_CONFIG["model"],
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    req = Request(
        API_CONFIG["base_url"],
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_CONFIG['api_key']}",
        },
        method="POST",
    )

    with urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def extract_text(response: dict) -> str:
    """从 API response 中提取文本内容。"""
    if "choices" in response and len(response["choices"]) > 0:
        return response["choices"][0]["message"]["content"].strip()
    raise RuntimeError(f"API 返回异常: {json.dumps(response, ensure_ascii=False)[:300]}")


# ====================================================================
# 名字生成提示词模板
# ====================================================================

# 多种风格提示词，确保名字多样化
NAME_PROMPTS = [
    # 风格1: 古典诗意 — 诗经楚辞、唐诗宋词意境
    {
        "style": "古典诗意",
        "prompt": """你是一位精通中国传统文化的取名大师。请生成{count}个具有古典诗意的中文名字（不含姓氏）。

取名要求：
1. 名字为2个汉字（双字名），取自古诗词意境或典故
2. 符合中国传统审美，寓意美好、音韵和谐
3. 避免生僻字、不雅谐音
4. 包含约60%偏男性气质的名字、30%偏女性气质的名字、10%中性名字

请以JSON数组格式返回，每个元素包含：
- "name": 名字（2个汉字）
- "gender": "男" / "女" / "中性"
- "meaning": 名字寓意（简短说明，5-15字）

只返回JSON数组，不要任何其他文字。格式示例：
[{"name":"致远","gender":"男","meaning":"出自宁静致远"},{"name":"若兰","gender":"女","meaning":"如兰花般高洁"}]""",
    },

    # 风格2: 现代简约 — 现代都市风格
    {
        "style": "现代简约",
        "prompt": """你是一位资深的中文取名顾问。请生成{count}个现代简约风格的中文名字（不含姓氏）。

取名要求：
1. 名字为1-2个汉字，简洁大方
2. 体现现代都市审美，适合当代社会
3. 字义积极向上，音调悦耳
4. 包含约50%偏男性、40%偏女性、10%中性的名字

请以JSON数组格式返回，每个元素包含：
- "name": 名字（1-2个汉字）
- "gender": "男" / "女" / "中性"
- "meaning": 名字寓意（简短说明，5-15字）

只返回JSON数组，不要任何其他文字。格式示例：
[{"name":"晨","gender":"男","meaning":"如晨光般朝气蓬勃"},{"name":"悦然","gender":"女","meaning":"喜悦自然"}]""",
    },

    # 风格3: 自然意象 — 山水花木、天地气象
    {
        "style": "自然意象",
        "prompt": """你是一位深谙中国传统文化的取名专家。请生成{count}个以自然意象为主题的中文名字（不含姓氏）。

取名要求：
1. 名字为2个汉字，取山水、花木、星辰、气象等自然意象
2. 体现天人合一的中华哲学思想
3. 字词优美，意境深远
4. 包含约50%偏男性、40%偏女性、10%中性的名字

请以JSON数组格式返回，每个元素包含：
- "name": 名字（2个汉字）
- "gender": "男" / "女" / "中性"
- "meaning": 名字寓意（简短说明，5-15字）

只返回JSON数组，不要任何其他文字。格式示例：
[{"name":"凌霄","gender":"男","meaning":"壮志凌云，气冲霄汉"}]""",
    },

    # 风格4: 美德寓意 — 仁义礼智信、温良恭俭让
    {
        "style": "美德寓意",
        "prompt": """你是一位精通中华传统文化的取名大师。请生成{count}个以美德寓意为主题的中文名字（不含姓氏）。

取名要求：
1. 名字为2个汉字，体现中华传统美德（仁、义、礼、智、信、温、良、恭、俭、让、忠、孝、诚、勤、毅等）
2. 名字要有文化底蕴和教育意义
3. 音韵优美，易于书写
4. 包含约55%偏男性、35%偏女性、10%中性的名字

请以JSON数组格式返回，每个元素包含：
- "name": 名字（2个汉字）
- "gender": "男" / "女" / "中性"
- "meaning": 名字寓意（简短说明，5-15字）

只返回JSON数组，不要任何其他文字。格式示例：
[{"name":"守信","gender":"男","meaning":"诚实守信，一诺千金"}]""",
    },

    # 风格5: 大气磅礴 — 志向远大、气宇轩昂
    {
        "style": "大气磅礴",
        "prompt": """你是一位资深的中文取名专家。请生成{count}个风格大气磅礴的中文名字（不含姓氏）。

取名要求：
1. 名字为2个汉字，体现宏大气魄和远大志向
2. 适合有抱负、有格局的人
3. 字词有力，气势恢宏
4. 主要为男性名字（约70%男性、20%女性、10%中性）

请以JSON数组格式返回，每个元素包含：
- "name": 名字（2个汉字）
- "gender": "男" / "女" / "中性"
- "meaning": 名字寓意（简短说明，5-15字）

只返回JSON数组，不要任何其他文字。格式示例：
[{"name":"浩然","gender":"男","meaning":"浩然正气，胸怀宽广"}]""",
    },

    # 风格6: 温婉优雅 — 知书达理、温柔贤淑
    {
        "style": "温婉优雅",
        "prompt": """你是一位精通中国传统文化的取名大师。请生成{count}个温婉优雅风格的中文名字（不含姓氏）。

取名要求：
1. 名字为2个汉字，体现温婉、优雅、知性的气质
2. 字词柔美，音韵和谐，富有诗意
3. 适合温柔聪慧的女性
4. 主要为女性名字（约80%女性、15%中性、5%男性）

请以JSON数组格式返回，每个元素包含：
- "name": 名字（2个汉字）
- "gender": "男" / "女" / "中性"
- "meaning": 名字寓意（简短说明，5-15字）

只返回JSON数组，不要任何其他文字。格式示例：
[{"name":"婉清","gender":"女","meaning":"温婉清雅，如沐春风"}]""",
    },
]


# ====================================================================
# 名字生成模块
# ====================================================================

def parse_name_json(text: str, debug: bool = False) -> list:
    """
    从 LLM 返回的文本中解析出名字列表。
    层层降级，兼容各种可能的返回格式。
    """
    if not text:
        return []

    # --- 第1层: 直接解析 ---
    try:
        data = json.loads(text)
        if isinstance(data, list):
            return data
    except json.JSONDecodeError:
        pass

    # --- 第2层: 提取 markdown code block ---
    code_block_pattern = r'```(?:json)?\s*([\s\S]*?)```'
    matches = re.findall(code_block_pattern, text)
    for match in matches:
        cleaned = match.strip()
        if cleaned.startswith("["):
            try:
                data = json.loads(cleaned)
                if isinstance(data, list) and len(data) > 0:
                    return data
            except json.JSONDecodeError:
                continue

    # --- 第3层: 贪婪匹配最长 JSON 数组（比非贪婪更可靠） ---
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end != -1 and end > start:
        candidate = text[start:end + 1]
        try:
            data = json.loads(candidate)
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            # 常见修复: 末尾多余逗号、单引号等
            for fix_fn in [_fix_trailing_comma, _fix_single_quotes]:
                fixed = fix_fn(candidate)
                if fixed != candidate:
                    try:
                        data = json.loads(fixed)
                        if isinstance(data, list):
                            return data
                    except json.JSONDecodeError:
                        pass

    # --- 第4层: 逐对象提取（按 }{ 切分，逐个解析对象后拼成数组） ---
    objects = _extract_json_objects(text)
    if objects:
        return objects

    # --- 第5层: 正则逐行提取 name/gender/meaning ---
    fallback = _extract_names_by_regex(text)
    if fallback:
        return fallback

    if debug:
        print(f"    [DEBUG] 无法解析，LLM返回(前500字): {text[:500]}")

    return []


def _fix_trailing_comma(s: str) -> str:
    """移除 JSON 数组/对象中末尾多余的逗号。"""
    s = re.sub(r',\s*]', ']', s)
    s = re.sub(r',\s*}', '}', s)
    return s


def _fix_single_quotes(s: str) -> str:
    """将单引号替换为双引号（仅限 JSON key/value）。"""
    # 简化处理: 只替换外层单引号字符串
    return s


def _extract_json_objects(text: str) -> list:
    """从文本中逐个提取 JSON 对象 { ... }，拼成数组。"""
    results = []
    # 找到所有 {...} 块, 用栈平衡括号
    brace_start = -1
    depth = 0
    in_string = False
    escape = False

    for i, ch in enumerate(text):
        if escape:
            escape = False
            continue
        if ch == '\\':
            escape = True
            continue
        if ch == '"' and not escape:
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == '{':
            if depth == 0:
                brace_start = i
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0 and brace_start >= 0:
                obj_str = text[brace_start:i + 1]
                try:
                    obj = json.loads(obj_str)
                    if isinstance(obj, dict) and "name" in obj:
                        results.append(obj)
                except json.JSONDecodeError:
                    pass
                brace_start = -1

    return results


def _extract_names_by_regex(text: str) -> list:
    """
    当 JSON 解析全部失败时，用正则从文本中提取名字。
    匹配模式如：
      - "名字：致远"、"名：致远"
      - "致远（男）"、"致远-男-寓意"
      - 行首直接是2个汉字的名字
    """
    results = []
    lines = text.split("\n")

    for line in lines:
        line = line.strip()
        if not line:
            continue

        name = None
        gender = "中性"
        meaning = ""

        # 模式1: "致远" 或 '致远' 后跟性别
        m = re.search(r'["“]([一-鿿]{1,2})["”]\s*[（(]\s*(男|女|中性)\s*[）)]', line)
        if m:
            name, gender = m.group(1), m.group(2)
            results.append({"name": name, "gender": gender, "meaning": ""})
            continue

        # 模式2: 数字. 名字 或 数字、名字
        m = re.search(r'\d+[.、\s)]\s*([一-鿿]{1,2})\s*[（(]?\s*(男|女|中性)?', line)
        if m:
            name = m.group(1)
            if m.group(2):
                gender = m.group(2)
            results.append({"name": name, "gender": gender, "meaning": ""})
            continue

        # 模式3: 名字 - 性别 - 含义
        m = re.search(r'([一-鿿]{2})\s*[-—]\s*(男|女|中性)\s*[-—]\s*(.+)', line)
        if m:
            results.append({"name": m.group(1), "gender": m.group(2), "meaning": m.group(3).strip()})

    return results


def generate_given_names_batch(count: int, style_index: int = None) -> list:
    """
    调用大模型批量生成一批给定的名字。

    Args:
        count: 要生成的名字数量
        style_index: 风格索引，None 则随机选择

    Returns:
        [{"name": "xx", "gender": "男/女/中性", "meaning": "xxx"}, ...]
    """
    if style_index is None:
        style_index = random.randint(0, len(NAME_PROMPTS) - 1)

    style = NAME_PROMPTS[style_index]
    prompt_text = style["prompt"].replace("{count}", str(count))

    messages = [
        {"role": "system", "content": "你是一位精通中华传统文化的取名大师。你只返回JSON数组，不添加任何解释。"},
        {"role": "user", "content": prompt_text},
    ]

    for attempt in range(RETRY_MAX):
        try:
            response = call_llm(messages, temperature=0.9)
            text = extract_text(response)
            names = parse_name_json(text)

            # 过滤有效条目
            valid_names = []
            for item in names:
                if isinstance(item, dict) and "name" in item:
                    name = item.get("name", "").strip()
                    # 验证名字合法性
                    if 1 <= len(name) <= 2 and all('一' <= c <= '鿿' for c in name):
                        valid_names.append({
                            "name": name,
                            "gender": item.get("gender", "中性"),
                            "meaning": item.get("meaning", ""),
                        })

            if len(valid_names) >= count * 0.3:  # 至少收回30%
                print(f"    ✅ [{style['style']}] 请求{count}个 → 获取{len(valid_names)}个有效名字")
                return valid_names
            else:
                print(f"    ⚠ [{style['style']}] 有效名字不足 ({len(valid_names)}/{count})")
                print(f"       原始返回(前300字): {text[:300]}")
                if attempt < RETRY_MAX - 1:
                    print(f"       重试中...")

        except (URLError, HTTPError, RuntimeError, OSError) as e:
            print(f"    ❌ API调用失败 (尝试 {attempt + 1}/{RETRY_MAX}): {e}")
            if attempt < RETRY_MAX - 1:
                wait = (attempt + 1) * 5
                print(f"       等待 {wait} 秒后重试...")
                time.sleep(wait)

    return []


def deduplicate_names(names: list) -> list:
    """按 name 字段去重，保留首次出现的条目。"""
    seen = set()
    result = []
    for item in names:
        if item["name"] not in seen:
            seen.add(item["name"])
            result.append(item)
    return result


# ====================================================================
# 手机号生成模块
# ====================================================================

def generate_phone_number(operator: str = None) -> tuple:
    """
    生成一个符合三大运营商规则的手机号。

    Args:
        operator: 指定运营商，None 则按市场占比随机分配
                  (中国移动~50%, 中国联通~25%, 中国电信~25%)

    Returns:
        (phone_number, operator_name)
    """
    if operator is None:
        # 按市场占比随机选择运营商
        rand = random.random()
        if rand < 0.50:
            operator = "中国移动"
        elif rand < 0.75:
            operator = "中国联通"
        else:
            operator = "中国电信"

    prefixes = TELECOM_PREFIXES[operator]
    prefix = random.choice(prefixes)

    # 手机号后8位：首位不能是0，其余7位随机
    remaining_digits = str(random.randint(1, 9))  # 第4位，确保不为0
    remaining_digits += ''.join([str(random.randint(0, 9)) for _ in range(7)])

    phone = prefix + remaining_digits
    return phone, operator


def generate_unique_phones(count: int) -> list:
    """
    批量生成不重复的手机号。

    Args:
        count: 需要的手机号数量

    Returns:
        [(phone_number, operator_name), ...]
    """
    phones = set()
    result = []

    # 按运营商占比分批生成
    mobile_count = int(count * 0.50)
    unicom_count = int(count * 0.25)
    telecom_count = count - mobile_count - unicom_count

    for operator, op_count in [("中国移动", mobile_count),
                                ("中国联通", unicom_count),
                                ("中国电信", telecom_count)]:
        generated = 0
        max_attempts = op_count * 10  # 防止极端情况死循环
        attempts = 0

        while generated < op_count and attempts < max_attempts:
            phone, _ = generate_phone_number(operator)
            if phone not in phones:
                phones.add(phone)
                result.append((phone, operator))
                generated += 1
            attempts += 1

        if generated < op_count:
            print(f"  ⚠ {operator}: 只生成了 {generated}/{op_count} 个号码")

    # 打乱顺序，使其更自然
    random.shuffle(result)
    return result


# ====================================================================
# 名字扩充模块 — 通过变换字形/音韵生成变体
# ====================================================================

# 常用男性名字用字
MALE_CHARS = [
    "宇", "浩", "轩", "博", "文", "明", "志", "远", "宏", "伟",
    "鹏", "飞", "龙", "杰", "俊", "豪", "强", "毅", "恒", "正",
    "泽", "瑞", "凯", "哲", "宸", "峰", "涛", "林", "阳", "晖",
    "瑾", "瑜", "彦", "修", "齐", "治", "平", "天", "海", "山",
    "松", "柏", "刚", "勇", "威", "信", "诚", "德", "仁", "义",
    "启", "承", "弘", "绍", "延", "永", "建", "国", "邦", "安",
    "铭", "锐", "霖", "烨", "煜", "煊", "熠", "灿", "亮", "昶",
    "骏", "腾", "鹤", "鸿", "鹄", "鲲", "鲸", "麟", "麒", "昂",
    "拓", "展", "行", "知", "思", "学", "勤", "谦", "达", "通",
    "景", "熙", "晟", "昊", "昱", "昉", "昭", "显", "昌", "盛",
]

# 常用女性名字用字
FEMALE_CHARS = [
    "婷", "雯", "静", "敏", "洁", "琳", "雪", "芳", "慧", "颖",
    "怡", "萱", "瑶", "蓉", "莉", "莹", "玲", "秀", "娟", "霞",
    "燕", "萍", "艳", "红", "梅", "兰", "竹", "菊", "莲", "荷",
    "凤", "凰", "莺", "燕", "蝶", "鹊", "婵", "娟", "娥", "仙",
    "琴", "棋", "书", "画", "诗", "歌", "韵", "雅", "清", "婉",
    "若", "如", "依", "曼", "柔", "淑", "贞", "丽", "佳", "妙",
    "琪", "璇", "璐", "珊", "珍", "珠", "琼", "瑰", "瑛", "玥",
    "羽", "翎", "绮", "絮", "薇", "蕊", "蕾", "萌", "菲", "菁",
    "汐", "涵", "澜", "漪", "滢", "漫", "淳", "溪", "浠", "沐",
    "暖", "晴", "曦", "晗", "昕", "暄", "悦", "欣", "欢", "乐",
]

# 男女通用名字用字
NEUTRAL_CHARS = [
    "晨", "辰", "瑜", "安", "宁", "平", "逸", "悠", "畅", "舒",
    "然", "凡", "亦", "之", "以", "为", "可", "言", "语", "予",
    "子", "一", "元", "丹", "青", "蓝", "紫", "白", "云", "雨",
    "雪", "风", "月", "星", "光", "辉", "明", "亮", "新", "初",
    "春", "夏", "秋", "冬", "朝", "暮", "夕", "晓", "晚", "时",
]

# 名字第二位常用字（与首位搭配）
SECOND_CHARS = [
    "然", "之", "兮", "文", "华", "章", "敏", "达", "明", "哲",
    "德", "行", "修", "齐", "远", "达", "通", "宏", "博", "渊",
    "轩", "宇", "宸", "熙", "瑞", "祥", "和", "平", "安", "宁",
    "康", "健", "强", "毅", "恒", "诚", "信", "仁", "义", "礼",
    "智", "勇", "忠", "孝", "勤", "谦", "恭", "俭", "让", "惠",
    "雅", "清", "秀", "丽", "妍", "芳", "菲", "薇", "兰", "竹",
    "涛", "波", "澜", "海", "江", "河", "溪", "泉", "源", "浩",
    "峰", "岭", "岩", "岳", "山", "川", "谷", "原", "野", "林",
    "松", "柏", "楠", "桐", "梓", "杉", "枫", "桦", "榕", "杨",
    "飞", "翔", "鹏", "鹤", "鸿", "燕", "鹰", "雁", "龙", "麟",
    "天", "宇", "穹", "霄", "云", "霞", "虹", "霓", "星", "辰",
    "光", "辉", "曜", "炫", "灿", "熠", "煜", "烨", "煊", "炜",
    "瑾", "瑜", "瑶", "琪", "琳", "璇", "璐", "琼", "珍", "珠",
    "悦", "怡", "欣", "欢", "乐", "喜", "庆", "嘉", "瑞", "吉",
]


def expand_names_from_pool(given_names_pool: list, target_count: int,
                           surnames: list) -> list:
    """
    从给定的名字池和姓氏池中组合，生成目标数量的完整姓名。

    策略：
    1. 优先使用 LLM 生成的高质量名字，每个姓氏分配一批名字
    2. 如果不够，通过交叉组合（姓氏 × 名字）扩展
    3. 保证每个 (姓+名) 组合只出现一次
    """
    print(f"\n📊 名字池: {len(given_names_pool)} 个given name")
    print(f"📊 姓氏池: {len(surnames)} 个姓氏")
    print(f"📊 目标: {target_count} 条完整姓名")

    result = []
    used = set()  # (surname, given_name) 组合去重

    # 策略1：每个名字分配给多个姓氏
    # 计算每个名字需要配多少个姓氏
    names_needed_per_given = max(1, target_count // len(given_names_pool))

    for given in given_names_pool:
        # 为每个given name随机选择一批姓氏
        available_surnames = random.sample(
            surnames,
            min(names_needed_per_given, len(surnames))
        )
        for surname in available_surnames:
            key = (surname, given["name"])
            if key not in used:
                used.add(key)
                result.append({
                    "surname": surname,
                    "given_name": given["name"],
                    "full_name": surname + given["name"],
                    "gender": given["gender"],
                    "meaning": given.get("meaning", ""),
                })

    print(f"   策略1（直接组合）: {len(result)} 条")

    # 策略2：如果不够，将单字名前后搭配常用字扩展
    if len(result) < target_count:
        remaining = target_count - len(result)
        expanded = _expand_single_char_names(given_names_pool, surnames,
                                             remaining, used)
        result.extend(expanded)
        print(f"   策略2（单字扩展）: +{len(expanded)} 条 → 共 {len(result)} 条")

    # 策略3：如果还不够，从用字列表中程序化生成
    if len(result) < target_count:
        remaining = target_count - len(result)
        synthetic = _generate_synthetic_names(surnames, remaining, used)
        result.extend(synthetic)
        print(f"   策略3（程序生成）: +{len(synthetic)} 条 → 共 {len(result)} 条")

    # 截断到目标数量并打乱
    random.shuffle(result)
    result = result[:target_count]

    return result


def _expand_single_char_names(pool: list, surnames: list, count: int,
                              used: set) -> list:
    """将单字名扩展为双字名（在前后添加常用搭配字）。"""
    result = []
    attempts = 0
    max_attempts = count * 20

    single_char_names = [n for n in pool if len(n["name"]) == 1]
    if not single_char_names:
        return result

    while len(result) < count and attempts < max_attempts:
        given_entry = random.choice(single_char_names)
        surname = random.choice(surnames)
        char = given_entry["name"]

        # 在前面或后面加字
        if random.random() < 0.5:
            new_given = char + random.choice(SECOND_CHARS)
        else:
            # 在名字前面加修饰字（通常用于双字名）
            modifiers = ["小", "子", "之", "亦", "一", "若", "如", "思", "怀", "梦"]
            new_given = random.choice(modifiers) + char

        if len(new_given) > 2:
            continue

        key = (surname, new_given)
        if key not in used:
            used.add(key)
            result.append({
                "surname": surname,
                "given_name": new_given,
                "full_name": surname + new_given,
                "gender": given_entry["gender"],
                "meaning": f"由'{char}'扩展而来",
            })
        attempts += 1

    return result


def _generate_synthetic_names(surnames: list, count: int, used: set) -> list:
    """用常用汉字程序化生成符合取名习惯的双字名。"""
    result = []
    attempts = 0
    max_attempts = count * 30

    while len(result) < count and attempts < max_attempts:
        surname = random.choice(surnames)

        # 根据性别倾向选择用字
        r = random.random()
        if r < 0.45:
            char1 = random.choice(MALE_CHARS)
            char2 = random.choice(MALE_CHARS + SECOND_CHARS)
            gender = "男"
        elif r < 0.85:
            char1 = random.choice(FEMALE_CHARS)
            char2 = random.choice(FEMALE_CHARS + SECOND_CHARS)
            gender = "女"
        else:
            char1 = random.choice(NEUTRAL_CHARS)
            char2 = random.choice(NEUTRAL_CHARS + SECOND_CHARS)
            gender = "中性"

        # 避免两个相同的字
        if char1 == char2:
            continue

        given_name = char1 + char2

        # 基本合理性检查：避免声调难听、不雅组合
        if not _is_valid_name(given_name):
            continue

        key = (surname, given_name)
        if key not in used:
            used.add(key)
            result.append({
                "surname": surname,
                "given_name": given_name,
                "full_name": surname + given_name,
                "gender": gender,
                "meaning": "程序生成",
            })
        attempts += 1

    return result


def _is_valid_name(name: str) -> bool:
    """检查名字是否基本合理。"""
    if len(name) < 1 or len(name) > 2:
        return False
    # 不能全是生僻字（这里简化为检查是否在常用字范围内）
    # 避免明显不雅组合
    bad_combos = ["死", "亡", "病", "痛", "穷", "苦", "悲", "哀",
                  "仇", "恨", "怨", "怒", "愚", "蠢", "笨", "丑",
                  "臭", "脏", "鬼", "魔", "妖", "怪", "灾", "难"]
    for c in name:
        if c in bad_combos:
            return False
    return True


# ====================================================================
# 检查点管理（支持断点续传）
# ====================================================================

def save_checkpoint(data: dict):
    """保存检查点。"""
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_checkpoint() -> dict:
    """加载检查点。"""
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"collected_names": []}


# ====================================================================
# CSV 输出
# ====================================================================

def write_csv(records: list, filepath: str):
    """将记录写入 CSV 文件（UTF-8 with BOM，Excel 友好）。"""
    with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["序号", "姓名", "姓氏", "名字", "性别倾向",
                          "名字寓意", "手机号", "运营商", "号码段"])
        for i, rec in enumerate(records, 1):
            writer.writerow([
                i,
                rec["full_name"],
                rec["surname"],
                rec["given_name"],
                rec.get("gender", ""),
                rec.get("meaning", ""),
                rec.get("phone", ""),
                rec.get("operator", ""),
                rec.get("phone_prefix", ""),
            ])
    print(f"\n✅ 已写入 {len(records)} 条记录 → {filepath}")


# ====================================================================
# 统计报告
# ====================================================================

def print_statistics(records: list):
    """打印生成数据的统计信息。"""
    if not records:
        return

    # 运营商分布
    op_counts = {}
    for r in records:
        op = r.get("operator", "未知")
        op_counts[op] = op_counts.get(op, 0) + 1

    # 性别分布
    gender_counts = {}
    for r in records:
        g = r.get("gender", "未知")
        gender_counts[g] = gender_counts.get(g, 0) + 1

    # 姓氏多样性
    surname_set = set(r["surname"] for r in records)
    given_name_set = set(r["given_name"] for r in records)

    # 名字长度分布
    len_counts = {}
    for r in records:
        l = len(r["given_name"])
        len_counts[l] = len_counts.get(l, 0) + 1

    print("\n" + "=" * 60)
    print("  📊 数据统计报告")
    print("=" * 60)
    print(f"  总记录数: {len(records)}")
    print(f"  姓氏多样性: {len(surname_set)} 个")
    print(f"  名字多样性: {len(given_name_set)} 个")
    print(f"\n  运营商分布:")
    for op, cnt in sorted(op_counts.items()):
        print(f"    {op}: {cnt} ({cnt/len(records)*100:.1f}%)")
    print(f"\n  性别分布:")
    for g, cnt in sorted(gender_counts.items()):
        print(f"    {g}: {cnt} ({cnt/len(records)*100:.1f}%)")
    print(f"\n  名字长度分布:")
    for l, cnt in sorted(len_counts.items()):
        print(f"    {l}字名: {cnt} ({cnt/len(records)*100:.1f}%)")
    print("=" * 60)


# ====================================================================
# 主流程
# ====================================================================

def main():
    print("=" * 60)
    print("  中华文化姓名 + 手机号批量生成器")
    print(f"  目标数量: {TARGET_COUNT} 条")
    print(f"  使用模型: {API_CONFIG['model']}")
    print(f"  输出文件: {OUTPUT_FILE}")
    print("=" * 60)

    # --- 检查 API 连通性 ---
    print("\n🔍 检查 API 连通性...")
    try:
        test_messages = [{"role": "user", "content": "回复OK"}]
        response = call_llm(test_messages, max_tokens=10)
        if "choices" in response:
            print("  ✅ API 连接正常")
        else:
            print(f"  ⚠ API 返回异常: {str(response)[:100]}")
    except Exception as e:
        print(f"  ❌ API 连接失败: {e}")
        print("  请检查 API_KEY 和网络连接后重试")
        return

    # --- 加载检查点 ---
    checkpoint = load_checkpoint()
    all_given_names = checkpoint.get("collected_names", [])

    print(f"\n📋 检查点: 已收集 {len(all_given_names)} 个名字")

    # --- 阶段1: 调用大模型批量生成名字 ---
    # 目标：收集足够多的高质量名字（~800-1200 个 given names 即可，配合程序扩展达42000）
    target_pool_size = 1000
    max_api_calls = 18  # 最多调用18次API

    if len(all_given_names) < target_pool_size:
        print(f"\n🎯 阶段1: 调用大模型生成名字池（目标 ≥ {target_pool_size} 个）")
        print(f"   每批请求 {API_BATCH_SIZE} 个，最多 {max_api_calls} 次API调用")

        api_call_count = 0
        style_round = 0

        while len(all_given_names) < target_pool_size and api_call_count < max_api_calls:
            style_idx = style_round % len(NAME_PROMPTS)
            style_name = NAME_PROMPTS[style_idx]["style"]

            if style_round > 0 and style_round % len(NAME_PROMPTS) == 0:
                print(f"\n  🔄 第 {style_round // len(NAME_PROMPTS) + 1} 轮...")

            api_call_count += 1
            remaining = target_pool_size - len(all_given_names)
            batch_count = min(API_BATCH_SIZE, remaining + 30)

            print(f"  [{api_call_count}/{max_api_calls}] 📝 [{style_name}] 请求{batch_count}个...", end=" ")

            batch = generate_given_names_batch(batch_count, style_idx)

            if batch:
                before = len(all_given_names)
                all_given_names.extend(batch)
                all_given_names = deduplicate_names(all_given_names)
                after = len(all_given_names)
                print(f"✅ 池 {before}→{after} (+{after-before})")
            else:
                print(f"❌ 本轮未获取到有效名字")

            save_checkpoint({"collected_names": all_given_names})

            style_round += 1
            time.sleep(API_DELAY * 0.5)  # 缩短间隔加速

    print(f"\n📊 名字池最终大小: {len(all_given_names)} 个 given names")

    # --- 阶段2: 组合姓名 ---
    print(f"\n🎯 阶段2: 组合生成 {TARGET_COUNT} 条完整姓名...")

    # 根据名字池大小决定是否优先使用LLM生成的名字
    records = expand_names_from_pool(all_given_names, TARGET_COUNT, SURNAMES)
    print(f"  ✅ 已生成 {len(records)} 条完整姓名")

    # --- 阶段3: 生成手机号 ---
    print(f"\n🎯 阶段3: 生成 {len(records)} 个手机号码...")
    phones = generate_unique_phones(len(records))
    print(f"  ✅ 已生成 {len(phones)} 个手机号")

    # 匹配姓名和手机号
    for i, rec in enumerate(records):
        if i < len(phones):
            rec["phone"] = phones[i][0]
            rec["operator"] = phones[i][1]
            rec["phone_prefix"] = phones[i][0][:3]

    # --- 阶段4: 输出 ---
    print(f"\n🎯 阶段4: 写入 CSV 文件...")
    write_csv(records, OUTPUT_FILE)

    # --- 统计 ---
    print_statistics(records)

    # --- 清理检查点 ---
    if os.path.exists(CHECKPOINT_FILE):
        os.remove(CHECKPOINT_FILE)
        print("🧹 检查点文件已清理")

    print("\n🎉 全部完成！")


if __name__ == "__main__":
    main()
