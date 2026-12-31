import os
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Any, Optional, List, TypedDict
from datetime import datetime
from dotenv import load_dotenv
import requests

from langchain_openai import ChatOpenAI
from langchain_google_community import GoogleSearchAPIWrapper
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
import gradio as gr

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('search_system.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# ------------------ 配置與快取 ------------------ #

class Config:
    SEARCH_PROCESSOR_MODEL = os.getenv("SEARCH_PROCESSOR_MODEL", "gpt-4.1")
    REFLECTION_MODEL = os.getenv("REFLECTION_MODEL", "gpt-4.1-mini")
    SEARCH_TEMP = 0.3
    REFLECT_TEMP = 0.7
    PLAN_QUERIES = int(os.getenv("PLAN_QUERIES", "3"))  # 第一輪最多拆成幾個查詢同時搜；1 = 不拆
    MAX_SEARCH_RESULTS = 10
    CACHE_TTL = 3600

class SimpleCache:
    def __init__(self, ttl: int = 3600):
        self._cache = {}
        self._ttl = ttl

    def get(self, key: str) -> Optional[Dict]:
        if key in self._cache:
            data, timestamp = self._cache[key]
            if (datetime.now() - timestamp).seconds < self._ttl:
                return data
            del self._cache[key]
        return None

    def set(self, key: str, value: Dict):
        self._cache[key] = (value, datetime.now())

cache = SimpleCache(ttl=Config.CACHE_TTL)


# ------------------ 工具與 Helper ------------------ #

def perform_search(query: str, count: int = 10) -> str:
    """自動調用 Google 或 Brave Search API"""
    if os.getenv("GOOGLE_API_KEY") and os.getenv("GOOGLE_CSE_ID"):
        try:
            return GoogleSearchAPIWrapper(k=count).run(query)
        except Exception as e:
            logger.warning(f"Google 搜尋失敗，嘗試 Brave: {e}")

    api_key = os.getenv("BRAVE_API_KEY")
    if api_key:
        try:
            url = "https://api.search.brave.com/res/v1/web/search"
            headers = {"Accept": "application/json", "X-Subscription-Token": api_key}
            res = requests.get(url, headers=headers, params={"q": query, "count": count}, timeout=10)
            if res.status_code == 200:
                web_results = res.json().get("web", {}).get("results", [])
                if not web_results:
                    return "未找到相關搜尋結果。"
                return "\n\n".join([f"【{item.get('title','')}】\n摘要：{item.get('description','')}\n連結：{item.get('url','')}" for item in web_results])
        except Exception as e:
            return f"Brave 搜尋執行失敗: {e}"

    return "錯誤：未設定有效的 GOOGLE_API_KEY / GOOGLE_CSE_ID 或 BRAVE_API_KEY。"

def run_chain(prompt_template: ChatPromptTemplate, inputs: dict, model_name: str, temp: float) -> str:
    """極簡 LLM 調用助手，支援 OpenAI 及 OpenRouter"""
    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")

    if openrouter_key:
        actual_model = os.getenv("OPENROUTER_MODEL", "nvidia/nemotron-3-ultra-550b-a55b:free" if "gpt" in model_name else model_name)
        llm = ChatOpenAI(model=actual_model, openai_api_key=openrouter_key, openai_api_base="https://openrouter.ai/api/v1/", temperature=temp, request_timeout=60)
    else:
        llm = ChatOpenAI(model=model_name, openai_api_key=openai_key, temperature=temp, request_timeout=60)

    chain = prompt_template | llm
    return chain.invoke(inputs).content.strip()


# ------------------ Prompts 模板 ------------------ #

P_PLAN = ChatPromptTemplate.from_template("""
You plan web research. Today is {today}.
Question: {query}
Split the question into the parts that must each be answered, and write one web search query per part.
Rules:
- At most {max_queries} queries. Use fewer if the question is simple; a single fact needs only one.
- Queries must not overlap. Each must make sense alone, so repeat the subject's name in every query.
- Use the SAME LANGUAGE as the question. Add a year only if the question depends on recent information.
Output only the queries, one per line, each line starting with "- ".
""")

P_SEARCH = ChatPromptTemplate.from_template("""
You are a multilingual search result analyst. Transform raw Google/Brave search results into a well-organized format.
MUST respond in the SAME LANGUAGE as original query.
Query: {query}
Raw Results: {raw_search_result}
Tasks: 1. Identify domain 2. Extract key info 3. Deduplicate 4. Add URLs & Reliability (High/Medium/Low)
Output in Markdown format.
""")

P_REFLECT = ChatPromptTemplate.from_template("""
Analyze search results. MUST respond in the SAME LANGUAGE as query.
Query: {query}
Processed Results: {processed_search_result}
Tasks: 1. Is info sufficient? (Include "資料已充分" or "data is sufficient" if complete)
2. Identify contradictions, source quality, confidence level, and final answer synthesis.
""")

P_IMPROVE = ChatPromptTemplate.from_template("""
Generate ONE improved search query in the SAME LANGUAGE as query based on gaps found.
Original: {query}
Processed: {processed_search_result}
Reflection: {reflection}
Already searched (do not repeat):
{seen_queries}
Generate ONE specific query string only:
""")

P_SUMMARY = ChatPromptTemplate.from_template("""
Synthesize a comprehensive final answer in the SAME LANGUAGE as query.
Original Query: {original_query}
History: {search_history}
Include: Executive summary (2-3 sentences), Detailed findings, Key takeaways, Confidence assessment.
""")

P_CONDENSED = ChatPromptTemplate.from_template("""
Summarize full analysis into UNDER 100 WORDS in the SAME LANGUAGE as query.
Query: {query}
Full Analysis: {full_analysis}
Concise summary:
""")


# ------------------ LangGraph Node 節點定義 ------------------ #

class SearchState(TypedDict):
    original_query: str
    current_query: str
    pending_queries: List[str]
    search_history: List[dict]
    seen_queries: List[str]
    raw_search_result: str
    processed_search_result: str
    reflection: str
    final_answer: str
    condensed_summary: str
    iteration: int
    max_iterations: int
    is_single_search: bool
    should_stop: bool

def parse_plan(text: str, limit: int) -> List[str]:
    """取出「- 」開頭的查詢，去掉重複和過長的"""
    lines = [line.strip() for line in text.splitlines()]
    queries = [line[2:].strip() for line in lines if line.startswith("- ")]
    return list(dict.fromkeys(q for q in queries if q and len(q) <= 500))[:limit]

def plan_node(state: SearchState) -> Dict[str, Any]:
    """Node 0: 研究計畫，把問題拆成幾個互不重疊的查詢；拆不出來就照原問題搜"""
    query = state["original_query"]
    if state.get("is_single_search") or Config.PLAN_QUERIES <= 1 or len(query) > 500:
        return {}
    try:
        plan = run_chain(P_PLAN, {"query": query, "max_queries": Config.PLAN_QUERIES, "today": datetime.now().strftime("%Y-%m-%d")}, Config.REFLECTION_MODEL, Config.SEARCH_TEMP)
    except Exception as e:
        logger.warning(f"研究計畫產生失敗，改用原問題搜尋: {e}")
        return {}
    queries = parse_plan(plan, Config.PLAN_QUERIES)
    if not queries:
        return {}
    logger.info(f"研究計畫: {queries}")
    return {"pending_queries": queries, "seen_queries": state["seen_queries"] + queries}

def search_one(query: str) -> Dict[str, str]:
    """搜尋一個查詢並整理結果"""
    cached = cache.get(f"search_{query}")
    if cached:
        raw_res, proc_res = cached["raw"], cached["proc"]
    else:
        raw_res = perform_search(query, count=Config.MAX_SEARCH_RESULTS)
        proc_res = run_chain(P_SEARCH, {"query": query, "raw_search_result": raw_res}, Config.SEARCH_PROCESSOR_MODEL, Config.SEARCH_TEMP)
        cache.set(f"search_{query}", {"raw": raw_res, "proc": proc_res})

    return {"query": query, "raw_search_result": raw_res, "processed_search_result": proc_res}

def search_node(state: SearchState) -> Dict[str, Any]:
    """Node 1: 搜尋與資料整理，同一輪的查詢同時進行"""
    queries = [q for q in state["pending_queries"] if q and len(q) <= 500]
    iter_num = state["iteration"] + 1
    if not queries:
        return {"should_stop": True}

    results, error = [], None
    with ThreadPoolExecutor(max_workers=len(queries)) as pool:
        for query, job in [(q, pool.submit(search_one, q)) for q in queries]:
            try:
                results.append({"round": iter_num, **job.result()})
            except Exception as e:
                error = e
                logger.warning(f"查詢失敗，略過「{query}」: {e}")
    if not results:
        raise error

    # 反思要看到目前查到的全部資料，不然第二輪會把第一輪已經查到的當成缺口
    history = state["search_history"] + results
    def merge(key: str) -> str:
        if len(history) == 1:
            return history[0][key]
        return "\n\n".join(f"### {h['query']}\n{h[key]}" for h in history)

    return {"raw_search_result": merge("raw_search_result"), "processed_search_result": merge("processed_search_result"), "search_history": history, "iteration": iter_num}

def reflect_node(state: SearchState) -> Dict[str, Any]:
    """Node 2: 反思分析"""
    if state.get("should_stop"): return {}
    reflection = run_chain(P_REFLECT, {"query": state["current_query"], "processed_search_result": state["processed_search_result"]}, Config.REFLECTION_MODEL, Config.REFLECT_TEMP)
    history = list(state["search_history"])
    if history: history[-1]["reflection"] = reflection
    return {"reflection": reflection, "search_history": history}

def refine_node(state: SearchState) -> Dict[str, Any]:
    """Node 3: 查詢優化"""
    if state.get("should_stop"): return {}
    new_query = run_chain(P_IMPROVE, {"query": state["current_query"], "processed_search_result": state["processed_search_result"], "reflection": state["reflection"], "seen_queries": "\n".join(state["seen_queries"])}, Config.REFLECTION_MODEL, Config.REFLECT_TEMP)
    seen = list(state.get("seen_queries", []))
    if new_query in seen:
        return {"should_stop": True}
    # current_query 保持原問題，後面幾輪的反思才不會只對著改寫後的查詢判斷
    return {"pending_queries": [new_query], "seen_queries": seen + [new_query]}

def summarize_node(state: SearchState) -> Dict[str, Any]:
    """Node 4: 最終總結與濃縮快答"""
    if state.get("is_single_search"):
        ans = state.get("reflection", "")
    else:
        hist_str = "\n\n".join([f"Round {h['round']}:\nQuery: {h['query']}\nResults: {h['processed_search_result']}\nReflection: {h.get('reflection','')}" for h in state["search_history"]])
        ans = run_chain(P_SUMMARY, {"original_query": state["original_query"], "search_history": hist_str}, Config.REFLECTION_MODEL, Config.REFLECT_TEMP)

    condensed = run_chain(P_CONDENSED, {"query": state["original_query"], "full_analysis": ans}, Config.REFLECTION_MODEL, Config.REFLECT_TEMP)
    return {"final_answer": ans, "condensed_summary": condensed}

def should_continue(state: SearchState):
    """條件邊路由"""
    if state.get("should_stop") or state.get("is_single_search") or state["iteration"] >= state["max_iterations"]:
        return "summarize"
    if "資料已充分" in state.get("reflection", "") or "data is sufficient" in state.get("reflection", "").lower():
        return "summarize"
    return "refine"


# ------------------ 組裝 StateGraph ------------------ #

workflow = StateGraph(SearchState)
workflow.add_node("plan", plan_node)
workflow.add_node("search", search_node)
workflow.add_node("reflect", reflect_node)
workflow.add_node("refine", refine_node)
workflow.add_node("summarize", summarize_node)

workflow.set_entry_point("plan")
workflow.add_edge("plan", "search")
workflow.add_edge("search", "reflect")
workflow.add_conditional_edges("reflect", should_continue, {"summarize": "summarize", "refine": "refine"})
workflow.add_edge("refine", "search")
workflow.add_edge("summarize", END)

graph_app = workflow.compile()


# ------------------ Gradio 界面 ------------------ #

def run_search_workflow(query: str, is_single: bool, max_iter: int = 1):
    if not query or not query.strip():
        return ("Please enter a search query.", "", "", "") if is_single else ("Please enter a search query.", "", "")

    init_state: SearchState = {
        "original_query": query, "current_query": query, "pending_queries": [query], "search_history": [], "seen_queries": [query],
        "raw_search_result": "", "processed_search_result": "", "reflection": "", "final_answer": "",
        "condensed_summary": "", "iteration": 0, "max_iterations": max_iter, "is_single_search": is_single, "should_stop": False
    }

    try:
        res = graph_app.invoke(init_state)
        if is_single:
            return res.get("raw_search_result", ""), res.get("processed_search_result", ""), res.get("reflection", ""), res.get("condensed_summary", "")
        else:
            detailed = "\n\n---\n\n".join([f"## Round {h['round']}\n**Query:** `{h['query']}`\n\n**Results:**\n{h['processed_search_result']}\n\n**Reflection:**\n{h.get('reflection','')}" for h in res.get("search_history", [])])
            return detailed, res.get("final_answer", ""), res.get("condensed_summary", "")
    except Exception as e:
        err = f"Error: {str(e)}"
        return (err, err, err, err) if is_single else (err, err, err)

def check_api_keys():
    llm_ok = bool(os.getenv("OPENAI_API_KEY") or os.getenv("OPENROUTER_API_KEY"))
    search_ok = bool((os.getenv("GOOGLE_CSE_ID") and os.getenv("GOOGLE_API_KEY")) or os.getenv("BRAVE_API_KEY"))
    return "✅ System Ready." if (llm_ok and search_ok) else "❌ Missing API keys in .env (Needs LLM Key + Search Key)."

def export_results(text: str):
    fname = f"search_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(fname, 'w', encoding='utf-8') as f:
        json.dump({"timestamp": datetime.now().isoformat(), "results": text}, f, ensure_ascii=False, indent=2)
    return f"Exported to {fname}"

def create_ui():
    css = ".condensed-result { background-color: #f0f8ff; padding: 15px; border-radius: 8px; border: 2px solid #1e90ff; font-weight: bold; margin: 10px 0; }"
    with gr.Blocks(title="Enhanced Web Search (LangGraph Node Engine)", css=css) as app:
        gr.Markdown("# 🔍 Enhanced Web Search System (LangGraph Node Engine)")
        
        with gr.Row():
            status = gr.Markdown(check_api_keys())
            gr.Button("🔄 Refresh Status", scale=0).click(check_api_keys, outputs=status)

        with gr.Tabs():
            # 單次搜尋分頁
            with gr.TabItem("🔎 Single Search"):
                q1 = gr.Textbox(label="Search Query", lines=2)
                btn1 = gr.Button("🚀 Search & Analyze", variant="primary")
                cond1 = gr.Textbox(label="Condensed Quick Answer", lines=3, elem_classes=["condensed-result"])
                with gr.Accordion("📋 Detailed Search Process", open=False):
                    raw1 = gr.Textbox(label="Raw Results", lines=8)
                    proc1 = gr.Markdown(label="Processed Results")
                    refl1 = gr.Textbox(label="Analysis & Reflection", lines=8)
                gr.Examples(["Latest developments in quantum computing", "Climate change impact on agriculture"], q1)
                btn1.click(lambda q: run_search_workflow(q, is_single=True), inputs=[q1], outputs=[raw1, proc1, refl1, cond1])

            # 迭代搜尋分頁
            with gr.TabItem("🔄 Iterative Search"):
                q2 = gr.Textbox(label="Initial Search Query", lines=2)
                slider = gr.Slider(minimum=1, maximum=5, value=2, step=1, label="Number of Iterations")
                btn2 = gr.Button("🔍 Start Deep Search", variant="primary")
                cond2 = gr.Textbox(label="Condensed Quick Answer", lines=3, elem_classes=["condensed-result"])
                with gr.Accordion("📋 Detailed Search Process", open=False):
                    det2 = gr.Markdown(label="Search Progress")
                    final2 = gr.Markdown(label="Final Answer")
                with gr.Row():
                    exp_btn = gr.Button("💾 Export Results", variant="secondary")
                    exp_stat = gr.Textbox(label="Export Status", visible=False)
                gr.Examples([["Impact of blockchain on supply chain", 3], ["Future of renewable energy", 2]], [q2, slider])
                btn2.click(lambda q, i: run_search_workflow(q, is_single=False, max_iter=i), inputs=[q2, slider], outputs=[det2, final2, cond2])
                exp_btn.click(export_results, inputs=[final2], outputs=[exp_stat]).then(lambda: gr.update(visible=True), outputs=[exp_stat])

    return app

if __name__ == "__main__":
    create_ui().launch(server_name="0.0.0.0", server_port=7861, show_error=True)
