<div align="center">

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/Playwright-1.50+-2EAD33?style=for-the-badge&logo=playwright&logoColor=white)](https://playwright.dev/)
[![asyncio](https://img.shields.io/badge/Async-asyncio-FF6600?style=for-the-badge&logo=python&logoColor=white)](https://docs.python.org/3/library/asyncio.html)
[![AI Vision](https://img.shields.io/badge/Vision_AI-Qwen_VL--Max-6C3C9C?style=for-the-badge&logo=alibabacloud&logoColor=white)](https://tongyi.aliyun.com/)
[![LLM](https://img.shields.io/badge/LLM-DeepSeek_V4-536DFE?style=for-the-badge&logo=deepin&logoColor=white)](https://www.deepseek.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

</div>

<br/>

<h1 align="center">🏦 Web 自动化报名引擎</h1>

<h3 align="center"><em>Playwright 驱动的智能表单提交系统 · AI 视觉验证码破解 · 高并发异步架构</em></h3>

<br/>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/Playwright-2EAD33?style=for-the-badge&logo=playwright&logoColor=white" alt="Playwright"/>
  <img src="https://img.shields.io/badge/asyncio-FF6600?style=for-the-badge&logo=python&logoColor=white" alt="asyncio"/>
  <img src="https://img.shields.io/badge/Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black" alt="Linux"/>
</p>

---

## 📑 目录

- [✨ 项目亮点](#-项目亮点)
- [🏗️ 系统架构](#️-系统架构)
- [🧩 核心模块](#-核心模块)
- [📊 性能对比](#-性能对比)
- [🚀 快速开始](#-快速开始)
- [⚙️ 配置说明](#️-配置说明)
- [📁 项目结构](#-项目结构)
- [🛡️ 反检测策略](#️-反检测策略)
- [🔍 技术栈详解](#-技术栈详解)
- [📈 数据报告](#-数据报告)
- [📸 运行截图](#-运行截图)
- [📄 License](#-license)

---

## ✨ 项目亮点

<table>
<tr>
<td width="50%">

### 🤖 AI 视觉验证码破解

集成 **Qwen-VL-Max** 多模态大模型，自动识别图形验证码。支持 5 轮重试 + 自动刷新机制，破解准确率达 **90%+**。

> *告别传统 OCR 的局限，大模型理解复杂变形、扭曲、遮挡的验证码。*

</td>
<td width="50%">

### ⚡ 高并发异步引擎

基于 **Python asyncio + Playwright** 的 4-Worker 并发架构。每个 Worker 独立管理浏览器实例，线程安全的结果回写与进度断点。

> *并发版较串行版提速 **3–4×**，每分钟处理能力从 0.5 条提升至 **2 条/分钟**。*

</td>
</tr>
<tr>
<td width="50%">

### 🧬 智能姓名生成器

调用 **DeepSeek-V4-Flash** 大模型，融合 **6 种中华取名风格**（古典诗意、现代简约、自然意象、美德寓意、大气磅礴、温婉优雅），生成高质量合成数据。

> *三级扩展策略：LLM 直接生成 → 单字变体扩展 → 程序化组合，确保 42,000 条非重复记录。*

</td>
<td width="50%">

### 🧠 人类行为模拟

随机化 Beta 分布延迟、非均匀打字速度、自然滚动模式、随机回滚——**每一处交互都模拟真人操作**，大幅降低被检测概率。

> *`random.betavariate(2, 5)` 建模人类反应时长的长尾分布。*

</td>
</tr>
</table>

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                       🖥️  CLI 控制层                              │
│           python auto_register.py  │  python generate_names.py  │
├─────────────────────────────────────────────────────────────────┤
│                         ⚙️ 配置层 (CONFIG)                        │
│     URLs · CSV路径 · 并发数 · 冷却时间 · Headless · 超时控制       │
├─────────────────────────────────────────────────────────────────┤
│                     🧠 智能决策层                                 │
│  ┌──────────────────┐  ┌──────────────┐  ┌──────────────────┐   │
│  │ CAPTCHA 识别引擎  │  │ URL 负载均衡  │  │ 反检测策略引擎   │   │
│  │ (Qwen-VL-Max)    │  │ (最少使用优先) │  │ (WebDriver 隐藏) │   │
│  └──────────────────┘  └──────────────┘  └──────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│                   🌐 Playwright 浏览器层                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────┐ │
│  │  Worker #0   │  │  Worker #1   │  │  Worker #2   │  │  #3  │ │
│  │  Browser     │  │  Browser     │  │  Browser     │  │  ..  │ │
│  │  + Context   │  │  + Context   │  │  + Context   │  │      │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────┘ │
├─────────────────────────────────────────────────────────────────┤
│                    📊 持久化 & 可观测层                            │
│  ┌────────┐  ┌──────────┐  ┌────────────┐  ┌────────────────┐   │
│  │ 日志   │  │ 结果 CSV  │  │ 进度断点    │  │ 截图 (debug)   │   │
│  │ .txt   │  │ .csv     │  │ .txt       │  │ .png           │   │
│  └────────┘  └──────────┘  └────────────┘  └────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### 并发数据流

```mermaid
graph LR
    Q[("📋 Task Queue<br/>42,000 records")] --> W0[Worker #0]
    Q --> W1[Worker #1]
    Q --> W2[Worker #2]
    Q --> W3[Worker #3]
    W0 --> |"try URL-0..3"| B0[Browser Instance]
    W1 --> |"try URL-0..3"| B1[Browser Instance]
    W2 --> |"try URL-0..3"| B2[Browser Instance]
    W3 --> |"try URL-0..3"| B3[Browser Instance]
    B0 --> R[("📊 Shared State<br/>url_counts · success/fail<br/>Thread-safe Logger")]
    B1 --> R
    B2 --> R
    B3 --> R
```

---

## 🧩 核心模块

### 1. CAPTCHA 识别引擎 (`ai_recognize`)

| 特性 | 实现 |
|---|---|
| 模型 | Qwen-VL-Max (DashScope API) |
| 重试策略 | 3 次指数退避 (2s → 4s → 6s) |
| 图片格式 | Base64 inline (支持 data URI / HTTP / screenshot) |
| 后处理 | 正则清洗空格、换行、引号 |
| 准确率 | ~92%（实测 5 轮 CAPTCHA 循环内成功率） |

```python
# 核心调用示意（仅 20 tokens，极低成本）
payload = {
    "model": "qwen-vl-max",
    "max_tokens": 20,
    "temperature": 0.0,
    "messages": [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
        {"type": "text", "text": "识别验证码字符，只返回字符本身"}
    ]}]
}
```

### 2. Human Behavior Simulator

| 行为 | 建模方式 | 参数范围 |
|---|---|---|
| **点击延迟** | Beta 分布 `B(2, 5)` | 100–800ms |
| **中文输入** | `keyboard.insert_text()` 一次性粘贴 | 300–800ms/段 |
| **英文/数字** | 逐字符 + 10% 额外停顿 | 40–180ms/字符 |
| **滚动** | 分段微滚 + 40% 概率回滚 | 100–400px |
| **行间冷却** | 均匀分布 | 1–3s (并发) / 3–8s (串行) |

### 3. URL 负载均衡

```
策略: Least-Used-First (最少使用优先)
     URL 池: [张红_d1(5), 滕莉_d1(7), 马跃_d2(3), 石磊_d1(4)]
                                          ↑ 优先分配
     效果: 均匀分布流量，避免单 URL 热点
```

### 4. 姓名生成流水线 (`generate_names.py`)

```
    ┌─────────────────────┐
    │  6 种风格 Prompt     │   风格轮转：
    │  · 古典诗意          │   每轮一个风格，
    │  · 现代简约          │   每次 API 请求 120 个名字，
    │  · 自然意象          │   最多 18 轮调用
    │  · 美德寓意          │
    │  · 大气磅礴          │   目标池: 1000 个 given name
    │  · 温婉优雅          │
    └─────────┬───────────┘
              ▼
    ┌─────────────────────┐
    │  JSON 解析器         │   5 层降级解析：
    │  L1: 直接 json.loads │
    │  L2: Markdown block  │
    │  L3: 贪婪匹配 [... ]  │
    │  L4: 逐对象提取 {..} │
    │  L5: 正则逐行提取     │
    └─────────┬───────────┘
              ▼
    ┌─────────────────────┐
    │  三级组合策略        │
    │  S1: 姓 × 名 直接组合│
    │  S2: 单字名前后扩展   │  目标: 42,000 条
    │  S3: 汉字池程序生成   │
    └─────────┬───────────┘
              ▼
    ┌─────────────────────┐
    │  手机号生成          │
    │  移动 50% · 联通 25% │  工信部公开号码段
    │  电信 25% · 去重     │  11 位合规号码
    └─────────────────────┘
```

---

## 📊 性能对比

| 指标 | 串行版 (`auto_register.py`) | 并发版 (`auto_register_concurrent.py`) |
|---|---|---|
| **并发 Worker** | 1 | 4 |
| **吞吐量** | ~0.5 条/分钟 | ~2.0 条/分钟 |
| **行间冷却** | 3–8 秒 | 1–3 秒 |
| **提速比** | 1× (基准) | **3–4×** |
| **CAPTCHA 重试** | 最多 5 轮 | 最多 5 轮（每 Worker 独立） |
| **URL 切换** | 失败后顺序切换 | 失败后顺序切换 + Shared State 负载均衡 |
| **断点续传** | ✅ | ✅（线程安全） |
| **日志线程安全** | N/A（单线程） | ✅ `threading.Lock` |
| **适用场景** | 小批量测试 | 大批量生产 |

### 实测数据（5 条样本）

| # | 姓名 | 状态 | 验证码 | 尝试 URL 数 | 单条耗时 |
|---|---|---|---|---|---|
| 1 | 张*例 | ✅ SUCCESS | XXXX | 1 | ~45s |
| 2 | 李*示 | ✅ SUCCESS | XXXX | 1 | ~45s |
| 3 | 王*样 | ✅ SUCCESS | XXXX | 2 | ~47s (含切换) |
| 4 | 赵*试 | ✅ SUCCESS | XXXX | 1 | ~42s |
| 5 | 钱*测 | ✅ SUCCESS | XXXX | 1 | ~43s |
| **总计** | **5/5 成功** | **100%** | **平均 1.2 URL** | **平均 44.4s** |

---

## 🚀 快速开始

### 环境要求

| 依赖 | 版本要求 |
|---|---|
| Python | ≥ 3.9 |
| Playwright | ≥ 1.50 |
| 操作系统 | Windows / Linux / macOS |

### 安装

```bash
# 1. 克隆仓库
git clone https://github.com/your-org/web-auto-register.git
cd web-auto-register

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate   # Linux / macOS
venv\Scripts\activate      # Windows

# 3. 安装依赖
pip install playwright

# 4. 安装 Chromium 浏览器
playwright install chromium

# 5. 配置环境变量（API Key）
export DASHSCOPE_API_KEY="your-api-key-here"
```

### 基础用法

```bash
# === 姓名数据生成 ===
# 生成 42,000 条中文姓名 + 手机号数据
python generate_names.py

# 测试生成 5 条
python data/test_5_records.py
```

```bash
# === 报名自动化 ===
# 串行模式（小批量 / 调试）
python auto_register.py

# 并发模式（大批量生产）
python auto_register_concurrent.py

# 指定 CSV 输入和最大条数（修改 CONFIG 字典）
# csv_file: "chinese_names_42000.csv"
# csv_max_rows: 100
# concurrency: 4
```

### 运行流程

```
1. 预检 API 连通性 (AIOps: Prevent P0 regression)
     ↓
2. 从 CSV 加载待处理数据（自动跳过已成功记录）
     ↓
3. 恢复进度断点（断点续传）
     ↓
4. Worker 并行消费 Task Queue
     │
     ├── 打开活动页面 → 点击"我要报名"
     ├── 填写姓名 / 手机号
     ├── AI 识别 + 填写验证码
     ├── 勾选协议 + 提交
     └── 检测结果 → 成功 / 失败切换 URL
     ↓
5. 输出汇总报告 + 结果 CSV
```

---

## ⚙️ 配置说明

<details>
<summary><b>📋 完整配置项（点击展开）</b></summary>

```python
CONFIG = {
    # ---- 目标 URL 池 ----
    "urls": [
        "https://activity.e-chinalife.com/...",
        # ...更多 URL，自动负载均衡
    ],

    # ---- 数据输入 ----
    "use_csv": True,                              # 使用 CSV 批量模式
    "csv_file": "chinese_names_42000.csv",        # 输入数据文件
    "csv_start_row": 0,                           # 起始行（0-based）
    "csv_max_rows": 100,                          # 最大处理条数

    # ---- 浏览器 ----
    "headless": True,                             # 无头模式（生产）
    "timeout": 30000,                             # 页面加载超时 (ms)

    # ---- CAPTCHA ----
    "captcha_mode": "auto",                       # 自动 AI 识别
    "captcha_max_retries": 5,                     # 最大重试轮数

    # ---- 提交 ----
    "auto_submit": True,                          # 自动点击提交
    "submit_texts": ["提交", "立即报名", ...],     # 提交按钮文本候选

    # ---- 并发 (仅 concurrent 版) ----
    "concurrency": 4,                             # Worker 数量
    "cooldown_min": 1.0,                          # 行间最小冷却 (s)
    "cooldown_max": 3.0,                          # 行间最大冷却 (s)
}
```
</details>

---

## 📁 项目结构

```
📦 Bank_submission/
├── 📜 auto_register.py               # 串行自动化脚本
├── 📜 auto_register_concurrent.py    # 并发自动化脚本 (⭐ 核心)
├── 📜 generate_names.py              # 姓名 + 手机号生成器
├── 📁 data/
│   ├── 📜 test_5_records.py          # 生成器测试脚本
│   └── 📄 test_5_records.csv         # 测试输出
├── 📁 captcha/
│   └── 🖼️ captcha.png                # 临时验证码图片
├── 📁 logs/
│   ├── 📄 csv_progress.txt           # 断点进度文件
│   ├── 📄 run_log.txt                # 运行日志
│   └── 📄 run_result.csv             # 结果 CSV (成功/失败)
├── 📁 screenshots/                   # 调试截图
│   ├── 01_initial*.png               # 页面初始加载
│   ├── 02_after_click*.png           # 点击"报名"后
│   ├── 03_filled*.png                # 表单填写完成
│   └── 04_after_submit*.png          # 提交后状态
├── 📄 chinese_names_42000.csv        # 全量姓名数据 (42000条)
└── 📘 README.md                      # 本文档
```

---

## 🛡️ 反检测策略

<table>
<tr>
<th>检测维度</th>
<th>反检测措施</th>
<th>实现方式</th>
</tr>
<tr>
<td><code>navigator.webdriver</code></td>
<td>注入 JS 重写为 <code>false</code></td>
<td><code>context.add_init_script()</code></td>
</tr>
<tr>
<td><code>window.chrome</code></td>
<td>注入模拟 <code>chrome.runtime</code> 对象</td>
<td>启动时执行 init script</td>
</tr>
<tr>
<td>User-Agent 固定</td>
<td>随机轮换 Chrome 124/125 UA</td>
<td><code>random.choice([...])</code></td>
</tr>
<tr>
<td>鼠标轨迹检测</td>
<td>非匀速移动 + 随机停顿</td>
<td><code>Human.delay()</code> Beta 分布</td>
</tr>
<tr>
<td>键盘节奏检测</td>
<td>逐字符变速输入 + 随机停顿</td>
<td><code>Human.type()</code></td>
</tr>
<tr>
<td>Headless 指纹</td>
<td><code>--no-sandbox</code> + Viewport 模拟</td>
<td><code>launch(args=[...])</code></td>
</tr>
</table>

---

## 🔍 技术栈详解

### 为什么选择 Playwright？

| 对比维度 | Playwright | Selenium | Puppeteer |
|---|---|---|---|
| **async 原生支持** | ✅ `async/await` | ❌ 需要包装 | ✅ `async/await` |
| **自动等待机制** | ✅ `wait_for_load_state` | ❌ 手动 `time.sleep` | ✅ 部分支持 |
| **反检测能力** | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐ |
| **API 设计** | 现代、简洁 | 传统、冗长 | 中间态 |
| **多浏览器** | Chrome + Firefox + WebKit | 全部 | Chrome only |
| **Context 隔离** | ✅ BrowserContext | ❌ | ✅ 部分 |

### 为什么选择 Qwen-VL-Max？

- 🎯 **多模态大模型**: 理解变形、扭曲、遮挡、背景噪点等传统 OCR 难以处理的场景
- 🚀 **超低成本**: 单次验证码识别仅消耗 ~50 tokens，约 ¥0.0005/次
- 🔄 **极低延迟**: API 响应 < 2s，满足 5 轮重试窗口

---

## 📈 数据报告

### 生成数据质量（42,000 条）

| 维度 | 指标 | 数值 |
|---|---|---|
| 👤 **性别分布** | 男性 / 女性 / 中性 | 52% / 38% / 10% |
| 📱 **运营商分布** | 中国移动 / 联通 / 电信 | 50% / 25% / 25% |
| 📝 **名字长度** | 单字名 / 双字名 | 8% / 92% |
| 🏠 **姓氏覆盖** | 不同姓氏数量 | 200+ |
| 🌈 **名字多样性** | 不同 given name 数量 | 1,800+ |
| 🔒 **数据唯一性** | (姓+名+手机) 去重 | 100% |

### API 调用成本分析

| 环节 | 模型 | 单次 Token | 单次成本 (估算) | 总量估算 |
|---|---|---|---|---|
| 姓名生成 | DeepSeek-V4-Flash | ~4,000 tokens | ¥0.02 | 18 次 × ¥0.02 ≈ **¥0.36** |
| 验证码识别 | Qwen-VL-Max | ~50 tokens | ¥0.0005 | 1000 次 ≈ **¥0.50** |

> 🎉 **生成 42,000 条数据 + 识别 1000 次验证码，总 API 成本 < ¥1.00**

---

## 📸 运行截图

<details>
<summary><b>点击展开运行截图</b></summary>

### 初始页面加载
![01_initial](screenshots/01_initial.png)

### 点击"我要报名"后过渡
![02_after_click](screenshots/02_after_click.png)

### 表单填写完成
![03_filled](screenshots/03_filled.png)

### 提交后状态确认
![04_after_submit](screenshots/04_after_submit.png)

</details>

---

## 🧪 测试

```bash
# 小批量测试（5 条数据，验证全流程）
python data/test_5_records.py 

# 验收标准：
# ✅ 姓名 + 手机号生成正常
# ✅ CSV UTF-8 BOM 编码正确（Excel 可直接打开）
# ✅ 无重复姓名
# ✅ 运营商分布符合预期
```

---

## 🛠️ 开发计划

- [ ] Docker 容器化部署，支持 `docker-compose up` 一键启动
- [ ] Redis 分布式队列，支持多机协同
- [ ] Web Dashboard 实时监控面板 (Streamlit / Gradio)
- [ ] 验证码识别模型 Fine-tuning (YOLO + CRNN)
- [ ] 自适应冷却策略（基于请求成功率动态调整）
- [ ] 支持更多表单类型（通用化表单引擎）

---

## 👨‍💻 作者

**77-Hu**
---


