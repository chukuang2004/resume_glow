这份文档整理了基于 **Agent 工作流** 的 AI 简历优化系统后端架构。它旨在通过「诊断 → 用户画像（可选）→ 采访 → 润色」的闭环，解决用户简历内容单薄、匹配度低的痛点。

> **文档与代码同步**：已根据 `app/workflow/`、`app/agents/`、`app/core/`、`app/services/`、`app/api/` 等核对更新。

---

# 后端架构设计文档：AI 简历智能优化系统

## 1. 业务目标

构建一个基于 LLM Agent 的简历优化引擎，通过**可视化诊断（雷达图）**发现简历缺口，并利用**引导式对话（Interview Mode）**深度挖掘用户经历，最终生成高匹配度的优质简历。

---

## 2. 核心系统架构

系统采用 **有状态的编排式多代理架构 (Stateful Orchestrated Multi-Agent)**，使用 **LangGraph** 作为核心框架。

### 2.1 逻辑工作流 (Workflow)

当前工作流（`app/workflow/graph.py`）节点与边：

```
[诊断节点] (diagnostic)
    ↓
[用户画像节点] (profile)
    ↓
[画像确认节点] (profile_confirmation)
    ↓
[路由节点] (router)
    ↓
    ├─→ [采访节点] (interview) ─→ [END]
    │
    └─→ [润色节点] (polishing) ─→ [END]
```

**流程说明：**

1. **Input:** 用户上传简历 (PDF/DOCX/TXT) + 目标岗位描述 (JD)，`/api/v1/resume/optimize` 立即返回 `thread_id`，解析与工作流在后台异步执行。
2. **Diagnostic Node:** 识别岗位类型、执行五维评分、生成雷达图与 `critical_gaps`，状态写入 Redis。
3. **Profile Node:** 若启用 `ENABLE_USER_PROFILE`，分析用户画像（经验水平、简历质量、数据积累、项目经验），设置 `user_profile_confirmed=False`。
4. **Profile Confirmation Node:** 若未确认，设置 `status=PROFILE_CONFIRMING` 并结束工作流，等待用户通过 `/api/v1/resume/confirm-profile` 确认后，由 API 手动执行后续节点。
5. **Router:** 若 `score >= SCORE_THRESHOLD` 或 `iteration >= MAX_ITERATIONS` → 润色；若有 `critical_gaps` 且未达最大轮次 → 采访。
6. **Interview Node:** Interview Agent 生成追问问题，更新 `interview_history`，工作流结束。
7. **用户回答:** 用户通过 `/api/v1/resume/answer` 提交回答，API 将回答写入 `interview_history` 后**重新触发工作流**（从 diagnostic 开始）。
8. **Polishing Node:** Polishing Agent 生成最终优化内容，写入 `optimized_content`、`edit_summary`，`status=COMPLETED`。

---

## 3. 代理（Agent）定义

### 3.1 诊断代理 (Diagnostic Agent)

- **职责：** 语义比对简历与 JD 的匹配度，量化评估。
- **评估维度（五维模型）：**
  1. **岗位匹配度 (Matching):** 核心技能词匹配率
  2. **技术栈完备度 (Tech Stack):** 行业标准工具链覆盖率
  3. **影响力与量化 (Impact):** 数据、结果支撑程度
  4. **逻辑与结构 (Structure):** 布局及 STAR 法则应用
  5. **职业化程度 (Professionalism):** 动词使用及行业术语规范
- **实现：** `app/agents/diagnostic/agent.py`

### 3.2 用户画像分析 (Profile Analyzer)

- **职责：** 分析简历与 JD，输出经验水平、简历质量、数据积累、项目经验等维度，供采访与润色参考。
- **实现：** `app/agents/profile/analyzer.py`，可由 `ENABLE_USER_PROFILE` 关闭。

### 3.3 采访代理 (Interview Agent)

- **职责：** 针对 `critical_gaps` 生成填空式问题；支持多策略（技术/翻译/销售/市场等）、智能追问、上下文记忆。
- **策略：** 轮次由 `MAX_ITERATIONS` 限制（默认 2 轮）。
- **实现：** `app/agents/interview/agent.py`，详见 `doc/INTERVIEW_AGENT.md`。

### 3.4 润色代理 (Polishing Agent)

- **职责：** 在严格模式下，先提取并验证结构化数据，再基于验证后的数据生成优化内容，避免编造。
- **原则：** 强动词开头、技术栈嵌入描述、结果数据高亮；所有数字与技术栈须有明确来源。
- **实现：** `app/agents/polishing/agent.py`，详见 `doc/POLISHING_AGENT.md`。

---

## 4. 数据协议 (State Schema)

后端 Agent 之间传递的核心状态定义于 `app/models/state.py`（`ResumeTaskState`）：

```python
{
    "thread_id": str,
    "resume_raw": str,
    "jd_content": str,
    "radar_data": Dict[str, int],      # matching, tech_stack, impact, structure, professionalism
    "total_score": int,
    "critical_gaps": List[Dict],       # dimension, reason, interview_question
    "job_category": Optional[str],    # 技术|翻译|销售|市场|设计|产品|运营|其他
    "interview_history": List[Dict],  # question, answer, iteration, timestamp
    "current_question": Optional[str],
    "iteration_count": int,
    "user_profile": Optional[Dict],
    "user_profile_confirmed": Optional[bool],
    "status": str,                    # DIAGNOSING | PROFILE_CONFIRMING | INTERVIEWING | POLISHING | COMPLETED
    "optimized_content": Optional[str],
    "edit_summary": Optional[str]
}
```

状态持久化于 Redis（`app/services/redis_service.py`），Key 格式 `resume:task:{thread_id}`，TTL 由 `STATE_TTL` 配置（默认 24 小时）。

---

## 5. 技术栈

- **语言：** Python 3.10+
- **Agent 框架：** LangGraph
- **大模型：** OpenAI GPT-4o / Anthropic Claude / SiliconFlow（可配置）
- **API 框架：** FastAPI
- **状态存储：** Redis（`app/core/cache.py` 封装，`redis_service` 使用）
- **向量数据库：** 当前未使用；可扩展用于行业词库或 JD 匹配

---

## 6. 核心模块架构

### 6.1 配置管理 (`app/core/config.py`)

统一管理配置，支持环境变量与 `.env`：

- 应用配置（名称、版本、调试模式）
- 服务器配置（主机、端口）
- Redis 配置（`REDIS_URL`、`STATE_TTL`）
- LLM 配置（提供商、模型、API 密钥、`LLM_SEED`）
- 工作流配置（`SCORE_THRESHOLD`、`MAX_ITERATIONS`、`MAX_INTERVIEW_HISTORY_ENTRIES` 等）
- 日志配置（`LOG_DIR`、`LOG_LEVEL`）

### 6.2 日志系统 (`app/core/logger.py`)

- **文件日志：** 按日创建 `app_YYYYMMDD.log`、`error_YYYYMMDD.log`
- **控制台输出：** 实时显示
- **专用记录器：** `get_api_logger()`、`get_service_logger()`、`get_database_logger()`

### 6.3 Redis 缓存 (`app/core/cache.py`)

- **连接管理：** `connect()`、`disconnect()`、`is_connected()`
- **基础操作：** `get()`、`set()`、`delete()`、`exists()`
- **JSON 操作：** `get_json()`、`set_json()`
- **TTL：** `set()`、`set_json()` 支持 `ttl` 参数

业务层通过 `app/services/redis_service.py` 使用 cache，管理 `ResumeTaskState` 的存取与更新。

### 6.4 数据库配置 (`app/core/db.py`)

预留 PostgreSQL 支持，当前为占位实现，`DATABASE_URL` 可选配置。

### 6.5 模块使用

```python
from app.core import settings, logger, cache, db
# 或
from app.core.config import settings
from app.core.logger import logger
from app.core.cache import cache
```

---

## 7. API 与工作流触发

| 接口 | 作用 |
|------|------|
| `POST /api/v1/resume/optimize` | 上传简历与 JD，创建任务，后台启动工作流（从 diagnostic 开始） |
| `GET /api/v1/resume/status/{thread_id}` | 轮询状态，获取雷达图、追问、优化结果等 |
| `POST /api/v1/resume/answer` | 提交回答，更新 `interview_history` 后重新触发工作流 |
| `POST /api/v1/resume/confirm-profile` | 确认用户画像，手动执行 router → interview/polishing |
| `GET /api/v1/resume/download/{thread_id}` | 下载优化后的 PDF/Word |

详见 `doc/api.md`。

---

## 8. MVP 阶段成功关键点

1. **反馈循环：** 用户回答问题后，工作流从诊断重新执行，雷达图分值即时更新。
2. **兜底机制：** 润色 Agent 在验证失败或异常时，可回退到原始简历并给出明确提示（`POLISHING_FALLBACK_ON_VALIDATION_FAIL`）。
3. **Token 优化：** 历史对话、简历、JD 均有长度限制与压缩策略，降低延迟与成本。
