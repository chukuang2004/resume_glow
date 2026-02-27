# Resume Glow Backend

AI 简历智能优化系统后端服务

## 技术栈

- **框架**: FastAPI
- **Agent 框架**: LangGraph
- **LLM**: OpenAI GPT-4o / Anthropic Claude / SiliconFlow（可配置）
- **状态存储**: Redis
- **文件解析**: pdfplumber, python-docx
- **文件生成**: reportlab (PDF), python-docx (Word)

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并填写配置：

```bash
cp .env.example .env
```

主要配置项：

| 分类 | 配置项 | 说明 |
|------|--------|------|
| 应用 | `APP_NAME`, `APP_VERSION`, `DEBUG` | 应用基础配置 |
| 服务器 | `HOST`, `PORT` | 默认 `0.0.0.0:8000` |
| Redis | `REDIS_URL`, `STATE_TTL` | 默认 24 小时过期 |
| LLM | `LLM_PROVIDER` | openai / anthropic / siliconflow |
| LLM | `LLM_MODEL`, `LLM_TEMPERATURE`, `LLM_SEED` | 模型与输出稳定性 |
| LLM | `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `SILICONFLOW_API_KEY` | 按 provider 配置 |
| 文件 | `UPLOAD_DIR`, `MAX_FILE_SIZE` | 默认 5MB |
| 工作流 | `SCORE_THRESHOLD`, `MAX_ITERATIONS` | 默认 80 分、2 轮采访 |
| 用户画像 | `ENABLE_USER_PROFILE` | 是否启用画像分析 |
| 日志 | `LOG_DIR`, `LOG_LEVEL`, `UVICORN_ACCESS_LOG` | 日志目录与级别 |

完整配置请参考 `.env.example`

### 3. 启动 Redis

```bash
# 使用 Docker
docker run -d -p 6379:6379 redis:latest

# 或使用本地 Redis
redis-server
```

### 4. 启动服务

```bash
# 方式 1：模块方式（推荐）
python -m app.main

# 方式 2：uvicorn（推荐生产环境）
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. 访问 API 文档

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/v1/resume/optimize` | POST | 上传简历和 JD，初始化任务 |
| `/api/v1/resume/status/{thread_id}` | GET | 查询任务状态（轮询） |
| `/api/v1/resume/answer` | POST | 提交补充回答 |
| `/api/v1/resume/confirm-profile` | POST | 确认用户画像 |
| `/api/v1/resume/download/{thread_id}` | GET | 下载优化后的简历（format=pdf\|docx） |

详细规格见项目根目录 `doc/api.md`

## 项目结构

```
backend/
├── app/
│   ├── main.py              # FastAPI 应用入口
│   ├── api/                 # API 路由
│   │   └── routes.py
│   ├── agents/              # Agent 实现
│   │   ├── diagnostic/      # 诊断 Agent（五维评分）
│   │   ├── interview/      # 采访 Agent（追问生成）
│   │   ├── polishing/      # 润色 Agent
│   │   └── profile/        # 用户画像分析
│   ├── workflow/            # LangGraph 工作流
│   │   ├── graph.py        # 工作流图定义
│   │   └── nodes.py        # 节点实现
│   ├── services/            # 业务服务
│   │   ├── redis_service.py
│   │   ├── file_parser.py
│   │   ├── file_generator.py
│   │   └── llm_service.py
│   ├── models/              # 数据模型
│   ├── core/                # 核心模块（配置、日志、缓存）
│   └── utils/               # 工具函数
├── requirements.txt
├── .env.example
└── README.md
```

## 工作流说明

1. **诊断** → **用户画像** → **画像确认**（可选）→ **路由**
2. **路由**：根据分数与轮次决定进入 **采访** 或 **润色**
3. **采访**：生成追问，等待用户回答后重新从诊断开始
4. **润色**：整合信息，生成优化后的简历

详见 `doc/WORKFLOW_FLOW.md`

## 核心模块使用

### 配置管理

```python
from app.core.config import settings

print(settings.APP_NAME)
print(settings.REDIS_URL)
print(settings.SCORE_THRESHOLD)
```

### 日志系统

```python
from app.core.logger import logger, get_api_logger

logger.info("这是一条日志")
api_logger = get_api_logger()
api_logger.info("API 日志")
```

日志文件（`LOG_DIR` 目录，默认 `./logs/`）：
- `app_YYYYMMDD.log` - 所有日志
- `error_YYYYMMDD.log` - 错误日志

### Redis 缓存

```python
from app.core.cache import cache

cache.set("key", "value", ttl=3600)
value = cache.get("key")
cache.set_json("data:123", {"name": "John"})
data = cache.get_json("data:123")
```

## 注意事项

- 确保 Redis 服务运行正常
- 配置正确的 LLM API 密钥（按 `LLM_PROVIDER` 选择）
- 文件上传大小限制 5MB（可配置 `MAX_FILE_SIZE`）
- 状态数据在 Redis 中保存 24 小时（可配置 `STATE_TTL`）
- 日志目录可通过 `LOG_DIR` 配置

## 参考文档

- API 规格: `doc/api.md`
- 工作流: `doc/WORKFLOW_FLOW.md`
- 通信协议: `doc/Communication_Protocol.md`
- 核心模块: `doc/CORE_MODULES.md`
