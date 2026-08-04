import os
import json
import logging
import requests
from datetime import datetime
from typing import TypedDict, List
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
import gradio as gr

# 0. 載入 .env 環境變數 (讀取 API Key)
load_dotenv()

# 配置日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Brave Search API 包裝器
class BraveSearchAPIWrapper:
    def __init__(self, api_key: str = None, count: int = 5):
        self.api_key = api_key or os.getenv("BRAVE_API_KEY")
        self.count = count

    def run(self, query: str) -> str:
        if not self.api_key:
            return "錯誤：未設定 BRAVE_API_KEY"
        
        url = "https://api.search.brave.com/res/v1/web/search"
        headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": self.api_key
        }
        params = {
            "q": query,
            "count": self.count
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            if response.status_code != 200:
                return f"Brave API 請求失敗 (HTTP {response.status_code})"
            
            data = response.json()
            results = data.get("web", {}).get("results", [])
            if not results:
                return "未找到相關搜尋結果。"
                
            formatted_results = []
            for item in results:
                title = item.get("title", "")
                description = item.get("description", "")
                link = item.get("url", "")
                formatted_results.append(f"【{title}】\n摘要：{description}\n連結：{link}")
                
            return "\n\n".join(formatted_results)
        except Exception as e:
            return f"Brave 搜尋執行失敗: {e}"

# 初始化 LLM 模型與搜尋工具
llm = ChatOpenAI(
    model="nvidia/nemotron-3-ultra-550b-a55b:free",
    openai_api_key=os.getenv("OPENROUTER_API_KEY"),
    openai_api_base="https://openrouter.ai/api/v1/"
)

try:
    search_tool = BraveSearchAPIWrapper()
except Exception:
    search_tool = None

# 1. 定義全局狀態 (State)
class SearchState(TypedDict):
    original_query: str
    current_query: str
    search_history: List[dict]
    reflection: str
    final_answer: str
    iteration: int
    max_iterations: int

# 2. 定義各個獨立節點 (Nodes)
def search_node(state: SearchState):
    current_query = state["current_query"]
    iter_num = state['iteration'] + 1
    logger.info(f"第 {iter_num} 次搜尋，關鍵字: '{current_query}'")
    
    # 執行 Brave 搜尋
    if search_tool and os.getenv("BRAVE_API_KEY"):
        try:
            results = search_tool.run(current_query)
        except Exception as e:
            results = f"Brave 搜尋 API 執行失敗 ({e})"
    else:
        results = f"搜尋失敗或未設定 BRAVE_API_KEY"

    new_history = state["search_history"] + [{
        "round": iter_num,
        "query": current_query,
        "results": results
    }]
    
    return {
        "search_history": new_history,
        "iteration": iter_num
    }

def reflect_node(state: SearchState):
    logger.info("正在進行反思評估...")
    last_search = state["search_history"][-1]["results"]
    
    prompt = f"""請擔任嚴謹的資料審查員。
原始問題：{state['original_query']}
當前關鍵字：{state['current_query']}
最新搜尋結果：
{last_search}

請評估：
1. 這些資料是否足以回答原始問題？(若已充分，請在回答中包含「資料已充分」五個字)
2. 若資料不足，欠缺什麼關鍵細節？"""

    try:
        response = llm.invoke(prompt)
        reflection_result = response.content
    except Exception as e:
        reflection_result = f"無法連線 API 進行反思: {e} (預設狀態：資料已充分)"

    logger.info(f"反思結論:\n{reflection_result}")
    return {"reflection": reflection_result}

def refine_node(state: SearchState):
    logger.info("正在優化搜尋關鍵字...")
    prompt = f"""原始問題：{state['original_query']}
反思意見：{state['reflection']}

請生成一個更具針對性的新搜尋關鍵字（只回覆關鍵字字串即可）："""

    try:
        response = llm.invoke(prompt)
        new_query = response.content.strip()
    except Exception as e:
        new_query = f"{state['original_query']} 詳細說明"

    logger.info(f"新搜尋關鍵字: '{new_query}'")
    return {"current_query": new_query}

def summary_node(state: SearchState):
    logger.info("正在彙整所有搜尋資訊並生成最終回答...")
    history_str = "\n\n".join([f"搜尋【{item['query']}】:\n{item['results']}" for item in state['search_history']])
    
    prompt = f"""請根據以下累積的搜尋資料，詳細且有條理地回答原始問題。

原始問題：{state['original_query']}

累積搜尋資料：
{history_str}
"""

    try:
        response = llm.invoke(prompt)
        final_ans = response.content
    except Exception as e:
        final_ans = f"生成最終答案失敗: {e}"

    return {"final_answer": final_ans}

def should_continue(state: SearchState):
    # 條件邊 (Conditional Edge) 決定是否提前結束迴圈！
    max_iter = state.get("max_iterations", 3)
    if "資料已充分" in state["reflection"] or state["iteration"] >= max_iter:
        logger.info("前往總結")
        return "summarize"
    logger.info("重新修正關鍵字並搜尋")
    return "refine_query"

# 3. 組裝 Graph
workflow = StateGraph(SearchState)
workflow.add_node("search", search_node)
workflow.add_node("reflect", reflect_node)
workflow.add_node("refine", refine_node)
workflow.add_node("summarize", summary_node)

# 設定邊 (Edges)
workflow.set_entry_point("search")
workflow.add_edge("search", "reflect")
workflow.add_conditional_edges("reflect", should_continue, {
    "summarize": "summarize",
    "refine_query": "refine"
})
workflow.add_edge("refine", "search")
workflow.add_edge("summarize", END)

app = workflow.compile()

# Gradio 輔助與 handler 函數
def check_api_keys():
    """檢查 API 密鑰配置狀態"""
    keys_status = {
        "OPENROUTER_API_KEY": bool(os.environ.get("OPENROUTER_API_KEY")),
        "BRAVE_API_KEY": bool(os.environ.get("BRAVE_API_KEY"))
    }
    
    all_set = all(keys_status.values())
    
    if all_set:
        return "所有 API Key 配置完整。"
    else:
        missing = [key for key, status in keys_status.items() if not status]
        return f"缺少 API Key: {', '.join(missing)}。"

def run_langgraph_search(user_query: str, max_iterations: int):
    """LangGraph 搜尋執行的 Gradio Handler"""
    if not user_query.strip():
        return "請輸入搜尋問題。", "", ""

    initial_state = {
        "original_query": user_query,
        "current_query": user_query,
        "search_history": [],
        "reflection": "",
        "final_answer": "",
        "iteration": 0,
        "max_iterations": int(max_iterations)
    }

    try:
        result = app.invoke(initial_state)
        
        # 格式化詳細執行歷程 Markdown
        detailed_history = f"## 原始查詢：{user_query}\n\n"
        detailed_history += f"**總共執行輪數：** {result['iteration']} 輪 / 上限 {max_iterations} 輪\n\n"
        detailed_history += "---\n\n"
        
        for idx, item in enumerate(result["search_history"]):
            detailed_history += f"### 第 {idx + 1} 輪搜尋\n"
            detailed_history += f"**搜尋關鍵字：** `{item['query']}`\n\n"
            detailed_history += f"**搜尋結果摘要：**\n{item['results']}\n\n"
            detailed_history += "---\n\n"

        if result.get("reflection"):
            detailed_history += f"### 最終反思評估：\n{result['reflection']}\n\n"

        # 打包 JSON 資料備用導出
        export_data = {
            "query": user_query,
            "max_iterations": max_iterations,
            "total_iterations": result["iteration"],
            "search_history": result["search_history"],
            "reflection": result.get("reflection", ""),
            "final_answer": result.get("final_answer", ""),
            "timestamp": datetime.now().isoformat()
        }
        json_export_str = json.dumps(export_data, ensure_ascii=False, indent=2)

        return result.get("final_answer", "無最終回答"), detailed_history, json_export_str

    except Exception as e:
        error_msg = f"LangGraph 執行發生錯誤: {str(e)}"
        logger.error(error_msg)
        return error_msg, error_msg, ""

def export_results(raw_json_str):
    """導出搜尋結果為 JSON 檔案"""
    if not raw_json_str:
        return "無可導出的數據，請先執行搜尋。"
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"langgraph_search_results_{timestamp}.json"
    
    try:
        data = json.loads(raw_json_str)
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return f"結果已成功導出至文件：{filename}"
    except Exception as e:
        return f"導出失敗: {str(e)}"

# 4. 建立 Gradio UI 介面
def create_ui():
    custom_css = """
    .gradio-container {
        font-family: 'PingFang TC', 'Microsoft JhengHei', sans-serif;
    }
    .final-answer-box {
        background-color: #f7fafc;
        border-left: 4px solid #3182ce;
        padding: 15px;
        border-radius: 4px;
    }
    """

    with gr.Blocks(title="LangGraph Reflexion 搜尋系統", css=custom_css) as app_ui:
        gr.Markdown("# LangGraph Reflexion 搜尋系統 (Brave Search)")
        gr.Markdown("""
        本系統基於 **LangGraph 狀態機 (StateGraph)** 與 **Brave Search API** 構建，模擬人類「搜尋 → 反思評估 → 關鍵字修飾 → 重新搜尋 → 最終總結」的迭代式自主檢索流程。
        """)

        # API 狀態與重新整理
        with gr.Row():
            status_markdown = gr.Markdown(check_api_keys())
            refresh_btn = gr.Button("重新整理 API 狀態", scale=0)
            refresh_btn.click(check_api_keys, outputs=status_markdown)

        with gr.Tabs():
            with gr.TabItem("搜尋"):
                with gr.Row():
                    with gr.Column(scale=2):
                        user_query_input = gr.Textbox(
                            label="搜尋目標 / 問題",
                            placeholder="例如：LangGraph 的核心概念與 StateGraph 用法",
                            lines=2
                        )
                        max_iter_slider = gr.Slider(
                            minimum=1,
                            maximum=5,
                            value=3,
                            step=1,
                            label="最大反思搜尋輪數 (Max Iterations)",
                            info="達到資料充分條件或到達上限時將自動停止並生成回答"
                        )
                        search_btn = gr.Button("開始搜尋", variant="primary")

                # 結果展示區
                gr.Markdown("### 最終整合回答 (Final Answer)")
                final_answer_output = gr.Markdown(elem_classes=["final-answer-box"])

                # 詳細過程 Accordion
                with gr.Accordion("LangGraph 詳細執行歷程與反思記錄", open=False):
                    detailed_history_output = gr.Markdown()
                    json_hidden_state = gr.State("")

                # 導出功能
                with gr.Row():
                    export_btn = gr.Button("導出搜尋紀錄 (JSON)", variant="secondary")
                    export_status = gr.Textbox(label="導出狀態", interactive=False)

                # 範例問題
                gr.Examples(
                    examples=[
                        ["LangGraph 的概念與核心用法", 3],
                        ["量子電腦的最新技術突破與未來發展", 3],
                        ["2026年全球可再生能源發展趨勢", 2]
                    ],
                    inputs=[user_query_input, max_iter_slider]
                )

                # 事件綁定
                search_btn.click(
                    fn=run_langgraph_search,
                    inputs=[user_query_input, max_iter_slider],
                    outputs=[final_answer_output, detailed_history_output, json_hidden_state]
                )

                export_btn.click(
                    fn=export_results,
                    inputs=[json_hidden_state],
                    outputs=[export_status]
                )

        # 使用說明 Accordion
        with gr.Accordion("系統運作說明", open=False):
            gr.Markdown("""
            ### LangGraph 工作流 (Workflow)
            1. **search (搜尋節點)**：根據當前關鍵字進行 Brave Search API 檢索。
            2. **reflect (反思節點)**：呼叫 LLM 扮演資料審查員，判斷現有搜尋結果是否足以回答原始問題。若包含「資料已充分」則跳出迴圈。
            3. **refine (關鍵字優化節點)**：若資料不足，由 LLM 分析缺漏並生成新的關鍵字。
            4. **summarize (總結節點)**：彙整所有輪次的搜尋結果，輸出結構化最終答案。
            """)

    return app_ui

# 5. 主程式啟動進入點
if __name__ == "__main__":
    try:
        app_ui = create_ui()
        logger.info("正在啟動 Gradio 介面...")
        app_ui.launch(
            share=False,
            server_name="0.0.0.0",
            server_port=7861,
            show_error=True
        )
    except Exception as e:
        logger.error(f"應用啟動失敗: {str(e)}")
        raise
