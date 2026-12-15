<h1 align="center">🏦 Auto_Bank_submission — Playwright Web Form Automation Engine</h1>

<p align="center">
  <b>A high-concurrency browser-automation engine that fills and submits web registration forms at scale, with AI vision CAPTCHA recognition and an LLM-powered synthetic-data generator</b><br>
  <em>Playwright · asyncio 4-worker concurrency · Qwen-VL-Max CAPTCHA recognition · human-behavior simulation · resumable batch processing</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Playwright-1.50+-2EAD33?logo=playwright&logoColor=white" alt="Playwright">
  <img src="https://img.shields.io/badge/Async-asyncio-FF6600?logo=python&logoColor=white" alt="asyncio">
  <img src="https://img.shields.io/badge/Vision_AI-Qwen_VL--Max-6C3C9C?logoColor=white" alt="Qwen-VL">
  <img src="https://img.shields.io/badge/License-MIT-yellow" alt="License">
</p>

<p align="center">
  <b>English</b> | <a href="README_zh.md">中文文档</a>
</p>

---

## What is Auto_Bank_submission?

**Auto_Bank_submission** is a **web form-automation engine** built on **Playwright** and **asyncio**. It drives a pool of concurrent browser workers that open a target activity page, fill registration fields (name, phone), recognize the image CAPTCHA via the **Qwen-VL-Max** multimodal model, accept the terms, submit, and record the outcome — with per-record resume, URL load-balancing across a target pool, and human-like interaction timing. A companion **LLM name generator** produces large volumes of realistic synthetic Chinese name + phone-number test data. It is a practical reference for large-scale browser automation, async worker orchestration, and multimodal CAPTCHA recognition.

## ✨ Key Features

- ⚡ **Async multi-worker engine** — 4 independent Playwright workers, each managing its own browser/context, with thread-safe result write-back and resumable progress checkpoints; ~3–4× the throughput of the serial version.
- 🤖 **AI vision CAPTCHA recognition** — Qwen-VL-Max reads distorted/occluded image CAPTCHAs (~90%+ success within a 5-retry refresh loop) at very low token cost per call, where traditional OCR struggles.
- 🧬 **LLM synthetic-data generator** — DeepSeek-driven generation across 6 Chinese naming styles with a three-tier expansion strategy (LLM → single-character variants → programmatic combination) to produce large non-duplicate name + mobile-number datasets.
- 🖱️ **Human-behavior simulation** — Beta-distributed click delays, non-uniform typing cadence, segmented scrolling with occasional back-scroll, modeling realistic interaction timing.
- 🔁 **URL load-balancing & failover** — a least-used-first strategy spreads traffic across a target URL pool and switches on failure.
- 🧾 **Observable & resumable** — run logs, result CSV, progress checkpoints, and debug screenshots; already-succeeded records are skipped on restart.

## 🚀 Quick Start

```bash
git clone https://github.com/77hu/Auto_Bank_submission.git
cd Auto_Bank_submission

python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install playwright
playwright install chromium

export DASHSCOPE_API_KEY="your-api-key-here"      # for Qwen-VL CAPTCHA recognition

# generate synthetic name + phone test data
python generate_names.py
python data/test_5_records.py                      # 5-record smoke test

# run the automation
python auto_register.py                # serial (small batches / debugging)
python auto_register_concurrent.py     # concurrent 4-worker (large batches)
```

Configuration (target URLs, CSV input, concurrency, cooldowns, headless mode, CAPTCHA retries) lives in the `CONFIG` dict at the top of the scripts.

## 🏗️ Architecture

```
CLI (auto_register*.py / generate_names.py)
        ▼
CONFIG layer — URLs · CSV path · concurrency · cooldown · headless · timeouts
        ▼
Decision layer — CAPTCHA engine (Qwen-VL) · URL load-balancer (least-used-first)
        ▼
Playwright browser layer — Worker #0..#3, each Browser + Context
        ▼
Persistence & observability — run log · result CSV · progress checkpoint · debug screenshots
```

## 🛠️ Tech Stack

`Python 3.9+` · `Playwright` · `asyncio` · Qwen-VL-Max (DashScope, multimodal CAPTCHA) · DeepSeek (name generation) — browser automation, web form filling, async concurrency, AI vision CAPTCHA recognition, synthetic data generation, human-behavior simulation.

## ❓ FAQ

### How does the AI CAPTCHA recognition work?

Each CAPTCHA image is captured, base64-encoded, and sent to Qwen-VL-Max with a minimal prompt asking only for the characters (~20 output tokens). The response is regex-cleaned, with up to 5 retries that refresh the image on failure — giving a high in-loop success rate at very low per-call cost.

### Why Playwright over Selenium?

Playwright offers native `async/await`, built-in auto-waiting (`wait_for_load_state`), isolated browser contexts per worker, and a modern API — a good fit for a concurrent multi-worker design.

### How is large-scale synthetic data generated?

`generate_names.py` rotates 6 naming-style prompts through an LLM, parses results with a 5-layer JSON-fallback parser, then expands via three tiers (direct LLM names → single-character variants → programmatic combination) to reach the target volume, finally pairing each name with a carrier-realistic mobile number and de-duplicating.

## ⚠️ Known Limitations & Responsible Use

- CAPTCHA recognition depends on a third-party vision API (network + key required).
- Target page structure changes can require selector updates.

> This project is provided for **learning, testing, and research** on browser automation and multimodal CAPTCHA recognition. Only run it against systems you own or have explicit authorization to test. Respect target sites' terms of service and all applicable laws.

## 📄 License

MIT © [77hu](https://github.com/77hu)

---

<p align="center">
  If you learned something from this, a ⭐ star helps others find it.<br>
  <sub><a href="README_zh.md">中文文档：完整系统架构、并发数据流、性能对比与反检测策略</a></sub>
</p>
