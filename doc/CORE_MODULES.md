# 核心模块架构文档

## 一、概述

`app/core/` 目录包含系统的核心基础设施模块，提供配置管理、日志系统、缓存和数据库等基础功能。这些模块为整个应用提供统一的基础服务。

## 二、目录结构

```
app/core/
├── __init__.py      # 模块导出（settings, logger, cache, db 等）
├── config.py        # 配置管理
├── logger.py        # 日志系统
├── cache.py         # Redis 缓存封装
└── db.py            # 数据库配置（预留）
```

## 三、模块详解

### 3.1 配置管理 (`config.py`)

#### 功能
- 统一管理所有配置项
- 支持环境变量和 `.env` 文件
- 使用 Pydantic Settings 进行类型验证
- 通过 `settings` 单例全局访问

#### 配置项分类

**应用配置**
- `APP_NAME`: 应用名称（默认: Resume Glow API）
- `APP_VERSION`: 应用版本（默认: 1.0.0）
- `DEBUG`: 调试模式

**服务器配置**
- `HOST`: 监听地址（默认: 0.0.0.0）
- `PORT`: 监听端口（默认: 8000）

**Redis 配置**
- `REDIS_URL`: Redis 连接 URL（默认: redis://localhost:6379/0）
- `STATE_TTL`: 状态过期时间，秒（默认: 86400，24 小时）

**LLM 配置**
- `LLM_PROVIDER`: 提供商（openai / anthropic / siliconflow）
- `LLM_MODEL`: 模型名称（默认: gpt-4o）
- `LLM_TEMPERATURE`: 温度参数（默认: 0.7）
- `LLM_SEED`: 随机种子（默认: 42，用于润色等场景保证输出一致性）
- `LLM_TIMEOUT`: 调用超时秒数（默认: 60）
- `OPENAI_API_KEY`: OpenAI API 密钥
- `ANTHROPIC_API_KEY`: Anthropic API 密钥
- `SILICONFLOW_API_KEY`: SiliconFlow API 密钥
- `SILICONFLOW_BASE_URL`: SiliconFlow API 地址

**文件配置**
- `UPLOAD_DIR`: 上传目录（默认: ./uploads）
- `MAX_FILE_SIZE`: 最大文件大小，字节（默认: 5MB）

**工作流配置**
- `SCORE_THRESHOLD`: 分数阈值（默认: 80），达到后进入润色
- `MAX_ITERATIONS`: 最大采访轮次（默认: 2）
- `MAX_INTERVIEW_HISTORY_ENTRIES`: 历史对话最大保留条数（默认: 5）
- `MAX_INTERVIEW_HISTORY_LENGTH`: 历史对话最大字符数（默认: 2000）

**策略引擎配置**
- `ENABLE_STRATEGY_ENGINE`: 是否启用策略引擎（默认: True）

**智能追问配置**
- `ENABLE_FOLLOWUP`: 是否启用智能追问（默认: True）
- `FOLLOWUP_THRESHOLD`: 追问阈值（默认: 0.6，暂未使用）
- `MAX_FOLLOWUP_DEPTH`: 最大追问深度（默认: 2，暂未使用）

**上下文记忆配置**
- `ENABLE_CONTEXT_MEMORY`: 是否启用上下文记忆（默认: True）
- `MAX_CONTEXT_LENGTH`: 最大上下文长度，字符数（默认: 5000）
- `MEMORY_EXTRACTION_INTERVAL`: 关键信息提取间隔，每 N 轮（默认: 2）

**用户画像配置**
- `ENABLE_USER_PROFILE`: 是否启用用户画像分析（默认: True）
- `PROFILE_ANALYSIS_TEMPERATURE`: 画像分析温度（默认: 0.3）

**润色节点配置**
- `POLISHING_ENABLE_STRICT_MODE`: 是否启用严格模式，禁止编造数据（默认: True）
- `POLISHING_REQUIRE_DATA_SOURCE`: 是否要求标注数据来源（默认: True）
- `POLISHING_FALLBACK_ON_VALIDATION_FAIL`: 验证失败时是否回退到原始简历（默认: True）

**日志配置**
- `LOG_DIR`: 日志目录（默认: ./logs）
- `LOG_LEVEL`: 日志级别（DEBUG / INFO / WARNING / ERROR / CRITICAL，默认: INFO）
- `UVICORN_ACCESS_LOG`: 是否启用 uvicorn 访问日志（默认: False）

**数据库配置（预留）**
- `DATABASE_URL`: 数据库连接 URL（PostgreSQL 等）

#### 使用示例

```python
from app.core.config import settings

# 访问配置
print(settings.APP_NAME)
print(settings.REDIS_URL)
print(settings.LOG_LEVEL)
print(settings.SCORE_THRESHOLD)
```

---

### 3.2 日志系统 (`logger.py`)

#### 功能
- 统一的日志管理
- 文件日志和控制台输出
- 按日期自动创建日志文件
- 专用日志记录器

#### 日志文件

日志文件自动创建在 `LOG_DIR` 目录下：
- `app_YYYYMMDD.log`: 当天的所有日志
- `error_YYYYMMDD.log`: 当天的错误日志

#### 日志级别

- `DEBUG`: 调试信息（开发环境）
- `INFO`: 常规信息（生产环境推荐）
- `WARNING`: 警告信息
- `ERROR`: 错误信息
- `CRITICAL`: 严重错误

#### 专用日志记录器

```python
from app.core.logger import (
    logger,              # 默认日志记录器 (resume_glow)
    setup_logger,         # 创建自定义记录器
    get_api_logger,       # API 日志记录器
    get_service_logger,   # 服务日志记录器
    get_database_logger   # 数据库日志记录器
)

# 使用默认记录器
logger.info("这是一条信息日志")

# 使用专用记录器
api_logger = get_api_logger()
api_logger.info("API 请求日志")
```

#### 辅助函数

```python
from app.core.logger import log_request, log_response, log_error

# 记录请求
log_request(logger, "POST", "/api/v1/resume/optimize", {"file": "resume.pdf"})

# 记录响应
log_response(logger, 200, {"code": 200, "message": "success"})

# 记录错误
try:
    # 业务代码
    pass
except Exception as e:
    log_error(logger, e, context="上传简历")
```

---

### 3.3 Redis 缓存 (`cache.py`)

#### 功能
- Redis 连接管理
- 通用缓存操作
- JSON 序列化/反序列化
- 模式匹配和批量操作

#### 连接管理

```python
from app.core.cache import cache

# 自动连接（首次使用时）
cache.connect()

# 检查连接状态
if cache.is_connected():
    print("Redis 已连接")

# 手动断开
cache.disconnect()

# 上下文管理器
with cache:
    cache.set("key", "value")
    # 退出时自动断开连接
```

#### 基础操作

```python
# 设置缓存
cache.set("user:123", "John Doe", ttl=3600)

# 获取缓存
name = cache.get("user:123")

# 检查存在
if cache.exists("user:123"):
    print("缓存存在")

# 删除缓存
cache.delete("user:123")
```

#### JSON 操作

```python
# 设置 JSON 对象
user_data = {"id": 123, "name": "John"}
cache.set_json("user:123", user_data, ttl=3600)

# 获取 JSON 对象
user = cache.get_json("user:123")
```

#### 高级操作

```python
# 设置过期时间
cache.expire("key", 7200)

# 获取剩余过期时间
remaining = cache.ttl("key")  # 返回秒数，-1 表示永不过期，-2 表示不存在

# 获取匹配的键
keys = cache.keys("user:*")  # ["user:123", "user:456", ...]

# 清除匹配模式的所有键
count = cache.clear_pattern("user:*")
```

#### 直接访问 Redis 客户端

```python
# 获取 Redis 客户端实例（用于高级操作）
client = cache.client
if client:
    client.hset("hash:key", "field", "value")
```

---

### 3.4 数据库配置 (`db.py`)

#### 功能
- 数据库连接管理（预留）
- 上下文管理器支持
- 为将来的 PostgreSQL 支持做准备

#### 使用示例（待实现）

```python
from app.core.db import db

# 上下文管理器
with db:
    # 数据库操作（当前未实现）
    pass
```

---

## 四、模块间关系

### 4.1 依赖关系

```
config.py (配置)
    ↓
logger.py (日志) ──→ 使用 config 获取 LOG_DIR、LOG_LEVEL
cache.py (缓存) ──→ 使用 config 获取 REDIS_URL、STATE_TTL
db.py (数据库) ──→ 使用 config 获取 DATABASE_URL
```

### 4.2 业务服务使用

所有业务服务都基于核心模块构建：

```python
# services/redis_service.py
from app.core.cache import cache
from app.core.config import settings
from app.core.logger import logger

# 使用 cache 进行 Redis 操作
cache.set_json(key, state, ttl=settings.STATE_TTL)
```

---

## 五、最佳实践

### 5.1 配置管理

1. **使用环境变量**：生产环境通过环境变量配置
2. **使用 .env 文件**：开发环境使用 `.env` 文件
3. **类型安全**：所有配置项都有类型提示和默认值

### 5.2 日志使用

1. **选择合适的级别**：生产环境使用 INFO，开发环境使用 DEBUG
2. **使用专用记录器**：不同模块使用对应的日志记录器
3. **记录上下文**：使用 `log_error()` 记录错误时提供上下文信息

### 5.3 缓存使用

1. **统一使用 cache 模块**：所有 Redis 操作都通过 `cache` 对象
2. **合理设置 TTL**：根据数据特性设置合适的过期时间
3. **错误处理**：所有方法都有错误处理，返回安全值

---

## 六、扩展指南

### 6.1 添加新配置项

在 `config.py` 的 `Settings` 类中添加：

```python
NEW_CONFIG: str = Field(
    default="default_value",
    description="配置项说明"
)
```

### 6.2 添加新日志记录器

在 `logger.py` 中添加：

```python
def get_custom_logger() -> logging.Logger:
    """获取自定义日志记录器"""
    return setup_logger("custom", "INFO")
```

### 6.3 扩展缓存功能

在 `cache.py` 的 `Cache` 类中添加新方法：

```python
def custom_method(self, key: str) -> bool:
    """自定义缓存方法"""
    # 实现逻辑
    pass
```

---

## 七、参考文档

- 缓存使用说明: `backend/app/core/cache_使用说明.md`
- 后端 README: `backend/README.md`
- 架构总览: `doc/ARCHITECTURE.md`
