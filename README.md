<div id="top">

<!-- HEADER STYLE: CLASSIC -->
<div align="center">

<img src="https://raw.githubusercontent.com/eli64s/readme-ai/main/docs/docs/assets/svg/purple.svg" width="30%" style="position: relative; top: 0; right: 0;" alt="Project Logo"/>

# <code>❯ Reflexion Search</code>

<em>以 LangGraph 狀態機驅動的搜尋、反思、修正迴圈</em>

<!-- BADGES -->
<img src="https://img.shields.io/github/license/rowing195/reflexion_search?style=flat&logo=opensourceinitiative&logoColor=white&color=0080ff" alt="license">
<img src="https://img.shields.io/github/last-commit/rowing195/reflexion_search?style=flat&logo=git&logoColor=white&color=0080ff" alt="last-commit">
<img src="https://img.shields.io/github/languages/top/rowing195/reflexion_search?style=flat&color=0080ff" alt="repo-top-language">
<img src="https://img.shields.io/github/languages/count/rowing195/reflexion_search?style=flat&color=0080ff" alt="repo-language-count">

<em>採用的工具與技術：</em>

<img src="https://img.shields.io/badge/Python-3776AB.svg?style=flat&logo=Python&logoColor=white" alt="Python">
<img src="https://img.shields.io/badge/LangChain-1C3C3C.svg?style=flat&logo=LangChain&logoColor=white" alt="LangChain">
<img src="https://img.shields.io/badge/Gradio-FF7C00.svg?style=flat&logo=Gradio&logoColor=white" alt="Gradio">

</div>
<br>

> [!NOTE]
> 這是本專案**目前預設**的版本，以 LangGraph 重寫。若要找舊版（Google Custom Search + OpenAI）的說明，請見 [README_old.md](README_old.md)。

---

## 目錄

- [目錄](#目錄)
- [總覽](#總覽)
- [運作流程](#運作流程)
- [功能特色](#功能特色)
- [專案結構](#專案結構)
    - [專案索引](#專案索引)
- [快速開始](#快速開始)
    - [前置需求](#前置需求)
    - [安裝](#安裝)
    - [使用方式](#使用方式)
    - [測試](#測試)
- [授權](#授權)
- [致謝](#致謝)

---

## 總覽

**Reflexion Search** 是一個以 [LangGraph](https://github.com/langchain-ai/langgraph) `StateGraph` 建構的迭代式搜尋代理。它把單次網頁搜尋包進一個會自我批判的迴圈：先用 Brave Search 取得資料，再由 LLM 反思「資料是否足夠回答原始問題」，不足就自動改寫查詢、重新搜尋，直到資料充分或達到輪數上限，才彙整所有回合產出最終答案。

**為什麼選擇 Reflexion Search？**

- 🕸️ **明確的狀態機**：`search → reflect → (refine → search ｜ summarize)` 四個節點與一個條件邊，流程一目了然，易於增減節點。
- 🌐 **即時網頁檢索**：透過 Brave Search API 取得最新的網頁搜尋結果。
- 🧠 **自我反思迴圈**：獨立的反思節點會評估缺漏細節、判斷是否已「資料已充分」，作為是否繼續迭代的依據。
- 🔀 **可替換的模型後端**：LLM 呼叫走 OpenRouter（`ChatOpenAI` 相容介面），預設指向免費模型，方便替換成其他 OpenRouter 支援的模型。
- 🖥️ **Gradio 互動介面**：即時輸入查詢、調整最大反思輪數、展開詳細執行歷程，並將結果匯出成 JSON。

---

## 運作流程

```
使用者查詢
    │
    ▼
search（搜尋節點）── Brave Search API
    │
    ▼
reflect（反思節點）── LLM（OpenRouter）
    │   判斷資料是否已充分回答原始問題
    ▼
should_continue（條件邊）
 │ 資料已充分 或 達到最大輪數        資料仍不足
 ▼                                  ▼
summarize（總結節點）          refine（關鍵字優化節點）── LLM 生成新查詢
    │                                  │
    ▼                                  └────────► 回到 search
輸出最終答案 / 詳細歷程 / JSON 匯出
```

---

## 功能特色

|     | 元件 | 說明 |
| :-- | :--- | :--- |
| ⚙️  | **LangGraph 狀態機** | `StateGraph` 定義 `SearchState`（原始查詢、目前查詢、搜尋歷史、反思內容、最終答案、輪數）並串接四個節點，由 `should_continue` 條件邊決定進入 `summarize` 或 `refine`。 |
| 🌐  | **Brave Search 整合** | `BraveSearchAPIWrapper` 呼叫 Brave Search API，將每筆結果整理為「標題／摘要／連結」格式後回傳。 |
| 🤔  | **反思與自動改寫查詢** | `reflect_node` 讓 LLM 評估目前資料是否足夠，並在回覆中包含「資料已充分」五個字作為停止訊號；`refine_node` 依反思內容生成新的搜尋關鍵字。 |
| 🔁  | **輪數上限與提前停止** | 使用者可透過滑桿設定最大反思輪數（1–5，預設 3），一旦資料充分或達上限即自動結束迴圈。 |
| 🖥️  | **Gradio 介面** | API 金鑰狀態檢查與重新整理按鈕、查詢輸入框、輪數滑桿、最終答案區塊、可折疊的詳細執行歷程、範例查詢，以及「導出搜尋紀錄 (JSON)」按鈕。 |
| 📝  | **結構化日誌** | 以 `logging` 模組輸出每輪搜尋、反思結論與新查詢的執行紀錄。 |
| 🛡️  | **安全性** | `.env` 已列入 `.gitignore`；`OPENROUTER_API_KEY`、`BRAVE_API_KEY` 透過 `python-dotenv` 於執行期讀入，不寫死於程式碼中。 |
| 🧪  | **測試** | 目前專案未包含任何測試套件或測試腳本。 |

---

## 專案結構

```sh
└── reflexion_search/
    ├── .env.example
    ├── .gitignore
    ├── LICENSE.md
    ├── README.md
    ├── README_old.md
    ├── reflexion.py
    ├── reflexion_LangGragh.py
    ├── reflexion_simple.py
    └── requirements.txt
```

### 專案索引

<details open>
	<summary><b><code>REFLEXION_SEARCH/</code></b></summary>
	<!-- __root__ Submodule -->
	<details>
		<summary><b>__root__</b></summary>
		<blockquote>
			<div class='directory-path' style='padding: 8px 0; color: #666;'>
				<code><b>⦿ __root__</b></code>
			<table style='width: 100%; border-collapse: collapse;'>
			<thead>
				<tr style='background-color: #f8f9fa;'>
					<th style='width: 30%; text-align: left; padding: 8px;'>檔案名稱</th>
					<th style='text-align: left; padding: 8px;'>說明</th>
				</tr>
			</thead>
				<tr style='border-bottom: 1px solid #eee;'>
					<td style='padding: 8px;'><b><a href='./reflexion_LangGragh.py'>reflexion_LangGragh.py</a></b></td>
					<td style='padding: 8px;'>本專案目前預設的入口。以 LangGraph <code>StateGraph</code> 建立搜尋／反思／改寫／總結四節點迴圈，透過 Brave Search API 取得資料，並以 OpenRouter 呼叫模型進行反思與總結。<br>- 內建 Gradio UI：API 金鑰狀態檢查、輪數滑桿、詳細執行歷程與 JSON 匯出。服務綁定於 <code>0.0.0.0:7861</code>。</td>
				</tr>
				<tr style='border-bottom: 1px solid #eee;'>
					<td style='padding: 8px;'><b><a href='./requirements.txt'>requirements.txt</a></b></td>
					<td style='padding: 8px;'>Python 依賴清單：<code>python-dotenv</code>、<code>langchain-openai</code>、<code>langchain-google-community</code>、<code>langchain-core</code>、<code>langgraph</code>、<code>gradio</code>，皆未鎖定版本。</td>
				</tr>
				<tr style='border-bottom: 1px solid #eee;'>
					<td style='padding: 8px;'><b><a href='./.env.example'>.env.example</a></b></td>
					<td style='padding: 8px;'>環境變數範本，涵蓋本版本所需的 <code>OPENROUTER_API_KEY</code> 與 <code>BRAVE_API_KEY</code>。</td>
				</tr>
				<tr style='border-bottom: 1px solid #eee;'>
					<td style='padding: 8px;'><b><a href='./reflexion.py'>reflexion.py</a></b></td>
					<td style='padding: 8px;'>舊版實作（Google Custom Search API + OpenAI），已由本版本取代。說明請見 <a href='./README_old.md'>README_old.md</a>。</td>
				</tr>
				<tr style='border-bottom: 1px solid #eee;'>
					<td style='padding: 8px;'><b><a href='./reflexion_simple.py'>reflexion_simple.py</a></b></td>
					<td style='padding: 8px;'>舊版精簡實作（Google Custom Search API + OpenAI），已由本版本取代。說明請見 <a href='./README_old.md'>README_old.md</a>。</td>
				</tr>
			</table>
		</blockquote>
	</details>
</details>

---

## 快速開始

### 前置需求

本專案需要以下環境與憑證：

- **程式語言：** Python 3.10+
- **套件管理器：** pip
- **API 金鑰：** OpenRouter API Key、Brave Search API Key

### 安裝

1. **複製專案：**

    ```sh
    ❯ git clone https://github.com/rowing195/reflexion_search.git
    ```

2. **進入專案目錄：**

    ```sh
    ❯ cd reflexion_search
    ```

3. **安裝依賴：**

    ```sh
    ❯ pip install -r requirements.txt
    ```

4. **設定環境變數：**

    複製 `.env.example` 為 `.env`（Windows 用 `copy`，macOS / Linux 用 `cp`），並填入金鑰：

    ```sh
    ❯ copy .env.example .env
    ```

    ```env
    OPENROUTER_API_KEY=sk-or-v1-your-openrouter-key
    BRAVE_API_KEY=your-brave-api-key
    ```

### 使用方式

```sh
❯ python reflexion_LangGragh.py
```

啟動後於瀏覽器開啟 **http://localhost:7861**。頁面上方會先顯示目前缺少哪些 API 金鑰；輸入查詢、調整「最大反思搜尋輪數」後按下「開始搜尋」即可，可展開「LangGraph 詳細執行歷程與反思記錄」查看每一輪的搜尋與反思內容，並用「導出搜尋紀錄 (JSON)」保存結果。

> [!NOTE]
> `reflexion_LangGragh.py` 綁定於 `0.0.0.0`，同網段的其他機器可以連入。若只想在本機使用，請將程式內的 `server_name` 改為 `127.0.0.1`。

### 測試

目前專案未包含任何測試套件（無 `tests/` 目錄，`requirements.txt` 亦未列出測試框架）。

---

## 授權

本專案採用 [MIT License](LICENSE.md) 授權，詳見 `LICENSE.md`。
Copyright © 2026 rowing195.

---

## 致謝

- [LangGraph](https://github.com/langchain-ai/langgraph) 與 [LangChain](https://github.com/langchain-ai/langchain) —— 狀態機編排與模型呼叫框架。
- [Gradio](https://github.com/gradio-app/gradio) —— 互動式網頁 UI。
- [Brave Search API](https://brave.com/search/api/) —— 即時網頁檢索。
- [OpenRouter](https://openrouter.ai/) —— LLM 呼叫路由。

<div align="right">

[![][back-to-top]](#top)

</div>


[back-to-top]: https://img.shields.io/badge/-BACK_TO_TOP-151515?style=flat-square

---
