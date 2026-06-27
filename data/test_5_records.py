#!/usr/bin/env python3
"""
测试脚本：生成 5 条数据，验证全流程是否正常。
用法: python test_5_records.py
"""

import json
import random
import csv
import os
from urllib.request import Request, urlopen

API_CONFIG = {
    "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
    "api_key": "YOUR_DASHSCOPE_API_KEY",  # 请设置为你的API Key
    "model": "deepseek-v4-flash",
}

SURNAMES = ["王","李","张","刘","陈","杨","赵","黄","周","吴"]

TELECOM_PREFIXES = {
    "中国移动": ["134","135","136","137","138","139","150","151","152","157","158","159","178","182","183","184","187","188","198"],
    "中国联通": ["130","131","132","155","156","166","175","176","185","186","196"],
    "中国电信": ["133","149","153","173","177","180","181","189","190","191","193","199"],
}


def call_llm(messages, temperature=0.9, max_tokens=2048):
    payload = {"model": API_CONFIG["model"], "messages": messages,
               "temperature": temperature, "max_tokens": max_tokens}
    req = Request(API_CONFIG["base_url"],
                  data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                  headers={"Content-Type": "application/json",
                           "Authorization": f"Bearer {API_CONFIG['api_key']}"},
                  method="POST")
    with urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def generate_phone():
    r = random.random()
    op = "中国移动" if r < 0.5 else ("中国联通" if r < 0.75 else "中国电信")
    prefix = random.choice(TELECOM_PREFIXES[op])
    tail = str(random.randint(1,9)) + ''.join(str(random.randint(0,9)) for _ in range(7))
    return prefix + tail, op


def main():
    print("=" * 60)
    print("  测试：调用大模型生成 5 条姓名+手机号")
    print("=" * 60)

    prompt = """你是取名大师。生成10个中文名字（2个汉字，不含姓氏），涵盖不同风格。

以JSON数组返回，不要其他文字。格式:
[{"name":"致远","gender":"男","meaning":"宁静致远"},{"name":"若兰","gender":"女","meaning":"如兰高洁"}]"""

    print("\n📞 调用大模型...")
    response = call_llm([
        {"role": "system", "content": "你是取名大师，只返回JSON数组。"},
        {"role": "user", "content": prompt},
    ])
    text = response["choices"][0]["message"]["content"].strip()

    # 解析JSON
    start, end = text.find("["), text.rfind("]") + 1
    names = json.loads(text[start:end])

    print(f"  ✅ 获取 {len(names)} 个名字:\n")
    results = []
    for i, n in enumerate(names[:5]):
        surname = random.choice(SURNAMES)
        full = surname + n["name"]
        phone, op = generate_phone()
        results.append({"full_name": full, "surname": surname,
                        "given_name": n["name"], "gender": n.get("gender",""),
                        "meaning": n.get("meaning",""),
                        "phone": phone, "operator": op, "prefix": phone[:3]})
        print(f"  [{i+1}] {full} ({n.get('gender','')}) — {n.get('meaning','')}")
        print(f"       📱 {phone} ({op})\n")

    # 保存CSV
    output = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_5_records.csv")
    with open(output, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["序号","姓名","姓氏","名字","性别倾向","名字寓意","手机号","运营商","号码段"])
        for i, r in enumerate(results, 1):
            w.writerow([i, r["full_name"], r["surname"], r["given_name"],
                        r["gender"], r["meaning"], r["phone"], r["operator"], r["prefix"]])

    print(f"✅ CSV → {output}")
    print("✅ 测试通过！可运行 generate_names.py 生成全量数据")


if __name__ == "__main__":
    main()
