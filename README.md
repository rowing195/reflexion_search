<div align="center">

<img src="https://raw.githubusercontent.com/eli64s/readme-ai/main/docs/docs/assets/svg/purple.svg" width="30%" style="position: relative; top: 0; right: 0;" alt="Project Logo"/>

# REFLEXION_SEARCH

<em>Search that doesn't stop at the first answer — it reflects, rewrites, and searches again.</em>

<img src="https://img.shields.io/github/license/rowing195/reflexion_search?style=flat&logo=opensourceinitiative&logoColor=white&color=0080ff" alt="license">
<img src="https://img.shields.io/github/last-commit/rowing195/reflexion_search?style=flat&logo=git&logoColor=white&color=0080ff" alt="last-commit">
<img src="https://img.shields.io/github/languages/top/rowing195/reflexion_search?style=flat&color=0080ff" alt="repo-top-language">
<img src="https://img.shields.io/github/languages/count/rowing195/reflexion_search?style=flat&color=0080ff" alt="repo-language-count">

<em>Built with:</em>

<img src="https://img.shields.io/badge/Python-3776AB.svg?style=flat&logo=Python&logoColor=white" alt="Python">
<img src="https://img.shields.io/badge/LangChain-1C3C3C.svg?style=flat&logo=LangChain&logoColor=white" alt="LangChain">
<img src="https://img.shields.io/badge/OpenAI-412991.svg?style=flat&logo=OpenAI&logoColor=white" alt="OpenAI">
<img src="https://img.shields.io/badge/Google-4285F4.svg?style=flat&logo=Google&logoColor=white" alt="Google">
<img src="https://img.shields.io/badge/Gradio-FF7C00.svg?style=flat&logo=Gradio&logoColor=white" alt="Gradio">

<br><br>

**[English](#-overview) · [繁體中文](#-總覽)**

</div>
<br>

## 🔗 Table of Contents

**English**

- [📍 Overview](#-overview)
- [🧠 How It Works](#-how-it-works)
- [👾 Features](#-features)
- [🛠 Tech Stack](#-tech-stack)
- [📁 Project Structure](#-project-structure)
  - [📑 Project Index](#-project-index)
- [🚀 Getting Started](#-getting-started)
  - [☑️ Prerequisites](#️-prerequisites)
  - [⚙️ Installation](#️-installation)
  - [💻 Usage](#-usage)
- [🎛 Configuration](#-configuration)
- [🎗 License](#-license)

**繁體中文**

- [📍 總覽](#-總覽)
- [🧠 運作流程](#-運作流程)
- [👾 功能特色](#-功能特色)
- [🛠 技術棧](#-技術棧)
- [📁 專案結構](#-專案結構)
- [🚀 快速開始](#-快速開始)
- [🎛 參數設定](#-參數設定)
- [🎗 授權](#-授權)

---

## 📍 Overview

**reflexion_search** wraps the Google Custom Search API in a self-critiquing LLM loop. A raw
search is never returned as-is: one model **organizes** the results (dedupe, categorize, rank,
rate source credibility), a second model **reflects** on them (Is this sufficient? Do sources
contradict? What's missing?), and that reflection is used to **rewrite the query** for the next
round. After the final round every round is synthesized into one comprehensive answer plus a
short quick-answer summary.

The design follows the **Reflexion** agent pattern — verbal self-feedback as the improvement
signal between attempts, instead of weight updates.

---

## 🧠 How It Works

```
User query
    │
    ▼
Google Custom Search API  (k = 10 results)
    │
    ▼
Search processor  ── gpt-4.1, temp 0.3
    │   dedupe · categorize · rank · attach source URLs · rate reliability (High/Medium/Low)
    ▼
Reflection model  ── gpt-4.1-mini, temp 0.7
    │   sufficiency · contradictions · source quality · gaps · confidence level
    ▼
 ┌─ iterations remaining? ─────────────────┐
 │ yes                                  no │
 ▼                                         ▼
Rewrite query from the reflection      Synthesize all rounds
(stop early if the rewrite             → final answer
 repeats an earlier query)             → condensed quick answer
 │                                         │
 └────────► back to search                 ▼
                                        Display / export
```

---

## 👾 Features

|     | Component        | Details |
| :-- | :--------------- | :------ |
| 🔍  | **Result organization** | Raw Google results are rewritten into structured Markdown — deduplicated, grouped by topic, ordered by importance, each item carrying its source URL and a High/Medium/Low reliability rating. |
| 🤔  | **Reflexion pass** | A separate model audits the organized results for sufficiency, internal contradictions, source quality, and missing angles, then states a confidence level and suggests follow-up directions. |
| 🔄  | **Iterative refinement** | 1–5 rounds (default 2). Each round's query is generated from the previous reflection. Iteration halts early if a rewritten query duplicates one already seen. |
| 🎯  | **Quick answer** | Every search also emits a condensed summary (target ~100 words, capped at 200) surfaced above the detailed output. |
| 🌏  | **Language matching** | `reflexion.py` instructs every prompt to answer in the query's own language. `reflexion_simple.py` deliberately forces English-only output. |
| ⚡  | **In-memory cache** | `SearchCache` keyed on the query, 1-hour TTL — repeat queries skip both the search API and the LLM calls. Process-local; cleared on restart. |
| 🛡  | **Robustness** | Query validation (non-empty, ≤ 500 chars), 60 s request timeout, 3 automatic retries, and structured logging to `search_system.log`. |
| 🖥  | **Gradio UI** | Two tabs (single / iterative), live API-key status check, collapsible detail panes, worked examples, and JSON export of results. |

---

## 🛠 Tech Stack

| Layer | Choice | Role in this system |
| :--- | :--- | :--- |
| Orchestration | **LangChain** | Prompt templates and model invocation, composed with the pipe syntax — `self.search_processing_prompt \| self.search_processor`. Every stage of the loop is one such chain. |
| Reasoning | **OpenAI `gpt-4.1`** | The search processor. Low temperature (0.3), because organizing retrieved facts should stay faithful to the source. |
| Reflection | **OpenAI `gpt-4.1-mini`** | Reflection, query rewriting, final synthesis, and the condensed summary. Higher temperature (0.7) — rewriting benefits from variation, and the cheaper model carries the majority of the calls. |
| Retrieval | **Google Custom Search API** | Live web search via `langchain-google-community`'s `GoogleSearchAPIWrapper`. |
| Interface | **Gradio** | `gr.Blocks` UI with tabs, accordions, sliders, and examples — no frontend build step. |
| Config | **python-dotenv** | `load_dotenv()` reads `.env` into the environment at import time; the LangChain and Google clients pick the keys up from there automatically. |

---

## 📁 Project Structure

```sh
reflexion_search/
├── .env.example          # API key template — copy to .env
├── .gitignore
├── LICENSE.md
├── README.md
├── reflexion.py          # full application
├── reflexion_simple.py   # minimal reference implementation
└── requirements.txt
```

### 📑 Project Index

<details open>
<summary><b>reflexion_search/</b></summary>

| File | Summary |
| :--- | :--- |
| [reflexion.py](reflexion.py) | Production version. `SearchSystemConfig` (models, temperatures, limits, cache TTL), `SearchCache`, and `EnhancedGoogleSearchSystem` with five prompt templates — processing, reflection, query improvement, final synthesis, condensed summary. Adds validation, retries, logging, duplicate-query detection, JSON export, and the full Gradio UI. Serves on `0.0.0.0:7860`. |
| [reflexion_simple.py](reflexion_simple.py) | Stripped-down version of the same loop with two prompts and no cache, validation, or export. The clearest way to read the search → organize → reflect → iterate architecture. English-only output. |
| [requirements.txt](requirements.txt) | `python-dotenv`, `langchain-openai`, `langchain-google-community`, `langchain-core`, `gradio` — unpinned. |
| [.env.example](.env.example) | Template for the three required credentials. |

</details>

---

## 🚀 Getting Started

### ☑️ Prerequisites

- **Python 3.10+** (current `gradio` and `langchain` releases require it)
- **pip**
- Credentials for:
  - an **OpenAI** account with access to `gpt-4.1` and `gpt-4.1-mini`
  - a **Google Programmable Search Engine** — get the CSE ID at [programmablesearchengine.google.com](https://programmablesearchengine.google.com)
  - a **Google Cloud API key** with the **Custom Search API** enabled

### ⚙️ Installation

```sh
git clone https://github.com/rowing195/reflexion_search
cd reflexion_search
pip install -r requirements.txt
```

Then create your `.env` from the template:

```sh
cp .env.example .env      # Windows: copy .env.example .env
```

```ini
OPENAI_API_KEY=sk-...          # OpenAI API key
GOOGLE_CSE_ID=...              # Programmable Search Engine ID
GOOGLE_API_KEY=...             # Google Cloud key with Custom Search API enabled
```

`.env` is already listed in `.gitignore` — keep it that way.

### 💻 Usage

Full application:

```sh
python reflexion.py
```

Minimal version:

```sh
python reflexion_simple.py
```

Open **http://localhost:7860**. The banner reports which keys are missing before you search.

- **🔎 Single Search** — one round. Quick answer on top, raw results / organized results / reflection collapsed underneath.
- **🔄 Iterative Search** — pick 1–5 rounds, then read the quick answer, the per-round breakdown, and the synthesized final answer. **💾 Export Results** writes `search_results_<timestamp>.json`.

> [!NOTE]
> `reflexion.py` binds to `0.0.0.0`, so it is reachable from other machines on your network.
> Change `server_name` to `127.0.0.1` if you want it local-only.

---

## 🎛 Configuration

Tunables live in `SearchSystemConfig` at the top of each file — intentionally hard-coded rather
than exposed as flags, to keep the reference implementation readable.

| Setting | Default | Meaning |
| :--- | :--- | :--- |
| `SEARCH_PROCESSOR_MODEL` | `gpt-4.1` | Organizes raw search results |
| `REFLECTION_MODEL` | `gpt-4.1-mini` | Reflection, query rewriting, synthesis, summary |
| `SEARCH_PROCESSOR_TEMP` | `0.3` | Low — organization should be faithful |
| `REFLECTION_MODEL_TEMP` | `0.7` | Higher — rewriting benefits from variation |
| `MAX_SEARCH_RESULTS` | `10` | Results pulled per Google query |
| `MAX_ITERATIONS` / `DEFAULT_ITERATIONS` | `5` / `2` | Hard ceiling and UI default |
| `ENABLE_CACHE` / `CACHE_TTL` | `True` / `3600` | In-memory cache and its TTL in seconds |

Each iteration costs one Google search plus several LLM calls, so a 5-round search is roughly
five times the cost of a single search. Start at 2.

---

## 🎗 License

Released under the [MIT License](LICENSE.md). Copyright © 2026 rowing195.

<br>

---
---

<br>

## 📍 總覽

**reflexion_search** 將 Google 自訂搜尋 API 包進一個會自我批判的 LLM 迴圈。搜尋結果不會原封不動
回傳：一個模型負責**整理**（去重、分類、依重要性排序、標註來源可信度），第二個模型負責**反思**
（資訊是否充分？來源是否矛盾？漏了什麼？），再依據反思**改寫查詢**進入下一輪。最後綜合所有回合，
產出一份完整答案與一段濃縮快答。

設計沿用 **Reflexion** 代理模式——以語言化的自我回饋作為每次嘗試之間的改進訊號，而非更新權重。

---

## 🧠 運作流程

```
使用者查詢
    │
    ▼
Google 自訂搜尋 API（單輪 10 筆）
    │
    ▼
搜尋處理模型 ── gpt-4.1，temp 0.3
    │   去重 · 分類 · 排序 · 附上來源網址 · 標註可信度（High/Medium/Low）
    ▼
反思模型 ── gpt-4.1-mini，temp 0.7
    │   充分性 · 矛盾點 · 來源品質 · 缺口 · 信心水準
    ▼
 ┌─ 還有迭代次數？ ────────────────────────┐
 │ 有                                   沒有 │
 ▼                                         ▼
依反思改寫查詢                          綜合所有回合
（若改寫結果與先前重複                  → 最終答案
  則提前停止）                          → 濃縮快答
 │                                         │
 └────────► 回到搜尋步驟                    ▼
                                        顯示／匯出
```

---

## 👾 功能特色

|     | 組件 | 說明 |
| :-- | :--- | :--- |
| 🔍  | **搜尋結果整理** | 將原始 Google 結果改寫為結構化 Markdown——去重、依主題分組、依重要性排序，每筆附上來源網址與 High/Medium/Low 可信度評級。 |
| 🤔  | **反思分析** | 由另一個模型檢視整理後的結果：資訊是否充分、來源之間是否矛盾、來源品質如何、漏了哪些面向，並給出信心水準與後續研究方向。 |
| 🔄  | **迭代改進** | 1–5 輪（預設 2 輪）。每一輪的查詢由前一輪的反思生成；若改寫出的查詢與先前重複，會提前中止迭代。 |
| 🎯  | **濃縮快答** | 每次搜尋額外產出一段濃縮摘要（目標約 100 字，上限 200 字），顯示在詳細結果之上。 |
| 🌏  | **語言跟隨** | `reflexion.py` 的每個 prompt 都要求以查詢的語言回答；`reflexion_simple.py` 則刻意固定輸出英文。 |
| ⚡  | **記憶體緩存** | `SearchCache` 以查詢字串為 key，TTL 一小時——重複查詢可同時省下搜尋 API 與 LLM 呼叫。緩存僅存在於行程內，重啟即清空。 |
| 🛡  | **穩健性** | 查詢驗證（非空、≤ 500 字元）、60 秒請求逾時、自動重試 3 次，並將結構化日誌寫入 `search_system.log`。 |
| 🖥  | **Gradio 介面** | 雙分頁（單次／迭代）、即時 API 金鑰狀態檢查、可折疊的詳細面板、範例查詢，以及結果 JSON 匯出。 |

---

## 🛠 技術棧

| 層次 | 選用 | 在本系統中的角色 |
| :--- | :--- | :--- |
| 流程編排 | **LangChain** | 提供 prompt 模板與模型調用，以管線語法組合——`self.search_processing_prompt \| self.search_processor`。迴圈的每個階段都是這樣一條 chain。 |
| 主推理 | **OpenAI `gpt-4.1`** | 搜尋結果處理器。溫度壓低到 0.3，因為整理檢索到的事實必須忠於原始來源。 |
| 反思 | **OpenAI `gpt-4.1-mini`** | 負責反思、查詢改寫、最終綜合與濃縮摘要。溫度 0.7——改寫需要一些變化性；且多數呼叫由這個較便宜的模型承擔。 |
| 檢索 | **Google Custom Search API** | 透過 `langchain-google-community` 的 `GoogleSearchAPIWrapper` 進行即時網頁搜尋。 |
| 介面 | **Gradio** | 以 `gr.Blocks` 建構分頁、折疊區、滑桿與範例，無需前端建置流程。 |
| 設定 | **python-dotenv** | `load_dotenv()` 在載入時把 `.env` 讀進環境變數，LangChain 與 Google 用戶端會自動取用。 |

---

## 📁 專案結構

```sh
reflexion_search/
├── .env.example          # API 金鑰範本 — 複製為 .env
├── .gitignore
├── LICENSE.md
├── README.md
├── reflexion.py          # 完整應用
├── reflexion_simple.py   # 精簡參考實作
└── requirements.txt
```

| 檔案 | 說明 |
| :--- | :--- |
| `reflexion.py` | 完整版。含 `SearchSystemConfig`（模型、溫度、上限、緩存 TTL）、`SearchCache`，以及帶有五個 prompt 模板的 `EnhancedGoogleSearchSystem`——處理、反思、查詢改進、最終綜合、濃縮摘要。另有驗證、重試、日誌、重複查詢偵測、JSON 匯出與完整 Gradio UI。服務綁定於 `0.0.0.0:7860`。 |
| `reflexion_simple.py` | 同一套迴圈的精簡版，只有兩個 prompt，沒有緩存、驗證或匯出。是理解「搜尋 → 整理 → 反思 → 迭代」架構最清楚的入口。輸出固定為英文。 |
| `requirements.txt` | `python-dotenv`、`langchain-openai`、`langchain-google-community`、`langchain-core`、`gradio`——皆未鎖定版本。 |
| `.env.example` | 三組必要憑證的範本。 |

---

## 🚀 快速開始

### 前置需求

- **Python 3.10+**（現行 `gradio` 與 `langchain` 版本的要求）
- **pip**
- 三組憑證：
  - 可使用 `gpt-4.1` 與 `gpt-4.1-mini` 的 **OpenAI** 帳號
  - **Google 可程式化搜尋引擎**——至 [programmablesearchengine.google.com](https://programmablesearchengine.google.com) 取得 CSE ID
  - 已啟用 **Custom Search API** 的 **Google Cloud API 金鑰**

### 安裝

```sh
git clone https://github.com/rowing195/reflexion_search
cd reflexion_search
pip install -r requirements.txt
```

複製範本建立 `.env`：

```sh
copy .env.example .env    # macOS / Linux: cp .env.example .env
```

```ini
OPENAI_API_KEY=sk-...          # OpenAI API 金鑰
GOOGLE_CSE_ID=...              # 可程式化搜尋引擎 ID
GOOGLE_API_KEY=...             # 已啟用 Custom Search API 的 Google Cloud 金鑰
```

`.env` 已列在 `.gitignore` 中——請保持原樣。

### 啟動

完整版：

```sh
python reflexion.py
```

精簡版：

```sh
python reflexion_simple.py
```

開啟 **http://localhost:7860**。頁面上方會先告訴你哪些金鑰尚未設定。

- **🔎 單次搜尋** — 單一回合。快答顯示在最上方，原始結果／整理後結果／反思分析折疊於下方。
- **🔄 迭代搜尋** — 選擇 1–5 輪，依序閱讀快答、各回合細節與綜合後的最終答案。**💾 Export Results** 會寫出 `search_results_<時間戳>.json`。

> [!NOTE]
> `reflexion.py` 綁定於 `0.0.0.0`，同網段的其他機器可以連入。
> 若只想在本機使用，請將 `server_name` 改為 `127.0.0.1`。

---

## 🎛 參數設定

可調參數位於各檔案開頭的 `SearchSystemConfig`——刻意寫死而非開放成命令列選項，以保持參考實作的可讀性。

| 設定 | 預設值 | 意義 |
| :--- | :--- | :--- |
| `SEARCH_PROCESSOR_MODEL` | `gpt-4.1` | 整理原始搜尋結果 |
| `REFLECTION_MODEL` | `gpt-4.1-mini` | 反思、查詢改寫、綜合、摘要 |
| `SEARCH_PROCESSOR_TEMP` | `0.3` | 偏低——整理必須忠於來源 |
| `REFLECTION_MODEL_TEMP` | `0.7` | 偏高——改寫需要變化性 |
| `MAX_SEARCH_RESULTS` | `10` | 每次 Google 查詢取回的結果數 |
| `MAX_ITERATIONS` / `DEFAULT_ITERATIONS` | `5` / `2` | 硬性上限與介面預設值 |
| `ENABLE_CACHE` / `CACHE_TTL` | `True` / `3600` | 是否啟用緩存，以及 TTL（秒） |

每多一輪迭代就多一次 Google 搜尋與數次 LLM 呼叫，因此 5 輪的成本約為單次搜尋的五倍。建議從 2 輪開始。

---

## 🎗 授權

採用 [MIT 授權](LICENSE.md)。Copyright © 2026 rowing195。
