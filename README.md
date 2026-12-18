

# 🛍️ SmartShop-AI (Agentic RAG E-commerce Backend)

**开箱即用的 AI 驱动电商业务中台。传统 CRUD 底座 + Agentic RAG 智能导购大脑。**

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-1.x-orange.svg)](https://python.langchain.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

**English | 简体中文**

This is an AI-powered e-commerce backend. It provides a RESTful API for traditional CRUD operations (Products & Reviews) and integrates a LangChain Agent with a Chroma vector store to deliver a smart shopping assistant with Tool Calling and RAG. Business-rule answers are constrained to retrieved policy documents to **reduce** hallucination; when retrieval returns nothing, the assistant declines instead of guessing.

---

## 📖 项目简介

`SmartShop-AI` 是一个全栈的、面向 AI 应用开发的电商后端模板。它解决了传统电商后台与大模型能力割裂的问题，通过 **Agentic RAG（智能体检索增强）** 架构，让大模型真正“长出了手”。

* 面对**业务数据**（查库存、看评价），Agent 会自主调用底层工具查询 SQLite 数据库。
* 面对**规则数据**（退换货政策），Agent 会强制检索 Chroma 向量库，只依据检索内容回答；检索不到就明确说明查不到，不编造规则。

## ✨ 核心特性

### 1. 坚实的后端底座 (Traditional Backend)

* **FastAPI + SQLModel**：完整实现商品 (Product) 与评价 (Review) 模块的 CRUD 增删改查。
* **RESTful 规范**：标准的状态码 (400/404)、依赖注入 (`Depends`) 管理数据库 Session，保障连接池安全。
* **自动化文档**：内置 Swagger UI (`/docs`)，前后端联调极速体验。

### 2. 智能导购 Agent (Agentic AI)

* **Multi-Tool Calling**：大模型自主识别用户意图，智能调用“搜索商品”、“查询库存”、“获取口碑”三个核心工具。
* **多步推理**：能够结合用户预算，查库后综合口碑，给出极具人情味的导购建议。
* **多轮对话**：接口接收 `history` 历史消息，支持“它多少钱”这类指代。
* **工程护栏**：`recursion_limit` 限制最大步数防死循环；LLM 调用带 `timeout` 和 `max_retries`；任何异常返回降级话术而不是 500。

### 3. 受检索约束的政策问答 (RAG)

* **向量检索**：将电商退换货政策、法律条款抓取并切分存入 `Chroma`。
* **边界控制**：Prompt 要求只依据检索内容作答，资料不足时拒答。这是一个"降低幻觉"的工程手段，不是绝对保证。
* **工具级降级**：向量库或数据库不可用时，工具把错误回传给模型，由模型如实告知用户，而不是让整轮对话崩掉。

### 4. 可量化的评测 (Evaluation)

* **30 条评测集** (`eval/cases.json`)：政策问答 12、商品工具 10、应拒答 6、多轮指代 2。
* **一键运行** (`python scripts/run_eval.py`)：真实调用 Agent，记录回答/工具/耗时，规则打分并生成报告。
* **当前基线**：**29/30 通过**（政策 11/12、商品 10/10、拒答 6/6、多轮 2/2），工具调用正确率 24/24，平均 2117 ms，P95 3491 ms。
* 明细与打分口径见 [docs/eval-report.md](docs/eval-report.md)。

### 5. 可视化全栈闭环 (Frontend)

* 内置基于 **Streamlit** 的极简聊天界面，一键启动，直连 FastAPI 接口，演示效果拉满。

---

## 📸 项目演示 (Demo)

*(注：请确保项目根目录下有 `screenshots` 文件夹，并放入对应的截图)*

### 1. 智能业务导购 (查库 + 查评价)

根据用户 8000 元预算，调用工具查询数据库，并综合真实用户口碑给出推荐。
![智能业务导购](screenshots/demo1.png)

### 2. 精准 RAG 规则解读

针对“手机拆封能否退货”的刁钻问题，RAG 准确检索政策条款，区分“拆封”与“激活”的边界。
![RAG规则解读](screenshots/demo2.png)

### 3. 拒答测试 (资料不足时不编造)

面对知识库中根本不存在的“比特币支付”问题，模型依据系统提示如实说明查不到，而不是凭空给出一条支付规则。
![拒答测试](screenshots/demo3.png)

---

## 🏗️ 系统架构 (Architecture)

```text
[用户] 💬 
  │
  ▼
[Streamlit UI] (前端)
  │  HTTP POST
  ▼
[FastAPI Router] (后端)
  │
  ├───> 传统 CRUD 接口 ──────> [SQLite Database] (商品/评价)
  │
  └───> Agent 接口 
          │
          ▼
     [LangChain Agent] (DeepSeek 大模型)
          │
          ├── Tool: search_products() ──> [SQLite Database]
          ├── Tool: check_stock() ──────> [SQLite Database]
          └── Tool: search_policy() ────> [Chroma Vector DB] (退换货规则)
```

---

## 🚀 快速开始 (Quick Start)

### 1. 克隆项目并安装依赖

```bash
git clone https://github.com/zyf-backend/SmartShop-AI.git
cd SmartShop-AI
python -m venv .venv
# Windows 使用 .venv\Scripts\activate
source .venv/bin/activate  
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`，填入你的 API Keys：

```bash
cp .env.example .env
```

### 3. 初始化数据

一键插入 20 条精美的商品模拟数据：

```bash
python seed_data.py
```

*(首次启动时会自动抓取网页并构建 Chroma 向量知识库)*

### 4. 启动服务

**启动后端 API (FastAPI)**:

```bash
uvicorn main:app --reload
```

👉 访问 Swagger 接口文档: `http://127.0.0.1:8000/docs`

**启动前端 UI (Streamlit)**:

```bash
streamlit run demo/app.py
```

👉 访问智能导购对话界面: `http://localhost:8501`

### 5. 测试与评测

```bash
# 离线单元测试（不调模型、不联网，10 个用例，秒级）
python -m pytest -q tests/

# Agent 评测（真实调用模型，30 条用例，2–4 分钟，生成 docs/eval-report.md）
python scripts/run_eval.py
```

---

## 📄 核心接口 (API Endpoints)

| 方法     | 路径             | 描述                          |
|:-------- |:---------------- |:----------------------------- |
| `POST`   | `/chat`          | AI 智能导购对话接口（支持多轮 `history`） |
| `GET`    | `/products`      | 获取商品列表 (支持分类过滤和 limit) |
| `POST`   | `/products`      | 创建新商品                    |
| `GET`    | `/products/{product_id}` | 获取单个商品详情     |
| `DELETE` | `/products/{product_id}` | 删除商品             |
| `POST`   | `/reviews`       | 为商品添加评价                |
| `GET`    | `/reviews/{product_id}` | 获取某商品的全部评价   |
| `DELETE` | `/reviews/{review_id}` | 删除评价                 |

`/chat` 请求示例（`history` 传当前问题之前的多轮对话）：

```json
{
  "question": "它多少钱？",
  "history": [
    {"role": "user", "content": "帮我推荐一个能打游戏的笔记本"},
    {"role": "assistant", "content": "推荐联想拯救者 Y9000P……"}
  ]
}
```

---

## ⚠️ 已知局限 (Known Limitations)

坦白列出，避免被过度追问时答不上：

- **评测是规则打分**：30 条用例、关键词命中口径，不是 LLM-as-judge 或人工标注；同义改写会漏判。
  **已知失败**：policy-05「运费谁承担」检索没召回第十八条，模型如实拒答了（算召回问题，不是幻觉）。
  同一问题多次运行结果可能有差异（非确定性）。
- **没有流式输出**：`/chat` 一次性返回完整答案，长回答等待感明显。
- **没有 Trace 日志**：只有评测时的工具列表与耗时，线上请求没有持久化的结构化 trace。
- **RAG 是基础版**：单路向量检索 `k=3`，没有 hybrid 检索、rerank、引用溯源。上面的 policy-05 失败就是召回不足的实例。
- **工具是平铺的**：4 个 tool 直接交给 Agent，没有 Skill 层的业务封装与独立评测。
- **无鉴权/限流/CORS**：定位是本地演示项目。

下一步计划：RAG 召回优化（policy-05）→ 线上 Trace → SSE 流式 → Skill 分层���

---

## 🤝 贡献与协议 (Contribution & License)

本项目基于 **MIT License** 开源。如果您有任何优化建议或发现 Bug，欢迎提交 Pull Request 或 Issue！
