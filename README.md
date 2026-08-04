<div id="top">

<!-- HEADER STYLE: CLASSIC -->
<div align="center">

<img src="readmeai/assets/logos/purple.svg" width="30%" style="position: relative; top: 0; right: 0;" alt="Project Logo"/>

# <code>❯ Reflexion Search (LangGraph)</code>

<em>An iterative AI search & self-reflection agent built with LangGraph, Brave Search, and Gradio UI.</em>

<!-- BADGES -->
<!-- local repository, no metadata badges. -->

<em>Built with the tools and technologies:</em>

<img src="https://img.shields.io/badge/Python-3776AB.svg?style=default&logo=Python&logoColor=white" alt="Python">

</div>
<br>

---

## Table of Contents

- [Table of Contents](#table-of-contents)
- [Overview](#overview)
- [Features](#features)
- [Project Structure](#project-structure)
    - [Project Index](#project-index)
- [Getting Started](#getting-started)
    - [Prerequisites](#prerequisites)
    - [Installation](#installation)
    - [Usage](#usage)
    - [Testing](#testing)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Acknowledgments](#acknowledgments)

---

## Overview

**Reflexion Search** is an advanced search and self-reflection AI agent architecture built using **LangGraph** and **LangChain**. It implements the Reflexion pattern where the agent generates initial drafts, evaluates its own responses against search results, generates targeted follow-up queries, and iteratively refines the final answer until high confidence and completeness are achieved.

---

## Features

- **LangGraph State Workflows**: Structured graph workflow (`Draft` -> `Reflect & Search` -> `Revise` -> `Evaluate / Loop`) powered by `StateGraph`.
- **Live Web Search Integration**: Real-time web retrieval powered by Brave Search API.
- **Self-Reflection & Critique Loop**: Automated self-critique mechanism evaluating missing details, gaps, and hallucination risks.
- **Gradio Interactive UI**: Clean, web-based graphical interface for real-time query submission, state tracking, and output visualization.

---

## Project Structure

```sh
└── reflexion_search/
    ├── LICENSE.md
    ├── README.md
    ├── README_old.md
    ├── reflexion.py
    ├── reflexion_LangGragh.py
    ├── reflexion_simple.py
    └── requirements.txt
```

### Project Index

<details open>
	<summary><b><code>/</code></b></summary>
	<!-- __root__ Submodule -->
	<details>
		<summary><b>__root__</b></summary>
		<blockquote>
			<div class='directory-path' style='padding: 8px 0; color: #666;'>
				<code><b>⦿ __root__</b></code>
			<table style='width: 100%; border-collapse: collapse;'>
			<thead>
				<tr style='background-color: #f8f9fa;'>
					<th style='width: 30%; text-align: left; padding: 8px;'>File Name</th>
					<th style='text-align: left; padding: 8px;'>Summary</th>
				</tr>
			</thead>
				<tr style='border-bottom: 1px solid #eee;'>
					<td style='padding: 8px;'><b><a href='./reflexion_LangGragh.py'>reflexion_LangGragh.py</a></b></td>
					<td style='padding: 8px;'>Main entry point featuring LangGraph workflow orchestration, Brave Search integration, self-reflection loop, and Gradio web interface.</td>
				</tr>
				<tr style='border-bottom: 1px solid #eee;'>
					<td style='padding: 8px;'><b><a href='./reflexion.py'>reflexion.py</a></b></td>
					<td style='padding: 8px;'>Standard Reflexion agent implementation with Gradio UI interface.</td>
				</tr>
				<tr style='border-bottom: 1px solid #eee;'>
					<td style='padding: 8px;'><b><a href='./reflexion_simple.py'>reflexion_simple.py</a></b></td>
					<td style='padding: 8px;'>Minimalist command-line version of the Reflexion search agent.</td>
				</tr>
				<tr style='border-bottom: 1px solid #eee;'>
					<td style='padding: 8px;'><b><a href='./requirements.txt'>requirements.txt</a></b></td>
					<td style='padding: 8px;'>Python dependencies file including LangGraph, LangChain, Gradio, and python-dotenv.</td>
				</tr>
			</table>
		</blockquote>
	</details>
</details>

---

## Getting Started

### Prerequisites

This project requires the following dependencies:

- **Programming Language:** Python 3.10+
- **Package Manager:** Pip
- **API Keys**: OpenAI API Key / Gemini API Key, Brave Search API Key

### Installation

1. **Clone the repository:**

    ```sh
    ❯ git clone https://github.com/rowing195/reflexion_search.git
    ```

2. **Navigate to the project directory:**

    ```sh
    ❯ cd reflexion_search
    ```

3. **Install dependencies:**

    ```sh
    ❯ pip install -r requirements.txt
    ```

4. **Set up Environment Variables:**

    Copy `.env.example` to `.env` and fill in your API keys:

    ```env
    OPENAI_API_KEY=your_openai_api_key
    BRAVE_API_KEY=your_brave_api_key
    ```

### Usage

Launch the interactive Gradio web application with LangGraph orchestration:

```sh
python reflexion_LangGragh.py
```

Alternatively, run the standard Gradio app or CLI version:

```sh
# Standard Gradio app
python reflexion.py

# Minimal CLI version
python reflexion_simple.py
```

---

## Roadmap

- [X] **`Task 1`**: <strike>Implement feature one.</strike>
- [ ] **`Task 2`**: Implement feature two.
- [ ] **`Task 3`**: Implement feature three.

---

## Contributing

- **💬 [Join the Discussions](https://LOCAL///discussions)**: Share your insights, provide feedback, or ask questions.
- **🐛 [Report Issues](https://LOCAL///issues)**: Submit bugs found or log feature requests for the `` project.
- **💡 [Submit Pull Requests](https://LOCAL///blob/main/CONTRIBUTING.md)**: Review open PRs, and submit your own PRs.

<details closed>
<summary>Contributing Guidelines</summary>

1. **Fork the Repository**: Start by forking the project repository to your LOCAL account.
2. **Clone Locally**: Clone the forked repository to your local machine using a git client.
   ```sh
   git clone .
   ```
3. **Create a New Branch**: Always work on a new branch, giving it a descriptive name.
   ```sh
   git checkout -b new-feature-x
   ```
4. **Make Your Changes**: Develop and test your changes locally.
5. **Commit Your Changes**: Commit with a clear message describing your updates.
   ```sh
   git commit -m 'Implemented new feature x.'
   ```
6. **Push to LOCAL**: Push the changes to your forked repository.
   ```sh
   git push origin new-feature-x
   ```
7. **Submit a Pull Request**: Create a PR against the original project repository. Clearly describe the changes and their motivations.
8. **Review**: Once your PR is reviewed and approved, it will be merged into the main branch. Congratulations on your contribution!
</details>

<details closed>
<summary>Contributor Graph</summary>
<br>
<p align="left">
   <a href="https://LOCAL{///}graphs/contributors">
      <img src="https://contrib.rocks/image?repo=/">
   </a>
</p>
</details>

---

## License

 is protected under the [LICENSE](https://choosealicense.com/licenses) License. For more details, refer to the [LICENSE](https://choosealicense.com/licenses/) file.

---

## Acknowledgments

- Credit `contributors`, `inspiration`, `references`, etc.

<div align="right">

[![][back-to-top]](#top)

</div>


[back-to-top]: https://img.shields.io/badge/-BACK_TO_TOP-151515?style=flat-square


---
