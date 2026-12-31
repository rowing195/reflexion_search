"""同一個問題各跑一次「不拆」和「先拆再同時搜」，比較查詢數、模型呼叫次數、時間和答案。

用法：python compare_plan.py "你的問題"
會用到 .env 裡的金鑰，大約 11 到 17 次模型呼叫、4 到 6 次搜尋。完整答案存成 compare_plan_result.md。
"""
import sys
import time

import reflexion_LangGragh as app

DEFAULT_QUESTION = "固態電池電動車何時量產、成本和安全性跟鋰離子電池比起來如何？"
ROUNDS = 2


def run(question: str, plan_queries: int) -> dict:
    app.Config.PLAN_QUERIES = plan_queries
    app.cache = app.SimpleCache(ttl=app.Config.CACHE_TTL)
    calls, searches = [], []
    run_chain, perform_search = app.run_chain, app.perform_search

    def counted_chain(*args, **kwargs):
        calls.append(1)
        return run_chain(*args, **kwargs)

    def counted_search(query, *args, **kwargs):
        searches.append(query)
        return perform_search(query, *args, **kwargs)

    app.run_chain, app.perform_search = counted_chain, counted_search
    start = time.time()
    try:
        _, answer, short = app.run_search_workflow(question, is_single=False, max_iter=ROUNDS)
    finally:
        app.run_chain, app.perform_search = run_chain, perform_search
    return {"seconds": time.time() - start, "calls": len(calls), "searches": searches, "answer": answer, "short": short}


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    question = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_QUESTION
    report = [f"# {question}"]
    for name, count in [("不拆", 1), ("先拆再搜", 3)]:
        r = run(question, count)
        if r["answer"].startswith("Error:"):
            sys.exit(f"{name} 失敗：{r['answer']}")
        line = f"{name}：搜尋 {len(r['searches'])} 次、模型呼叫 {r['calls']} 次、{r['seconds']:.0f} 秒"
        print(line)
        report.append(f"## {line}\n\n查詢：\n" + "\n".join(f"- {q}" for q in r["searches"]) + f"\n\n### 短答\n{r['short']}\n\n### 完整答案\n{r['answer']}")
    with open("compare_plan_result.md", "w", encoding="utf-8") as f:
        f.write("\n\n".join(report))
    print("完整答案在 compare_plan_result.md")
