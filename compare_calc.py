"""比較同一批算數題，有沒有 run_python 工具的答對率。

    python compare_calc.py --sandbox-only   不用金鑰，只檢查 Monty 和本機 Python 算出來一不一樣
    python compare_calc.py                  用 .env 的金鑰實際問模型，每題各問一次
    python compare_calc.py --repeat 3       每題各問三次

不會用到搜尋 API。
"""
import argparse
import re
import time

# (題目, 小數位數, 參考算法)。標準答案由本機 Python 執行參考算法得到。
QUESTIONS = [
    ("本金 137,500 元，年利率 2.35%，每月複利一次，存 7 年後本利和是多少元？四捨五入到小數第 2 位。", 2,
     "137500 * (1 + 0.0235 / 12) ** 84"),
    ("某公司營收 2021 年 48.7 億、2025 年 93.2 億，年複合成長率（CAGR）是百分之幾？四捨五入到小數第 2 位。", 2,
     "((93.2 / 48.7) ** (1 / 4) - 1) * 100"),
    ("貸款 8,650,000 元，年利率 2.185%，本息平均攤還 30 年，每月還款多少元？四捨五入到整數。", 0,
     "r = 0.02185 / 12\n8650000 * r / (1 - (1 + r) ** -360)"),
    ("股價先跌 37.5%，再漲 42.8%，再跌 11.3%，相對原價的變化是百分之幾？跌用負數，四捨五入到小數第 2 位。", 2,
     "(0.625 * 1.428 * 0.887 - 1) * 100"),
    ("2023 年 11 月 17 日到 2026 年 12 月 26 日相差幾天？", 0,
     "from datetime import date\n(date(2026, 12, 26) - date(2023, 11, 17)).days"),
    ("數列 83.2, 91.7, 76.4, 88.9, 95.1, 69.8, 84.3 的樣本標準差（除以 n-1）是多少？四捨五入到小數第 3 位。", 3,
     "import statistics\nstatistics.stdev([83.2, 91.7, 76.4, 88.9, 95.1, 69.8, 84.3])"),
    ("一部電影 3 小時 47 分 38 秒，每秒 23.976 格，總共約幾格？四捨五入到整數。", 0,
     "(3 * 3600 + 47 * 60 + 38) * 23.976"),
    ("4.7 kΩ 和 100 nF 的 RC 低通濾波器，截止頻率是多少 Hz？四捨五入到小數第 1 位。", 1,
     "import math\n1 / (2 * math.pi * 4700 * 100e-9)"),
    ("從 52 張撲克牌抽 5 張，剛好有 2 張 A 的機率是百分之幾？四捨五入到小數第 3 位。", 3,
     "import math\nmath.comb(4, 2) * math.comb(48, 3) / math.comb(52, 5) * 100"),
    ("784,593 乘以 60,478 等於多少？", 0, "784593 * 60478"),
]


def reference(code: str) -> float:
    """用本機 Python 執行上面寫死的參考算法（不是模型寫的程式）"""
    *setup, last = code.split("\n")
    scope = {}
    exec("\n".join(setup), scope)
    return eval(last, scope)


def is_correct(answer: str, expected: float, digits: int) -> bool:
    """看模型寫的「答案：」後面的數字，對到題目要求的位數才算對"""
    answer = answer.split("計算過程 / Calculations")[0].replace(",", "").replace("−", "-")
    found = re.findall(r"答案\W*?(-?\d+(?:\.\d+)?)", answer)
    return bool(found) and abs(float(found[-1]) - expected) <= 0.5 * 10 ** -digits + 1e-6


def check_sandbox() -> None:
    from monty_tool import run_python

    same = 0
    for question, _, code in QUESTIONS:
        expected = repr(reference(code))
        start = time.perf_counter()
        result = run_python.invoke({"code": code})
        ms = (time.perf_counter() - start) * 1000
        same += result == expected
        print(f"{'一樣' if result == expected else '不一樣'}  {ms:6.1f} ms  Monty={result}  Python={expected}  {question[:20]}")
    print(f"\n{same}/{len(QUESTIONS)} 題一樣")


def compare_models(repeat: int) -> None:
    from langchain_core.prompts import ChatPromptTemplate
    from reflexion_LangGragh import Config, run_chain

    prompt = ChatPromptTemplate.from_template("{question}\n最後一行只寫「答案：數字」，不要單位。")
    score = {False: 0, True: 0}
    seconds = {False: 0.0, True: 0.0}
    not_called = 0
    for question, digits, code in QUESTIONS:
        expected = reference(code)
        print(f"\n{question}\n  標準答案 {expected:.{digits}f}")
        for use_python in (False, True):
            for _ in range(repeat):
                start = time.perf_counter()
                try:
                    answer = run_chain(prompt, {"question": question}, Config.REFLECTION_MODEL, 0, use_python=use_python)
                except Exception as e:
                    answer = f"呼叫失敗：{e}"
                seconds[use_python] += time.perf_counter() - start
                ok = is_correct(answer, expected, digits)
                score[use_python] += ok
                text, _, calculations = answer.partition("\n\n---\n**計算過程")
                not_called += use_python and not calculations
                last_line = text.strip().splitlines()[-1] if text.strip() else "（空白）"
                print(f"  {'有工具' if use_python else '沒工具'} {'對' if ok else '錯'}  {last_line[:80]}")

    total = len(QUESTIONS) * repeat
    for use_python in (False, True):
        print(f"\n{'有工具' if use_python else '沒工具'}：{score[use_python]}/{total} 對，平均 {seconds[use_python] / total:.1f} 秒", end="")
    print(f"\n有工具的 {total} 次裡，模型有 {not_called} 次沒有呼叫工具")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sandbox-only", action="store_true")
    parser.add_argument("--repeat", type=int, default=1)
    args = parser.parse_args()
    check_sandbox() if args.sandbox_only else compare_models(args.repeat)
