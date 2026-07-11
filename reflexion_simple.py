import logging
import os
from typing import Dict, Any, Optional, List
from datetime import datetime
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_google_community import GoogleSearchAPIWrapper
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.exceptions import LangChainException
import gradio as gr

# 載入 .env 檔案（會自動將金鑰注入系統環境變數中）
load_dotenv()

# 配置日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('search_system.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class SearchSystemConfig:
    """系統配置類 (維持寫死，方便 GitHub 開源展示)"""
    # 模型配置
    SEARCH_PROCESSOR_MODEL = "gpt-4.1"
    REFLECTION_MODEL = "gpt-4.1-mini"
    
    # 溫度參數
    SEARCH_PROCESSOR_TEMP = 0.3
    REFLECTION_MODEL_TEMP = 0.7
    
    # 搜索配置
    MAX_SEARCH_RESULTS = 10
    MAX_ITERATIONS = 5
    DEFAULT_ITERATIONS = 2
    
    # 緩存配置
    ENABLE_CACHE = True
    CACHE_TTL = 3600  # 1小時

class EnhancedGoogleSearchSystem:
    def __init__(self):
        # Initialize Google search tool
        self.search = GoogleSearchAPIWrapper()
        
        # Initialize LLMs - using GPT-4o-mini for advanced processing
        self.search_processor = ChatOpenAI(temperature=0.3, model="gpt-4.1")
        self.reflection_model = ChatOpenAI(temperature=0.7, model="gpt-4.1-mini")
        
        # Create search processing prompt template
        self.search_processing_prompt = ChatPromptTemplate.from_template("""
You are a multilingual search result analyst and organizer. Your task is to transform raw Google search results into a well-organized, readable format.

MOST IMPORTANT RULE: You must respond ENTIRELY in English, regardless of the language of the search results.

Original search query:
{query}

The following are raw Google search results:
{raw_search_result}

Please perform the following:
1. Identify the domain of the query (e.g., weather, news, products, people, etc.)
2. Extract the most relevant information related to the query
3. Remove duplicate or irrelevant content
4. Organize the information in a logical structure (by importance, chronology, or topic)
5. Present the processed results in a clear, structured format
6. For domain-specific queries (like weather), add specific data points (temperature ranges, weather conditions, etc.)

Output the processed results in Markdown format. If the search results are insufficient to answer the query, explain what information is missing.
        """)
        
        # Create reflection prompt template
        self.reflection_prompt = ChatPromptTemplate.from_template("""
You are a search reflection expert, responsible for analyzing and improving search results.

MOST IMPORTANT RULE: You must respond ENTIRELY in English, regardless of the language of the search results.

Original query:
{query}

The following are the processed search results:
{processed_search_result}

Please provide a comprehensive analysis of these results. Consider the following points:
1. Did the search results find relevant and useful information?
2. Did the search miss any important information?
3. Based on the search results, provide a comprehensive and accurate answer.

Your analysis and final answer:
        """)
    
    def search_and_process(self, query: str) -> Dict[str, Any]:
        print(f"搜索: '{query}'...")
        
        # 執行Google搜索
        raw_search_result = self.search.run(query)
        print("搜索完成。處理結果中...")
        
        processing_chain = self.search_processing_prompt | self.search_processor
        processed_result = processing_chain.invoke({
            "query": query, 
            "raw_search_result": raw_search_result
        })
        
        reflection_chain = self.reflection_prompt | self.reflection_model
        reflection = reflection_chain.invoke({
            "query": query, 
            "processed_search_result": processed_result.content
        })
        
        return {
            "query": query,
            "raw_search_result": raw_search_result,
            "processed_search_result": processed_result.content,
            "reflection": reflection.content
        }
    
    def iterative_search(self, initial_query: str, iterations: int = 2) -> Dict[str, Any]:
        """執行多輪迭代搜索和處理"""
        current_query = initial_query
        results = []
        
        for i in range(iterations):
            print(f"\n執行第 {i+1}/{iterations} 輪搜索...")
            
            # 執行當前查詢
            result = self.search_and_process(current_query)
            results.append(result)
            
            if i == iterations - 1:
                break
                
            # 創建改進查詢的提示
            improve_prompt = ChatPromptTemplate.from_template("""
Based on the following search results and reflection, generate an improved search query:
                                                              
Original query: {query}
                                                              
Processed search results: {processed_search_result}
                                                              
Reflection analysis: {reflection}
                                                              
Please generate a more precise search query to obtain better results:
            """)
            
            # 生成改進的查詢
            chain = improve_prompt | self.reflection_model
            response = chain.invoke({
                "query": current_query,
                "processed_search_result": result["processed_search_result"],
                "reflection": result["reflection"]
            })
            
            current_query = response.content.strip()
            print(f"改進的查詢: '{current_query}'")
        
        # 總結結果
        summary_prompt = ChatPromptTemplate.from_template("""
Based on the following multi-round search and reflection, generate a comprehensive final answer:
                                                          
Original query: {original_query}
                                                          
Search and reflection history:
                                                          
{search_history}
                                                          
Please provide a comprehensive, accurate, and in-depth final answer.:
        """)
        
        # 格式化搜索歷史
        search_history = ""
        for i, result in enumerate(results):
            search_history += f"第 {i+1} 輪:\n"
            search_history += f"查詢: {result['query']}\n"
            search_history += f"處理後的搜索結果: {result['processed_search_result']}\n"
            search_history += f"反思: {result['reflection']}\n\n"
        
        # 生成最終總結
        chain = summary_prompt | self.reflection_model
        summary = chain.invoke({
            "original_query": initial_query,
            "search_history": search_history
        })
        
        return {
            "original_query": initial_query,
            "iterations": results,
            "final_answer": summary.content
        }

# Gradio UI 函數
def single_search(query):
    system = EnhancedGoogleSearchSystem()
    result = system.search_and_process(query)
    return (
        result["raw_search_result"], 
        result["processed_search_result"], 
        result["reflection"]
    )

def iterative_search(query, iterations):
    system = EnhancedGoogleSearchSystem()
    result = system.iterative_search(query, iterations=int(iterations))
    
    # 格式化詳細結果
    detailed_results = ""
    for i, iteration in enumerate(result["iterations"]):
        detailed_results += f"## 第 {i+1} 輪\n\n"
        detailed_results += f"**查詢:** {iteration['query']}\n\n"
        detailed_results += f"**處理後的搜索結果:**\n{iteration['processed_search_result']}\n\n"
        detailed_results += f"**反思:**\n{iteration['reflection']}\n\n"
        detailed_results += "---\n\n"
    
    return detailed_results, result["final_answer"]

def check_api_keys():
    keys_status = {
        "OPENAI_API_KEY": bool(os.environ.get("OPENAI_API_KEY")),
        "GOOGLE_CSE_ID": bool(os.environ.get("GOOGLE_CSE_ID")),
        "GOOGLE_API_KEY": bool(os.environ.get("GOOGLE_API_KEY"))
    }
    
    all_set = all(keys_status.values())
    
    if all_set:
        return "✅ 所有API密鑰已配置。系統已準備就緒。"
    else:
        missing = [key for key, status in keys_status.items() if not status]
        return f"❌ 缺少API密鑰: {', '.join(missing)}。請配置這些密鑰。"


# 創建Gradio界面
def create_ui():
    with gr.Blocks(title="Web Search System") as app:
        gr.Markdown("# Web Search System")
        gr.Markdown("This system uses Google Search and GPT models to optimize and process search results.")
        
        status = gr.Markdown(check_api_keys())
        
        with gr.Tabs():
            with gr.TabItem("Single Search"):
                with gr.Row():
                    with gr.Column():
                        single_query = gr.Textbox(label="Search Query", placeholder="Enter your question...")
                        single_search_button = gr.Button("Search & Analyze")
                
                with gr.Row():
                    with gr.Column():
                        raw_search_results = gr.Textbox(label="Raw Search Results", lines=5)
                        processed_search_results = gr.Markdown(label="Processed Search Results")
                        reflection_output = gr.Textbox(label="Reflection & Analysis", lines=5)
                
                single_search_button.click(
                    fn=single_search,
                    inputs=[single_query],
                    outputs=[raw_search_results, processed_search_results, reflection_output]
                )
            
            with gr.TabItem("Iterative Search"):
                with gr.Row():
                    with gr.Column():
                        iterative_query = gr.Textbox(label="Search Query", placeholder="Enter your question...")
                        iter_count = gr.Slider(minimum=1, maximum=5, value=2, step=1, label="Number of Iterations")
                        iterative_search_button = gr.Button("Start Iterative Search")
                
                with gr.Row():
                    with gr.Column():
                        detailed_output = gr.Markdown(label="Detailed Search Process")
                        final_answer = gr.Markdown(label="Final Answer")
                
                iterative_search_button.click(
                    fn=iterative_search,
                    inputs=[iterative_query, iter_count],
                    outputs=[detailed_output, final_answer]
                )
        
        gr.Markdown("## How to Use")
        gr.Markdown("""
        1. **Single Search:** Enter a query and get immediate results with analysis.
        2. **Iterative Search:** The system will iteratively refine your query for better results.
        
        Make sure all API keys are properly configured before use.
        """)
    
    return app

# 使用示例
if __name__ == "__main__":
    # 創建並啟動UI
    app = create_ui()
    app.launch(share=False)  # 設置share=False以不生成公共鏈接