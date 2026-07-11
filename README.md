# Reflexion Search — 反思式智慧搜尋系統

[English](#english) | [繁體中文](#繁體中文)

---

## English

An intelligent search system combining Google Search with LLMs: it doesn't just return search results — it **organizes, analyzes, and reflects**, automatically rewriting queries across multiple iterations to converge on a more complete answer. Inspired by the Reflexion (self-reflection) agent design pattern.

### ✨ Features

- **Smart result organization** — Deduplicates, categorizes, and ranks raw Google search results by importance, outputting structured Markdown with source URLs and credibility ratings (High / Medium / Low)
- **Reflexion analysis** — A second model reviews the search results: Is the information sufficient? Do sources contradict each other? What's missing?
- **Iterative search** — Automatically generates refined queries based on the reflection, running multiple search rounds (configurable 1–5), then synthesizes all rounds into a complete final answer
- **Condensed summary** — Each search also produces a quick answer under 100 words, so you get the highlights before the details
- **Multilingual support** — Automatically answers in the language of the query (Chinese questions get Chinese answers)
- **Result caching** — Identical queries within one hour return cached results, saving API costs
- **Gradio web UI** — Ready-to-use interactive interface with API key status checks and result export

### 🧠 How It Works

```
User query
    │
    ▼
Google Search API ──► Search-processing model (GPT-4.1) organizes results
    │                        │
    │                        ▼
    │                 Reflection model (GPT-4.1-mini) analyzes quality & gaps
    │                        │
    │          ┌── Iterations remaining? ──┐
    │          ▼                           ▼
    │    Generate improved query,     Synthesize all rounds into
    │    return to search step        final answer + condensed summary
    └──────────┘
```

### 🚀 Quick Start

#### 1. Install dependencies

```bash
pip install -r requirements.txt
```

#### 2. Configure API keys

Copy `.env.example` to `.env` and fill in your own keys:

```
OPENAI_API_KEY=sk-...          # OpenAI API key
GOOGLE_CSE_ID=...              # Google Custom Search Engine ID (programmablesearchengine.google.com)
GOOGLE_API_KEY=...             # Google Cloud API key (Custom Search API must be enabled)
```

#### 3. Launch

```bash
python reflexion.py
```

Open your browser at `http://localhost:7860` to get started.

### 📁 Project Structure

| File | Description |
|------|-------------|
| `reflexion.py` | Full version: caching, error handling, logging, condensed summary, and advanced UI |
| `reflexion_simple.py` | Minimal version: the core "search → organize → reflect → iterate" loop, ideal for understanding the architecture |
| `.env.example` | API key configuration template |

### 🛠 Tech Stack

- **LangChain** — LLM invocation and prompt pipelines (`prompt | model` chains)
- **OpenAI GPT-4.1 / GPT-4.1-mini** — Result organization and reflection analysis, respectively
- **Google Custom Search API** — Real-time web search
- **Gradio** — Interactive web interface

### 📝 License

[MIT](LICENSE.md)

---

## 繁體中文

結合 Google 搜尋與 LLM 的智慧搜尋系統：不只回傳搜尋結果，還會**整理、分析、反思**，並透過多輪迭代自動改寫查詢，逐步逼近更完整的答案。靈感來自 Reflexion（自我反思）的代理設計模式。

### ✨ 功能特色

- **搜尋結果智慧整理** — 將原始 Google 搜尋結果去重、分類、依重要性排序，輸出結構化 Markdown，並附上來源網址與可信度評級（High / Medium / Low）
- **反思分析（Reflexion）** — 由第二個模型檢視搜尋結果：資訊是否充分？來源是否矛盾？漏掉了什麼？
- **迭代搜尋** — 根據反思結果自動生成更精準的查詢，進行多輪搜尋（可設定 1–5 輪），最後綜合所有回合產出完整答案
- **濃縮摘要** — 每次搜尋額外產出 100 字以內的快速答案，先看重點再看細節
- **多語言支援** — 自動以查詢的語言回答（中文問題得到中文答案）
- **結果緩存** — 相同查詢一小時內直接回傳緩存，節省 API 費用
- **Gradio 網頁介面** — 開箱即用的互動式 UI，含 API 金鑰狀態檢查與結果匯出

### 🧠 運作流程

```
使用者查詢
    │
    ▼
Google Search API ──► 搜尋處理模型（GPT-4.1）整理結果
    │                        │
    │                        ▼
    │                 反思模型（GPT-4.1-mini）分析品質與缺口
    │                        │
    │          ┌─── 還有迭代次數？───┐
    │          ▼                    ▼
    │    生成改進的查詢，          綜合所有回合，
    │    回到搜尋步驟              產出最終答案＋濃縮摘要
    └──────────┘
```

### 🚀 快速開始

#### 1. 安裝依賴

```bash
pip install -r requirements.txt
```

#### 2. 設定 API 金鑰

複製 `.env.example` 為 `.env`，填入你自己的金鑰：

```
OPENAI_API_KEY=sk-...          # OpenAI API 金鑰
GOOGLE_CSE_ID=...              # Google 自訂搜尋引擎 ID（programmablesearchengine.google.com）
GOOGLE_API_KEY=...             # Google Cloud API 金鑰（需啟用 Custom Search API）
```

#### 3. 啟動

```bash
python reflexion.py
```

開啟瀏覽器進入 `http://localhost:7860` 即可使用。

### 📁 專案結構

| 檔案 | 說明 |
|------|------|
| `reflexion.py` | 完整版：含緩存、錯誤處理、日誌、濃縮摘要與進階 UI |
| `reflexion_simple.py` | 精簡版：核心的「搜尋 → 整理 → 反思 → 迭代」流程，適合閱讀理解架構 |
| `.env.example` | API 金鑰設定範本 |

### 🛠 技術棧

- **LangChain** — LLM 調用與 prompt 管線（`prompt | model` chain）
- **OpenAI GPT-4.1 / GPT-4.1-mini** — 分別負責結果整理與反思分析
- **Google Custom Search API** — 即時網頁搜尋
- **Gradio** — 網頁互動介面

### 📝 License

[MIT](LICENSE.md)
