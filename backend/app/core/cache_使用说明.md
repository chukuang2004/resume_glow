# Cache 模块使用说明

## 一、概述

`app/core/cache.py` 提供了 Redis 缓存的封装，类似于 `db.py` 的结构，提供统一的缓存操作接口。

## 二、功能特性

### 2.1 连接管理
- 自动连接管理
- 连接状态检查
- 上下文管理器支持
- 自动重连机制

### 2.2 基础操作
- `get(key)` - 获取缓存值
- `set(key, value, ttl)` - 设置缓存值
- `delete(key)` - 删除缓存
- `exists(key)` - 检查是否存在

### 2.3 JSON 操作
- `get_json(key)` - 获取并解析 JSON
- `set_json(key, value, ttl)` - 设置 JSON 缓存

### 2.4 高级操作
- `expire(key, ttl)` - 设置过期时间
- `ttl(key)` - 获取剩余过期时间
- `keys(pattern)` - 获取匹配的键列表
- `clear_pattern(pattern)` - 清除匹配模式的所有键

## 三、使用示例

### 3.1 基础使用

```python
from app.core.cache import cache

# 自动连接（首次使用时）
cache.connect()

# 设置缓存
cache.set("user:123", "John Doe", ttl=3600)

# 获取缓存
name = cache.get("user:123")
print(name)  # "John Doe"

# 检查是否存在
if cache.exists("user:123"):
    print("缓存存在")

# 删除缓存
cache.delete("user:123")
```

### 3.2 JSON 操作

```python
from app.core.cache import cache

# 设置 JSON 对象
user_data = {
    "id": 123,
    "name": "John Doe",
    "email": "john@example.com"
}
cache.set_json("user:123", user_data, ttl=3600)

# 获取 JSON 对象
user = cache.get_json("user:123")
print(user["name"])  # "John Doe"
```

### 3.3 上下文管理器

```python
from app.core.cache import cache

# 使用上下文管理器（自动连接和断开）
with cache:
    cache.set("key1", "value1")
    cache.set("key2", "value2")
    # 退出时自动断开连接
```

### 3.4 模式匹配

```python
from app.core.cache import cache

# 获取所有匹配的键
user_keys = cache.keys("user:*")
print(user_keys)  # ["user:123", "user:456", ...]

# 清除所有匹配的键
count = cache.clear_pattern("user:*")
print(f"清除了 {count} 个键")
```

### 3.5 过期时间管理

```python
from app.core.cache import cache

# 设置缓存
cache.set("key", "value", ttl=3600)

# 获取剩余过期时间
remaining = cache.ttl("key")
print(f"剩余时间: {remaining} 秒")

# 更新过期时间
cache.expire("key", 7200)  # 延长到2小时
```

### 3.6 高级操作（直接使用 Redis 客户端）

```python
from app.core.cache import cache

# 获取 Redis 客户端实例（用于高级操作）
client = cache.client
if client:
    # 使用 Redis 原生方法
    client.hset("hash:key", "field", "value")
    client.hget("hash:key", "field")
```

## 四、与 RedisService 的关系

### 4.1 设计理念

- **`cache.py`**: 提供通用的 Redis 缓存操作，作为底层封装
- **`redis_service.py`**: 提供业务特定的状态管理（ResumeTaskState）

### 4.2 使用建议

- **通用缓存操作**: 使用 `app.core.cache`
- **简历任务状态管理**: 继续使用 `app.services.redis_service`

### 4.3 未来重构（可选）

如果需要，可以将 `RedisService` 重构为使用 `cache` 模块：

```python
# 重构后的 RedisService 示例
from app.core.cache import cache

class RedisService:
    def _get_key(self, thread_id: str) -> str:
        return f"resume:task:{thread_id}"
    
    def save_state(self, state: ResumeTaskState) -> bool:
        key = self._get_key(state["thread_id"])
        return cache.set_json(key, state, ttl=settings.STATE_TTL)
    
    def get_state(self, thread_id: str) -> Optional[ResumeTaskState]:
        key = self._get_key(thread_id)
        data = cache.get_json(key)
        return ResumeTaskState(**data) if data else None
```

## 五、配置

在 `.env` 文件中配置：

```bash
# Redis配置
REDIS_URL=redis://localhost:6379/0
STATE_TTL=86400  # 默认TTL（秒）
```

## 六、错误处理

所有方法都包含错误处理，失败时返回安全值：
- `get()` / `get_json()` - 返回 `None`
- `set()` / `set_json()` - 返回 `False`
- `delete()` - 返回 `False`
- `exists()` - 返回 `False`

## 七、日志

所有操作都会记录日志：
- 连接成功/失败
- 操作成功/失败
- 错误详情

日志级别：
- `INFO`: 连接相关
- `DEBUG`: 常规操作
- `ERROR`: 错误信息
