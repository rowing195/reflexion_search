<div id="top">

<!-- HEADER STYLE: CLASSIC -->
<div align="center">

<img src="https://raw.githubusercontent.com/eli64s/readme-ai/main/docs/docs/assets/svg/purple.svg" width="30%" style="position: relative; top: 0; right: 0;" alt="Project Logo"/>

# <code>❯ Reflexion Search（舊版）</code>

<em>Google 搜尋 × OpenAI 的迭代式反思搜尋代理</em>

<!-- BADGES -->
<img src="https://img.shields.io/badge/Python-3776AB.svg?style=flat&logo=Python&logoColor=white" alt="Python">
<img src="https://img.shields.io/badge/LangChain-1C3C3C.svg?style=flat&logo=LangChain&logoColor=white" alt="LangChain">
<img src="https://img.shields.io/badge/OpenAI-412991.svg?style=flat&logo=OpenAI&logoColor=white" alt="OpenAI">
<img src="https://img.shields.io/badge/Gradio-FF7C00.svg?style=flat&logo=Gradio&logoColor=white" alt="Gradio">

</div>
<br>

> [!NOTE]
> 本文件說明專案改用 LangGraph 重寫**之前**的兩個實作——`reflexion.py` 與 `reflexion_simple.py`。
> 目前預設版本（`reflexion_LangGragh.py`）請見 [README.md](README.md)。

---

## 目錄

- [目錄](#目錄)
- [總覽](#總覽)
- [功能特色](#功能特色)
- [技術棧](#技術棧)
- [專案索引](#專案索引)
- [快速開始](#快速開始)
  - [前置需求](#前置需求)
  - [安裝](#安裝)
  - [使用方式](#使用方式)
- [參數設定](#參數設定)
- [授權](#授權)

---

## 總覽

這兩份腳本把 Google 自訂搜尋 API 包進一個會自我批判的 LLM 迴圈。搜尋結果不會原封不動回傳：一個模型負責**整理**（去重、分類、依重要性排序、標註來源可信度），第二個模型負責**反思**（資訊是否充分？來源是否矛盾？漏了什麼？），再依據反思**改寫查詢**進入下一輪。最後綜合所有回合，產出一份完整答案（`reflexion.py` 另外附上濃縮快答）。

設計沿用 **Reflexion** 代理模式——以語言化的自我回饋作為每次嘗試之間的改進訊號，而非更新權重。這套邏輯後來被重寫成以 LangGraph `StateGraph` 明確表達的狀態機（見 [README.md](README.md)），本文件保留說明是為了讓兩個舊版腳本仍可被理解與執行。

---

## 功能特色

|     | 元件 | 說明 |
| :-- | :--- | :--- |
| 🔍  | **搜尋結果整理** | 將原始 Google 結果改寫為結構化 Markdown——去重、依主題分組、依重要性排序，每筆附上來源網址與 High/Medium/Low 可信度評級。 |
| 🤔  | **反思分析** | 由另一個模型檢視整理後的結果：資訊是否充分、來源之間是否矛盾、來源品質如何、漏了哪些面向，並給出信心水準與後續研究方向。 |
| 🔄  | **迭代改進** | 1–5 輪（預設 2 輪）。每一輪的查詢由前一輪的反思生成；若改寫出的查詢與先前重複，會提前中止迭代。 |
| 🎯  | **濃縮快答**（僅 `reflexion.py`） | 每次搜尋額外產出一段濃縮摘要（目標約 100 字，上限 200 字），顯示在詳細結果之上。 |
| 🌏  | **語言行為** | `reflexion.py` 要求每個 prompt 以查詢的語言回答；`reflexion_simple.py` 則刻意固定輸出英文。 |
| ⚡  | **記憶體快取**（僅 `reflexion.py`） | `SearchCache` 以查詢字串為 key，TTL 一小時——重複查詢可同時省下搜尋 API 與 LLM 呼叫，僅存在於行程內，重啟即清空。 |
| 🛡️  | **穩健性**（僅 `reflexion.py`） | 查詢驗證（非空、≤ 500 字元）、60 秒請求逾時、自動重試 3 次，並將結構化日誌寫入 `search_system.log`。 |
| 🖥️  | **Gradio 介面** | `reflexion.py` 為雙分頁（單次／迭代）並附即時 API 金鑰狀態檢查、可折疊詳細面板、範例查詢與 JSON 匯出；`reflexion_simple.py` 為對應功能的精簡版本，無匯出。 |

---

## 技術棧

| 層次 | 選用 | 在本系統中的角色 |
| :--- | :--- | :--- |
| 流程編排 | **LangChain** | 提供 prompt 模板與模型調用，以管線語法組合——`self.search_processing_prompt \| self.search_processor`。迴圈的每個階段都是這樣一條 chain。 |
| 主推理 | **OpenAI `gpt-4.1`** | 搜尋結果處理器。溫度壓低到 0.3，因為整理檢索到的事實必須忠於原始來源。 |
| 反思 | **OpenAI `gpt-4.1-mini`** | 負責反思、查詢改寫、最終綜合與濃縮摘要。溫度 0.7——改寫需要一些變化性；且多數呼叫由這個較便宜的模型承擔。 |
| 檢索 | **Google Custom Search API** | 透過 `langchain-google-community` 的 `GoogleSearchAPIWrapper` 進行即時網頁搜尋。 |
| 介面 | **Gradio** | 以 `gr.Blocks` 建構分頁、折疊區、滑桿與範例，無需前端建置流程。 |
| 設定 | **python-dotenv** | `load_dotenv()` 在載入時把 `.env` 讀進環境變數，LangChain 與 Google 用戶端會自動取用。 |

---

## 專案索引

| 檔案 | 說明 |
| :--- | :--- |
| [reflexion.py](reflexion.py) | 完整版。含 `SearchSystemConfig`（模型、溫度、上限、快取 TTL）、`SearchCache`，以及帶有五個 prompt 模板的 `EnhancedGoogleSearchSystem`——處理、反思、查詢改進、最終綜合、濃縮摘要。另有驗證、重試、日誌、重複查詢偵測、JSON 匯出與完整 Gradio UI。服務綁定於 `0.0.0.0:7860`。 |
| [reflexion_simple.py](reflexion_simple.py) | 同一套迴圈的精簡版，只有兩個 prompt，沒有快取、驗證或匯出。是理解「搜尋 → 整理 → 反思 → 迭代」架構最清楚的入口。輸出固定為英文。 |

---

## 快速開始

### 前置需求

- **Python 3.10+**（現行 `gradio` 與 `langchain` 版本的要求）
- **pip**
- 三組憑證（**不在**專案根目錄的 `.env.example` 範本中，需自行加入 `.env`）：
  - 可使用 `gpt-4.1` 與 `gpt-4.1-mini` 的 **OpenAI** 帳號
  - **Google 可程式化搜尋引擎**——至 [programmablesearchengine.google.com](https://programmablesearchengine.google.com) 取得 CSE ID
  - 已啟用 **Custom Search API** 的 **Google Cloud API 金鑰**

### 安裝

```sh
git clone https://github.com/rowing195/reflexion_search.git
cd reflexion_search
pip install -r requirements.txt
```

在 `.env` 中補上三組金鑰：

```env
OPENAI_API_KEY=sk-...          # OpenAI API 金鑰
GOOGLE_CSE_ID=...              # 可程式化搜尋引擎 ID
GOOGLE_API_KEY=...             # 已啟用 Custom Search API 的 Google Cloud 金鑰
```

`.env` 已列在 `.gitignore` 中——請保持原樣。

### 使用方式

完整版：

```sh
python reflexion.py
```

精簡版：

```sh
python reflexion_simple.py
```

完整版開啟 **http://localhost:7860**；精簡版由 `app.launch(share=False)` 啟動，網址與埠號以終端機輸出為準。頁面上方會先告訴你哪些金鑰尚未設定。

- **🔎 單次搜尋** — 單一回合。`reflexion.py` 的快答顯示在最上方，原始結果／整理後結果／反思分析折疊於下方。
- **🔄 迭代搜尋** — 選擇 1–5 輪，依序閱讀（`reflexion.py` 才有的）快答、各回合細節與綜合後的最終答案。`reflexion.py` 的「💾 Export Results」會寫出 `search_results_<時間戳>.json`。

> [!NOTE]
> `reflexion.py` 綁定於 `0.0.0.0`，同網段的其他機器可以連入。若只想在本機使用，請將 `server_name` 改為 `127.0.0.1`。

---

## 參數設定

可調參數位於各檔案開頭的 `SearchSystemConfig`——刻意寫死而非開放成命令列選項，以保持參考實作的可讀性。`reflexion_simple.py` 同樣定義了這個類別，但未使用其快取相關欄位。

| 設定 | 預設值 | 意義 |
| :--- | :--- | :--- |
| `SEARCH_PROCESSOR_MODEL` | `gpt-4.1` | 整理原始搜尋結果 |
| `REFLECTION_MODEL` | `gpt-4.1-mini` | 反思、查詢改寫、綜合、摘要 |
| `SEARCH_PROCESSOR_TEMP` | `0.3` | 偏低——整理必須忠於來源 |
| `REFLECTION_MODEL_TEMP` | `0.7` | 偏高——改寫需要變化性 |
| `MAX_SEARCH_RESULTS` | `10` | 每次 Google 查詢取回的結果數 |
| `MAX_ITERATIONS` / `DEFAULT_ITERATIONS` | `5` / `2` | 硬性上限與介面預設值 |
| `ENABLE_CACHE` / `CACHE_TTL`（僅 `reflexion.py`） | `True` / `3600` | 是否啟用快取，以及 TTL（秒） |

每多一輪迭代就多一次 Google 搜尋與數次 LLM 呼叫，因此 5 輪的成本約為單次搜尋的五倍。建議從 2 輪開始。

---

## 授權

本專案採用 [MIT License](LICENSE.md) 授權，詳見 `LICENSE.md`。
Copyright © 2026 rowing195.

<div align="right">

[![][back-to-top]](#top)

</div>


[back-to-top]: https://img.shields.io/badge/-BACK_TO_TOP-151515?style=flat-square

---
