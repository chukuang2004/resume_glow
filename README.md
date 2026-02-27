# ✨ Resume Glow

> AI 简历智能优化系统 —— 3 分钟，让你的简历匹配度提升 50%

Resume Glow 是一个基于大语言模型 (LLM) 的简历优化工具。通过**五维诊断**、**AI 引导式采访**和**智能润色**，帮助求职者挖掘经历亮点、补充量化数据，生成与目标岗位高度匹配的简历。

[English](#english) | 简体中文

---

## 功能特性

- 📤 **多格式上传**：支持 PDF、DOCX、TXT，拖拽上传，最大 5MB
- 📊 **五维诊断**：岗位匹配度、技术栈、影响力、结构、职业化 —— 雷达图可视化
- 👤 **用户画像**：AI 分析简历后生成画像，用户可确认或修正，影响后续提问策略
- 💬 **AI 采访**：根据缺口生成追问，引导用户补充量化数据与关键经历
- ✨ **智能润色**：整合所有信息，生成优化后的简历，支持 Markdown
- 📥 **一键导出**：PDF / Word 格式下载
- ⚠️ **友好错误提示**：解析失败时展示结构化错误信息与解决方案

---

## 技术架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React + Vite)                    │
│  上传 → 诊断/采访 → 画像确认 → 结果对比 → 下载                     │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Backend (FastAPI + LangGraph)                 │
│  诊断 Agent → 用户画像 → 画像确认 → 路由 → 采访 Agent / 润色 Agent  │
└─────────────────────────────────────────────────────────────────┘
                                │
                    ┌───────────┴───────────┐
                    ▼                       ▼
              Redis (状态)              LLM (OpenAI/Claude/SiliconFlow)
```

**后端**：FastAPI、LangGraph、Redis、pdfplumber、python-docx、reportlab  
**前端**：React 18、TypeScript、Vite 5、Ant Design、ECharts、react-markdown

---

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- Redis

### 1. 克隆项目

```bash
git clone https://github.com/chukuang2004/resume-glow.git
cd resume-glow
```

### 2. 启动后端

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env，配置 LLM_API_KEY 等
```

启动 Redis（若未运行）：

```bash
docker run -d -p 6379:6379 redis:latest
```

启动服务：

```bash
python -m app.main
# 或: uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

后端将运行在 http://localhost:8000

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端将运行在 http://localhost:3000

**注意**：确保 `frontend/vite.config.ts` 中的 `server.proxy` 目标端口与后端一致（默认 8000）。

### 4. 访问应用

打开 http://localhost:3000 ，上传简历和岗位描述，开始智能优化。

---

## 项目结构

```
resume-glow/
├── backend/                 # 后端服务
│   ├── app/
│   │   ├── agents/         # 诊断、采访、润色、画像 Agent
│   │   ├── workflow/       # LangGraph 工作流
│   │   ├── api/            # API 路由
│   │   ├── services/       # 业务服务
│   │   └── core/           # 配置、日志、缓存
│   ├── requirements.txt
│   └── .env.example
├── frontend/                # 前端应用
│   ├── src/
│   │   ├── components/     # 上传、诊断、画像、结果、错误
│   │   ├── services/       # API 封装
│   │   └── types/          # TypeScript 类型
│   └── package.json
├── doc/                     # 文档
│   ├── api.md              # API 规格
│   ├── ARCHITECTURE.md     # 架构说明
│   ├── WORKFLOW_FLOW.md    # 工作流
│   ├── UI.md               # 前端 UI 设计
│   └── ...
└── README.md
```

---

## 配置说明

### 后端 (.env)

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `LLM_PROVIDER` | LLM 提供商 | openai / anthropic / siliconflow |
| `OPENAI_API_KEY` | OpenAI API 密钥 | - |
| `LLM_MODEL` | 模型名称 | gpt-4o |
| `REDIS_URL` | Redis 连接 | redis://localhost:6379/0 |
| `SCORE_THRESHOLD` | 进入润色分数阈值 | 80 |
| `MAX_ITERATIONS` | 最大采访轮次 | 2 |

完整配置见 `backend/.env.example`

---

## 文档

| 文档 | 说明 |
|------|------|
| [API 规格](doc/api.md) | 接口定义与请求/响应格式 |
| [架构说明](doc/ARCHITECTURE.md) | 系统架构与模块划分 |
| [工作流](doc/WORKFLOW_FLOW.md) | LangGraph 工作流详解 |
| [通信协议](doc/Communication_Protocol.md) | Agent 间状态与数据流转 |
| [UI 设计](doc/UI.md) | 前端阶段与组件说明 |
| [后端 README](backend/README.md) | 后端详细说明 |
| [前端 README](frontend/README.md) | 前端详细说明 |

---

## 开源协议

本项目采用 [MIT License](LICENSE) 开源。

---

## 贡献

欢迎提交 Issue 和 Pull Request！

---

<a id="english"></a>

## English

**Resume Glow** is an AI-powered resume optimization tool. It analyzes your resume against a target job description, identifies gaps, guides you through AI-driven follow-up questions to uncover quantifiable achievements, and generates an optimized resume.

**Features**: Multi-format upload (PDF/DOCX/TXT), 5-dimension radar chart diagnosis, user profile analysis, AI interview for gap-filling, smart polishing, PDF/Word export.

**Tech**: FastAPI, LangGraph, Redis, React, TypeScript, Vite, Ant Design, ECharts.

**Quick Start**: See the Chinese section above. Configure `LLM_PROVIDER` and API keys in `backend/.env`, then run backend (port 8000) and frontend (port 3000).
