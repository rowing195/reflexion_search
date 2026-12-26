"""run_python 工具：在 Monty 沙箱裡執行模型寫的 Python，用來做計算。

沙箱裡沒有檔案、網路和環境變數，讀不到 .env 裡的金鑰。
"""
from langchain_core.tools import tool
from pydantic_monty import CollectString, Monty, MontyError

LIMITS = {
    "max_memory": 50_000_000,       # bytes
    "max_feed_duration_secs": 5.0,  # 執行時間，不含 sleep
    "max_total_sleep_secs": 1.0,
}
MAX_OUTPUT_BYTES = 20_000
MAX_RESULT_CHARS = 4_000


@tool
def run_python(code: str) -> str:
    """Run Python code in a sandbox and return its printed output and the value of the last expression.

    Use it for arithmetic, percentages, compound growth, statistics, unit conversion and date differences.
    Every call starts from an empty session: import what you need and include all numbers in the code.
    Available modules include math, statistics, decimal, datetime, itertools, collections, json and re.
    Not available: numpy, pandas, sympy, scipy, fractions, enum, files, network, environment variables.
    """
    printed = CollectString(max_bytes=MAX_OUTPUT_BYTES)
    try:
        # 每次開新的沙箱，前一次的變數不會留下來。request_timeout 是超時就砍掉子行程。
        with Monty(request_timeout=10) as pool, pool.checkout(limits=LIMITS) as session:
            value = session.feed_run(code, print_callback=printed)
    except MontyError as e:
        # 把錯誤交還給模型，讓它改程式再試
        return f"Error: {e}"[:MAX_RESULT_CHARS]

    output = printed.output
    if value is not None:
        output += repr(value)
    return output.strip()[:MAX_RESULT_CHARS] or "(no output: print the answer or end with an expression)"
