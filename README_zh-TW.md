<div id="top">

<div align="center">

<img src="https://raw.githubusercontent.com/eli64s/readme-ai/main/docs/docs/assets/svg/purple.svg" width="30%" alt="Project Logo"/>

# 🔍 Reflexion Search Agent (反思搜尋代理)

*基於 LangGraph、LangChain 與多搜尋引擎驅動的自主反思搜尋 Agent*

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg?style=flat&logo=Python&logoColor=white)](https://www.python.org/)
[![LangChain](https://img.shields.io/badge/LangChain-Core-1C3C3C.svg?style=flat&logo=LangChain&logoColor=white)](https://www.langchain.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-FF4B4B.svg?style=flat&logo=LangChain&logoColor=white)](https://www.langchain.com/langgraph)
[![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4.1-412991.svg?style=flat&logo=OpenAI&logoColor=white)](https://openai.com/)
[![Gradio](https://img.shields.io/badge/Gradio-UI-FF7C00.svg?style=flat&logo=Gradio&logoColor=white)](https://gradio.app/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE.md)

---

**語言 (Languages):**
**繁體中文** | [ 🌐 English ](README.md)

</div>

---

## 📌 目錄

- [總覽](#-總覽)
- [系統架構](#-系統架構)
- [核心特色](#-核心特色)
- [專案目錄結構](#-專案目錄結構)
- [腳本實作比較](#-腳本實作比較)
- [快速開始](#-快速開始)
  - [前置需求](#前置需求)
  - [安裝步驟](#安裝步驟)
  - [環境變數設定](#環境變數設定)
  - [執行應用程式](#執行應用程式)
- [授權條款](#-授權條款)

---

## 💡 總覽

**Reflexion Search Agent** 是一個實作 **Reflexion** 代理模式的智慧迭代網頁搜尋系統。系統不會直接將搜尋引擎的原始結果傳回給使用者，而是透過多節點工作流進行自主優化：
1. **搜尋與整理 (Search & Process)**：呼叫 Google 或 Brave 搜尋 API，將結果整理為結構化 Markdown 並標註來源可信度。
2. **反思與批判 (Reflect & Critique)**：分析現有資訊是否充足、評估來源一致性與發掘資訊漏洞。
3. **查詢改寫與迭代 (Iterative Refinement)**：根據反思報告自動改寫關鍵字，進入下一輪搜尋，直到獲取充分資訊。
4. **綜合回答與快答 (Synthesize & Condense)**：整合多輪結果生成完整報告，並產出小於 100 字的濃縮快答。

---

## 🏗️ 系統架構

主要實作版本（`reflexion_LangGragh.py`）採用 **LangGraph** `StateGraph` 狀態機建構：

```mermaid
flowchart TD
    Start([使用者輸入查詢]) --> SearchNode[1. 搜尋節點 Search Node<br/>Google / Brave Search API]
    SearchNode --> ReflectNode[2. 反思節點 Reflect Node<br/>來源驗證與缺口分析]
    ReflectNode --> Condition{資訊已充分 或<br/>達到最大迭代次數？}
    Condition -- 否 --> RefineNode[3. 關鍵字優化節點 Refine Node<br/>生成精準搜尋關鍵字]
    RefineNode --> SearchNode
    Condition -- 是 / 早停 --> SummarizeNode[4. 總結節點 Summarize Node<br/>產出最終解答與濃縮快答]
    SummarizeNode --> End([輸出結果至 Gradio UI])
```

---

## 🚀 核心特色

* **LangGraph 狀態機引擎**：基於 Graph 的狀態驅動設計，節點權責分明，支援靈活的循環控制。
* **智慧早停機制 (Smart Early-Stopping)**：當反思節點判定「資料已充分」時，自動提前中止搜尋迴圈，顯著降低 API 成本與回應延遲。
* **多搜尋引擎降級備援 (Search Fallback)**：優先使用 **Google Custom Search API**，若金鑰失效或失敗則自動切換至 **Brave Search API**。
* **多 LLM 服務商支援**：同時支援 **OpenAI** 原生 API 與 **OpenRouter** API 端點。
* **快取機制 (In-Memory Caching)**：內建 `SimpleCache` 支援 TTL 設定，避免短時間內重複搜尋與 LLM 額度浪費。
* **計算工具**：問題需要計算時，模型會寫 Python 交給 [Monty](https://github.com/pydantic/monty) 沙箱執行（`monty_tool.py`），程式和結果會附在回答後面。沙箱讀不到檔案、網路和環境變數；不能用 numpy、pandas。`.env` 設 `ENABLE_PYTHON_TOOL=0` 可關閉。`python compare_calc.py` 可比較有沒有工具的答對率。
* **Gradio 互動介面**：提供單次搜尋與多輪深度搜尋雙分頁，支援即時 API 狀態檢查與 JSON 結果匯出。

---

## 📁 專案目錄結構

```sh
reflexion_search/
├── reflexion_LangGragh.py   # 主程式（LangGraph StateGraph 引擎）
├── reflexion.py             # 舊版程序化 OOP 實作（參見 README_old.md）
├── reflexion_simple.py      # 舊版極簡實作（參見 README_old.md）
├── monty_tool.py            # run_python 計算工具（Monty 沙箱）
├── compare_calc.py          # 比較有沒有計算工具的答對率
├── requirements.txt         # Python 依賴套件
├── .env.example             # 環境變數設定範本
├── README.md                # 英文說明文件 (Primary)
├── README_zh-TW.md          # 繁體中文說明文件
└── README_old.md            # 舊版實作之歷史說明文件
```

---

## ⚖️ 腳本實作比較

| 腳本檔案 | 引擎 / 架構 | 搜尋服務商 | LLM 服務商 | 早停機制 | 預設 Port |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[reflexion_LangGragh.py](reflexion_LangGragh.py)** *(推薦)* | **LangGraph StateGraph** | Google CSE + Brave 備援 | OpenAI + OpenRouter | ✅ 支援 | `7861` |
| **[reflexion.py](reflexion.py)** | 程序化 OOP | Google CSE | OpenAI | ❌ 固定輪數 | `7860` |
| **[reflexion_simple.py](reflexion_simple.py)** | 極簡 Pipeline | Google CSE | OpenAI | ❌ 固定輪數 | 動態分配 |

---

## 🛠️ 快速開始

### 前置需求

* **Python 3.11+**
* **pip** 套件管理工具

### 安裝步驟

1. **複製專案庫：**
   ```sh
   git clone https://github.com/rowing195/reflexion_search.git
   cd reflexion_search
   ```

2. **安裝依賴套件：**
   ```sh
   pip install -r requirements.txt
   ```

### 環境變數設定

複製 `.env.example` 或在專案根目錄建立 `.env` 檔案：

```env
# LLM 憑證（至少提供一組）
OPENAI_API_KEY=sk-...
OPENROUTER_API_KEY=sk-or-v1-...

# 搜尋 API 憑證（提供 Google CSE 或 Brave API）
GOOGLE_API_KEY=AIzaSy...
GOOGLE_CSE_ID=...
BRAVE_API_KEY=BSA...

# 模型參數選擇（可選）
SEARCH_PROCESSOR_MODEL=gpt-4.1
REFLECTION_MODEL=gpt-4.1-mini
```

### 執行應用程式

啟動主程式（LangGraph 版本）：

```sh
python reflexion_LangGragh.py
```

瀏覽器開啟 **http://localhost:7861** 即可使用 Gradio 界面進行搜尋。

---

## 📄 授權條款

本專案採用 [MIT License](LICENSE.md) 授權。
Copyright © 2026 rowing195.

<div align="right">

[![返回頁首](https://img.shields.io/badge/-BACK_TO_TOP-151515?style=flat-square)](#top)

</div>
