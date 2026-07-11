import logging
import os
import json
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
    
class SearchCache:
    """簡單的搜索結果緩存"""
    def __init__(self, ttl: int = 3600):
        self._cache = {}
        self._ttl = ttl
    
    def get(self, key: str) -> Optional[Dict]:
        """獲取緩存結果"""
        if key in self._cache:
            data, timestamp = self._cache[key]
            if (datetime.now() - timestamp).seconds < self._ttl:
                return data
            else:
                del self._cache[key]
        return None
    
    def set(self, key: str, value: Dict):
        """設置緩存"""
        self._cache[key] = (value, datetime.now())
    
    def clear(self):
        """清空緩存"""
        self._cache.clear()

class EnhancedGoogleSearchSystem:
    def __init__(self, config: Optional[SearchSystemConfig] = None):
        """初始化增強的Google搜索系統
        
        Args:
            config: 系統配置對象，如果為None則使用默認配置
        """
        self.config = config or SearchSystemConfig()
        self.cache = SearchCache(ttl=self.config.CACHE_TTL) if self.config.ENABLE_CACHE else None
        
        try:
            # 初始化 Google 搜索工具
            self.search = GoogleSearchAPIWrapper(k=self.config.MAX_SEARCH_RESULTS)
            
            # 初始化 LLMs
            self.search_processor = ChatOpenAI(
                temperature=self.config.SEARCH_PROCESSOR_TEMP, 
                model=self.config.SEARCH_PROCESSOR_MODEL,
                request_timeout=60,
                max_retries=3
            )
            self.reflection_model = ChatOpenAI(
                temperature=self.config.REFLECTION_MODEL_TEMP, 
                model=self.config.REFLECTION_MODEL,
                request_timeout=60,
                max_retries=3
            )
            
            # 創建提示模板
            self._init_prompts()
            
            logger.info("搜索系統初始化成功")
            
        except Exception as e:
            logger.error(f"初始化失敗: {str(e)}")
            raise
    
    def _init_prompts(self):
        """初始化所有提示模板"""
        # 搜索處理提示模板
        self.search_processing_prompt = ChatPromptTemplate.from_template("""
You are a multilingual search result analyst and organizer. Your task is to transform raw Google search results into a well-organized, readable format.

IMPORTANT: You must respond in the SAME LANGUAGE as the original search query. If the query is in Chinese, respond in Chinese. If in English, respond in English.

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
7. Include source URLs for each piece of information when available
8. Rate the reliability of each source (High/Medium/Low)

Output the processed results in Markdown format with clear headings and bullet points. If the search results are insufficient to answer the query, explain what information is missing and suggest alternative search queries.

REMEMBER: Use the SAME LANGUAGE as the query for your entire response.
        """)
        
        # 反思提示模板
        self.reflection_prompt = ChatPromptTemplate.from_template("""
You are a search reflection expert, responsible for analyzing and improving search results.

IMPORTANT: You must respond in the SAME LANGUAGE as the original query. If the query is in Chinese, respond in Chinese. If in English, respond in English.

Original query:
{query}

The following are the processed search results:
{processed_search_result}

Please provide a comprehensive analysis of these results. Consider the following points:
1. Did the search results find relevant and useful information?
2. Are there any contradictions or inconsistencies in the information?
3. What is the overall quality and reliability of the sources?
4. Did the search miss any important information?
5. Based on the search results, provide a comprehensive and accurate answer.
6. Include confidence level for the answer (High/Medium/Low)
7. Suggest follow-up questions or areas for further research if applicable

Your analysis and final answer:
        """)
        
        # 查詢改進提示模板
        self.improve_prompt = ChatPromptTemplate.from_template("""
Based on the following search results and reflection, generate an improved search query that addresses the gaps or issues identified.

IMPORTANT: Generate the improved query in the SAME LANGUAGE as the original query.

Original query: {query}

Processed search results: {processed_search_result}

Reflection analysis: {reflection}

Generate a more precise search query that:
1. Addresses any information gaps identified in the reflection
2. Uses more specific keywords or phrases
3. Excludes irrelevant terms that appeared in previous results
4. May include site-specific searches if certain sources were particularly valuable
5. MUST be in the SAME LANGUAGE as the original query

Please generate ONE improved search query (not multiple options):
        """)
        
        # 最終總結提示模板
        self.summary_prompt = ChatPromptTemplate.from_template("""
Based on the following multi-round search and reflection, generate a comprehensive final answer.

IMPORTANT: You must respond in the SAME LANGUAGE as the original query. If the query is in Chinese, respond in Chinese. If in English, respond in English.

Original query: {original_query}

Search and reflection history:
{search_history}

Please provide a comprehensive final answer that:
1. Synthesizes all relevant information from multiple search rounds
2. Resolves any contradictions found across different sources
3. Provides a clear, structured response with:
   - Executive summary (2-3 sentences)
   - Detailed findings organized by topic
   - Key takeaways or recommendations
   - Confidence assessment for the overall answer
   - Limitations or caveats if any
4. Uses clear headings and formatting for readability
5. MUST be in the SAME LANGUAGE as the original query

Your comprehensive final answer:
        """)
        
        # 新增：濃縮總結提示模板
        self.condensed_summary_prompt = ChatPromptTemplate.from_template("""
Based on the following search results and analysis, provide a VERY CONCISE summary in UNDER 100 WORDS.

IMPORTANT: You MUST respond in the SAME LANGUAGE as the original query.

Original query: {query}

Full analysis:
{full_analysis}

Instructions:
1. Summarize ONLY the most essential information that directly answers the query
2. Use clear, simple language
3. Focus on key facts, findings, or conclusions
4. Omit unnecessary details, examples, or elaborations
5. MUST be under 150 words(if isn't possible, must be under 150-200 words)
6. MUST use the SAME LANGUAGE as the original query

Your concise summary:
        """)
    
    def _validate_query(self, query: str) -> bool:
        """驗證查詢的有效性
        
        Args:
            query: 搜索查詢
            
        Returns:
            bool: 查詢是否有效
        """
        if not query or not query.strip():
            return False
        if len(query) > 500:  # 查詢過長
            return False
        return True
    
    def generate_condensed_summary(self, query: str, full_analysis: str) -> str:
        """生成濃縮摘要
        
        Args:
            query: 原始查詢
            full_analysis: 完整分析結果
            
        Returns:
            濃縮的摘要（100字以內）
        """
        try:
            chain = self.condensed_summary_prompt | self.reflection_model
            result = chain.invoke({
                "query": query,
                "full_analysis": full_analysis
            })
            return result.content.strip()
        except Exception as e:
            logger.error(f"生成濃縮摘要錯誤: {str(e)}")
            return "Unable to generate summary due to an error."
    
    def search_and_process(self, query: str) -> Dict[str, Any]:
        """執行搜索並處理結果
        
        Args:
            query: 搜索查詢
            
        Returns:
            包含原始和處理後結果的字典
        """
        # 驗證查詢
        if not self._validate_query(query):
            raise ValueError("無效的查詢")
        
        # 檢查緩存
        cache_key = f"search_{query}"
        if self.cache:
            cached_result = self.cache.get(cache_key)
            if cached_result:
                logger.info(f"使用緩存結果: '{query}'")
                return cached_result
        
        try:
            logger.info(f"執行搜索: '{query}'")
            
            # 執行 Google 搜索
            raw_search_result = self.search.run(query)
            
            if not raw_search_result:
                logger.warning(f"搜索無結果: '{query}'")
                return {
                    "query": query,
                    "raw_search_result": "No results found",
                    "processed_search_result": "No search results were found for this query.",
                    "reflection": "Unable to provide analysis due to lack of search results.",
                    "condensed_summary": "No results found for this query."
                }
            
            logger.info("處理搜索結果中...")
            
            # 處理搜索結果
            processing_chain = self.search_processing_prompt | self.search_processor
            processed_result = processing_chain.invoke({
                "query": query, 
                "raw_search_result": raw_search_result
            })
            
            # 反思分析
            reflection_chain = self.reflection_prompt | self.reflection_model
            reflection = reflection_chain.invoke({
                "query": query, 
                "processed_search_result": processed_result.content
            })
            
            # 生成濃縮摘要
            condensed_summary = self.generate_condensed_summary(query, reflection.content)
            
            result = {
                "query": query,
                "raw_search_result": raw_search_result,
                "processed_search_result": processed_result.content,
                "reflection": reflection.content,
                "condensed_summary": condensed_summary,
                "timestamp": datetime.now().isoformat()
            }
            
            # 存入緩存
            if self.cache:
                self.cache.set(cache_key, result)
            
            return result
            
        except LangChainException as e:
            logger.error(f"LangChain 錯誤: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"搜索處理錯誤: {str(e)}")
            raise
    
    def iterative_search(self, initial_query: str, iterations: int = None) -> Dict[str, Any]:
        """執行多輪迭代搜索和處理
        
        Args:
            initial_query: 初始查詢
            iterations: 迭代次數，如果為None則使用默認值
            
        Returns:
            包含所有迭代結果和最終答案的字典
        """
        if iterations is None:
            iterations = self.config.DEFAULT_ITERATIONS
            
        iterations = min(iterations, self.config.MAX_ITERATIONS)
        
        current_query = initial_query
        results = []
        seen_queries = {initial_query}  # 避免重複查詢
        
        try:
            for i in range(iterations):
                logger.info(f"執行第 {i+1}/{iterations} 輪搜索...")
                
                # 執行當前查詢
                result = self.search_and_process(current_query)
                results.append(result)
                
                # 如果是最後一輪，跳出循環
                if i == iterations - 1:
                    break
                
                # 生成改進的查詢
                chain = self.improve_prompt | self.reflection_model
                response = chain.invoke({
                    "query": current_query,
                    "processed_search_result": result["processed_search_result"],
                    "reflection": result["reflection"]
                })
                
                improved_query = response.content.strip()
                
                # 檢查是否為重複查詢
                if improved_query in seen_queries:
                    logger.warning(f"檢測到重複查詢，停止迭代: '{improved_query}'")
                    break
                
                seen_queries.add(improved_query)
                current_query = improved_query
                logger.info(f"改進的查詢: '{current_query}'")
            
            # 格式化搜索歷史
            search_history = self._format_search_history(results)
            
            # 生成最終總結
            chain = self.summary_prompt | self.reflection_model
            summary = chain.invoke({
                "original_query": initial_query,
                "search_history": search_history
            })
            
            # 生成濃縮摘要
            condensed_summary = self.generate_condensed_summary(initial_query, summary.content)
            
            return {
                "original_query": initial_query,
                "iterations": results,
                "final_answer": summary.content,
                "condensed_summary": condensed_summary,
                "total_iterations": len(results),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"迭代搜索錯誤: {str(e)}")
            raise
    
    def _format_search_history(self, results: List[Dict]) -> str:
        """格式化搜索歷史記錄
        
        Args:
            results: 搜索結果列表
            
        Returns:
            格式化的搜索歷史字符串
        """
        search_history = ""
        for i, result in enumerate(results):
            search_history += f"Round {i+1}:\n"
            search_history += f"Query: {result['query']}\n"
            search_history += f"Processed Results: {result['processed_search_result']}\n"
            search_history += f"Reflection: {result['reflection']}\n\n"
        return search_history

# Gradio UI 函數
def single_search(query):
    """單次搜索的 UI 處理函數"""
    if not query.strip():
        return "Please enter a search query.", "", "", ""
    
    try:
        system = EnhancedGoogleSearchSystem()
        result = system.search_and_process(query)
        return (
            result["raw_search_result"], 
            result["processed_search_result"], 
            result["reflection"],
            result["condensed_summary"]
        )
    except Exception as e:
        error_msg = f"Error occurred: {str(e)}"
        logger.error(error_msg)
        return error_msg, error_msg, error_msg, error_msg

def iterative_search(query, iterations):
    """迭代搜索的 UI 處理函數"""
    if not query.strip():
        return "Please enter a search query.", "", ""
    
    try:
        system = EnhancedGoogleSearchSystem()
        result = system.iterative_search(query, iterations=int(iterations))
        
        # 格式化詳細結果（英文界面）
        detailed_results = ""
        for i, iteration in enumerate(result["iterations"]):
            detailed_results += f"## Round {i+1}\n\n"
            detailed_results += f"**Query:** {iteration['query']}\n\n"
            detailed_results += f"**Processed Results:**\n{iteration['processed_search_result']}\n\n"
            detailed_results += f"**Reflection:**\n{iteration['reflection']}\n\n"
            detailed_results += "---\n\n"
        
        return detailed_results, result["final_answer"], result["condensed_summary"]
    except Exception as e:
        error_msg = f"Error occurred: {str(e)}"
        logger.error(error_msg)
        return error_msg, error_msg, error_msg

def check_api_keys():
    """檢查 API 密鑰配置狀態"""
    keys_status = {
        "OPENAI_API_KEY": bool(os.environ.get("OPENAI_API_KEY")),
        "GOOGLE_CSE_ID": bool(os.environ.get("GOOGLE_CSE_ID")),
        "GOOGLE_API_KEY": bool(os.environ.get("GOOGLE_API_KEY"))
    }
    
    all_set = all(keys_status.values())
    
    if all_set:
        return "✅ All API keys are configured. System is ready."
    else:
        missing = [key for key, status in keys_status.items() if not status]
        return f"❌ Missing API keys: {', '.join(missing)}. Please configure these keys."

def export_results(results_text):
    """導出搜索結果為 JSON 文件"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"search_results_{timestamp}.json"
    
    try:
        # 這裡簡化處理，實際應用中可能需要更複雜的格式化
        export_data = {
            "timestamp": datetime.now().isoformat(),
            "results": results_text
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        
        return f"Results exported to {filename}"
    except Exception as e:
        return f"Export failed: {str(e)}"

# 創建 Gradio 界面
def create_ui():
    """創建並配置 Gradio UI"""
    # 自定義 CSS
    custom_css = """
    .gradio-container {
        font-family: 'Arial', sans-serif;
    }
    .markdown-text {
        line-height: 1.6;
    }
    .condensed-result {
        background-color: #f0f8ff;
        padding: 15px;
        border-radius: 8px;
        border: 2px solid #1e90ff;
        font-weight: bold;
        margin: 10px 0;
    }
    """
    
    with gr.Blocks(title="Enhanced Web Search System", css=custom_css) as app:
        gr.Markdown("# 🔍 Enhanced Web Search System")
        gr.Markdown("""
        This intelligent search system uses Google Search API and advanced GPT models to provide comprehensive, 
        analyzed search results. It can perform single searches or iterative searches that refine queries 
        automatically for better results.
        """)
        
        # API 狀態顯示
        with gr.Row():
            status = gr.Markdown(check_api_keys())
            refresh_btn = gr.Button("🔄 Refresh Status", scale=0)
            refresh_btn.click(check_api_keys, outputs=status)
        
        with gr.Tabs():
            # 單次搜索標籤
            with gr.TabItem("🔎 Single Search"):
                gr.Markdown("### Perform a single search with comprehensive analysis")
                
                with gr.Row():
                    with gr.Column():
                        single_query = gr.Textbox(
                            label="Search Query",
                            placeholder="Enter your question or search terms...",
                            lines=2
                        )
                        single_search_button = gr.Button("🚀 Search & Analyze", variant="primary")
                
                # 濃縮結果顯示在最上方
                gr.Markdown("### 🎯 Quick Answer")
                condensed_single_result = gr.Textbox(
                    label="Condensed Result",
                    lines=3,
                    elem_classes=["condensed-result"]
                )
                
                # 詳細結果折疊顯示
                with gr.Accordion("📋 Detailed Search Process", open=False):
                    with gr.Row():
                        with gr.Column():
                            with gr.Accordion("📄 Raw Search Results", open=False):
                                raw_search_results = gr.Textbox(
                                    label="Raw Results",
                                    lines=10,
                                    max_lines=20
                                )
                            
                            gr.Markdown("### 📊 Processed Search Results")
                            processed_search_results = gr.Markdown(label="Processed Results")
                            
                            gr.Markdown("### 🤔 Analysis & Reflection")
                            reflection_output = gr.Textbox(
                                label="Analysis",
                                lines=8,
                                max_lines=15
                            )
                
                # 示例查詢
                gr.Examples(
                    examples=[
                        "Latest developments in quantum computing",
                        "Climate change impact on global agriculture",
                        "Best practices for remote team management",
                        "AI ethics and responsible development"
                    ],
                    inputs=single_query
                )
                
                single_search_button.click(
                    fn=single_search,
                    inputs=[single_query],
                    outputs=[raw_search_results, processed_search_results, reflection_output, condensed_single_result]
                )
            
            # 迭代搜索標籤
            with gr.TabItem("🔄 Iterative Search"):
                gr.Markdown("### Perform iterative searches with automatic query refinement")
                
                with gr.Row():
                    with gr.Column():
                        iterative_query = gr.Textbox(
                            label="Initial Search Query",
                            placeholder="Enter your question for deep research...",
                            lines=2
                        )
                        iter_count = gr.Slider(
                            minimum=1,
                            maximum=5,
                            value=2,
                            step=1,
                            label="Number of Iterations",
                            info="More iterations = deeper research but longer processing time"
                        )
                        iterative_search_button = gr.Button("🔍 Start Deep Search", variant="primary")
                
                # 濃縮結果顯示在最上方
                gr.Markdown("### 🎯 Quick Answer")
                condensed_iterative_result = gr.Textbox(
                    label="Condensed Result",
                    lines=3,
                    elem_classes=["condensed-result"]
                )
                
                # 詳細結果折疊顯示
                with gr.Accordion("📋 Detailed Search Process", open=False):
                    with gr.Row():
                        with gr.Column():
                            gr.Markdown("### 📝 Detailed Search Process")
                            detailed_output = gr.Markdown(label="Search Progress")
                            
                            gr.Markdown("### 📌 Full Comprehensive Answer")
                            final_answer = gr.Markdown(label="Final Answer")
                
                # 導出按鈕
                with gr.Row():
                    export_btn = gr.Button("💾 Export Results", variant="secondary")
                    export_status = gr.Textbox(label="Export Status", visible=False)
                
                # 示例查詢
                gr.Examples(
                    examples=[
                        ["Impact of blockchain on supply chain management", 3],
                        ["Future of renewable energy technologies", 2],
                        ["Machine learning applications in healthcare", 4],
                        ["Sustainable urban development strategies", 3]
                    ],
                    inputs=[iterative_query, iter_count]
                )
                
                iterative_search_button.click(
                    fn=iterative_search,
                    inputs=[iterative_query, iter_count],
                    outputs=[detailed_output, final_answer, condensed_iterative_result]
                )
                
                export_btn.click(
                    fn=export_results,
                    inputs=[final_answer],
                    outputs=[export_status]
                ).then(
                    lambda: gr.update(visible=True),
                    outputs=[export_status]
                )
        
        # 使用說明
        with gr.Accordion("📖 How to Use", open=False):
            gr.Markdown("""
            ### Single Search Mode
            1. Enter your search query in the text box
            2. Click "Search & Analyze" to get results
            3. View the condensed answer (under 100 words) at the top
            4. Expand "Detailed Search Process" for full analysis
            
            ### Iterative Search Mode
            1. Enter your initial query
            2. Select number of iterations (2-5 recommended)
            3. Click "Start Deep Search"
            4. View the condensed answer (under 100 words) at the top
            5. Expand "Detailed Search Process" for full analysis
            
            ### Tips for Better Results
            - Be specific but not too narrow in your queries
            - Use iterative search for complex topics requiring multiple perspectives
            - The condensed answer provides quick insights
            - Check detailed results for comprehensive information
            - Export important results for future reference
            
            ### API Configuration
            Ensure all required API keys are properly configured:
            - **OPENAI_API_KEY**: For GPT models
            - **GOOGLE_CSE_ID**: Google Custom Search Engine ID
            - **GOOGLE_API_KEY**: Google API key for search
            """)
        
        # 關於部分
        with gr.Accordion("ℹ️ About", open=False):
            gr.Markdown("""
            ### Enhanced Web Search System
            
            **Version:** 2.1
            **Last Updated:** 2025
            
            This system combines the power of Google Search with advanced language models to provide:
            - Intelligent search result processing
            - Automatic query refinement
            - Comprehensive analysis and synthesis
            - Multi-round iterative searching
            - **NEW**: Condensed summaries under 100 words
            
            **Features:**
            - Real-time web search integration
            - Advanced NLP processing with GPT-4.1
            - Caching for improved performance
            - Export functionality for results
            - Detailed logging and error handling
            - Quick answers for fast insights
            
            **Privacy Note:** All searches are logged for debugging purposes. 
            No personal information is stored beyond the search queries themselves.
            """)
    
    return app

# 主程序入口
if __name__ == "__main__":
    try:
        # 創建並啟動 UI
        app = create_ui()
        
        # 配置啟動參數
        app.launch(
            share=False,  # 不生成公共鏈接
            server_name="0.0.0.0",  # 允許外部訪問
            server_port=7860,  # 指定端口
            show_error=True,  # 顯示錯誤信息
            debug=False  # 生產環境設為 False
        )
    except Exception as e:
        logger.error(f"應用啟動失敗: {str(e)}")
        raise