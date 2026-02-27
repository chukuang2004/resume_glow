# Resume Glow 项目待办事项

本文档记录项目的待实现功能和改进计划。

---

## 数据库持久化存储

### PostgreSQL 持久化存储实现

**状态**: ⏳ 待实现  
**优先级**: 中（生产环境建议）  
**参考文档**: `Communication_Protocol.md` 3.2节

#### 需要实现的内容

1. **数据库配置**
   - [x] 在 `app/config.py` 中预留 PostgreSQL 配置（`DATABASE_URL` 已存在，可选）
   - [ ] 连接池配置及实际连接逻辑（当前 `app/core/db.py` 仅为占位，未实现连接）

2. **数据库模型** (`app/models/db_models.py`)
   - [ ] 任务记录表（TaskRecord）
     - thread_id (主键)
     - user_id (外键)
     - resume_raw (原始简历)
     - jd_content (岗位描述)
     - optimized_content (优化后的简历)
     - radar_data (雷达图数据JSON)
     - total_score (总分)
     - created_at (创建时间)
     - completed_at (完成时间)
   - [ ] 雷达图历史快照表（RadarSnapshot）
     - id (主键)
     - task_id (外键)
     - radar_data (雷达图数据JSON)
     - score (分数)
     - snapshot_time (快照时间)
   - [ ] 用户反馈表（UserFeedback）
     - id (主键)
     - task_id (外键)
     - user_id (外键)
     - satisfaction_score (满意度评分 1-5)
     - feedback_text (反馈文本)
     - created_at (创建时间)

3. **数据库服务** (`app/services/db_service.py`)
   - [ ] 保存最终成果（save_final_result）
   - [ ] 保存雷达图快照（save_radar_snapshot）
   - [ ] 保存用户反馈（save_user_feedback）
   - [ ] 查询历史记录（get_task_history）
   - [ ] 查询用户历史（get_user_tasks）

4. **数据库初始化**
   - [ ] SQLAlchemy 配置（当前仅有 `app/core/db.py` 占位类，无 ORM）
   - [ ] 数据库连接管理
   - [ ] 数据库迁移脚本（Alembic）

5. **依赖更新**
   - [ ] 在 `requirements.txt` 中添加：
     - SQLAlchemy
     - psycopg2-binary 或 asyncpg
     - Alembic (数据库迁移)

6. **集成到工作流**
   - [ ] 在润色节点完成后，自动保存到 PostgreSQL
   - [ ] 在诊断节点执行时，保存雷达图快照

---

## 用户认证与授权

### 用户相关功能实现

**状态**: ⏳ 待实现  
**优先级**: 高（生产环境必需）  
**参考**: 常见Web应用用户系统

#### 需要实现的内容

1. **用户模型** (`app/models/user_models.py`)
   - [ ] 用户表（User）
     - id (主键)
     - username (用户名，唯一)
     - email (邮箱，唯一)
     - password_hash (密码哈希)
     - created_at (注册时间)
     - updated_at (更新时间)
     - is_active (是否激活)
     - last_login (最后登录时间)

2. **认证服务** (`app/services/auth_service.py`)
   - [ ] 用户注册（register_user）
     - 用户名/邮箱验证
     - 密码加密（bcrypt）
     - 邮箱唯一性检查
   - [ ] 用户登录（login_user）
     - 密码验证
     - JWT Token 生成
     - 登录记录
   - [ ] 用户登出（logout_user）
     - Token 失效处理
     - 登出记录
   - [ ] 用户注销（delete_user）
     - 软删除或硬删除
     - 关联数据清理
   - [ ] Token 验证（verify_token）
     - JWT Token 解析
     - Token 有效性检查

3. **API 路由** (`app/api/auth_routes.py`)
   - [ ] `POST /api/v1/auth/register` - 用户注册
   - [ ] `POST /api/v1/auth/login` - 用户登录
   - [ ] `POST /api/v1/auth/logout` - 用户登出
   - [ ] `DELETE /api/v1/auth/user` - 用户注销
   - [ ] `GET /api/v1/auth/me` - 获取当前用户信息
   - [ ] `PUT /api/v1/auth/password` - 修改密码
   - [ ] `POST /api/v1/auth/refresh` - 刷新Token

4. **中间件** (`app/middleware/auth.py`)
   - [ ] JWT Token 验证中间件
   - [ ] 用户权限检查
   - [ ] 请求日志记录

5. **依赖注入** (`app/api/dependencies.py`)
   - [ ] `get_current_user` - 获取当前登录用户
   - [ ] `get_optional_user` - 可选用户（用于匿名访问）

6. **配置更新**
   - [ ] JWT 密钥配置（JWT_SECRET_KEY）
   - [ ] Token 过期时间（JWT_EXPIRATION）
   - [ ] 密码加密配置

7. **依赖更新**
   - [ ] python-jose[cryptography] (JWT处理)
   - [ ] passlib[bcrypt] (密码加密)
   - [ ] python-multipart (表单处理，已包含)

8. **前端集成**
   - [ ] 登录页面
   - [ ] 注册页面
   - [ ] Token 存储（localStorage/sessionStorage）
   - [ ] API 请求自动携带 Token
   - [ ] Token 过期处理

9. **数据关联**
   - [ ] 任务记录关联 user_id
   - [ ] 用户历史记录查询
   - [ ] 用户数据权限控制

---

## 异步任务处理

### Celery 后台任务队列

**状态**: ⏳ 待实现  
**优先级**: 中（生产环境建议）  
**参考文档**: `plan.md` 5.1节

#### 需要实现的内容

1. **Celery 配置**
   - [ ] 在 `app/config.py` 中添加 Celery 配置
   - [ ] Celery Broker URL (Redis)
   - [ ] Celery Result Backend

2. **任务定义** (`app/tasks/`)
   - [ ] `resume_optimize_task` - 简历优化任务
   - [ ] 任务重试机制
   - [ ] 任务状态跟踪

3. **工作流集成**
   - [ ] 将 LangGraph 工作流改为 Celery 任务
   - [ ] 上传接口立即返回，后台异步执行
   - [ ] 任务进度查询接口

4. **依赖更新**
   - [ ] celery (任务队列)
   - [ ] celery[redis] (Redis作为broker)

---

## 文件生成服务

### 简历文件生成完善

**状态**: ✅ 已实现（见下方实现状态；仍有排版优化项）  
**优先级**: 中  
**参考文档**: `plan.md` 3.3节、`api.md` 2.4节

#### 实现状态

**状态**: ✅ 已完成  
**完成时间**: 2025-01-08  
**实现文件**: `app/services/file_generator.py`

1. **简历生成服务** (`app/services/file_generator.py`)
   - [x] PDF 生成（使用 reportlab）
     - 格式化文本
     - 样式设置（字体、颜色、布局）
     - Markdown格式支持（标题、段落、列表、加粗等）
     - 中文字体自动注册
   - [x] DOCX 生成（使用 python-docx）
     - 段落格式化
     - 标题样式
     - 列表和表格
     - Markdown格式支持

2. **依赖更新**
   - [x] reportlab (PDF生成) - 已添加到 `requirements.txt`
   - [x] python-docx (已包含，已用于生成)

3. **API 集成**
   - [x] 完善 `GET /api/v1/resume/download/{thread_id}` 接口
   - [x] 支持格式化的 PDF/DOCX 输出

4. **后续优化**（已知问题）
   - [ ] 下载时 Markdown 换行与列表解析：若传入内容中换行符丢失（单行文本），会导致 PDF/Word 只解析出单一标题块、列表未识别；需在生成前保留或规范化换行，或增强 `_parse_markdown_to_elements` 对行内 ` - ` 等列表模式的识别。

**相关文档**: `doc/DOWNLOAD_FEATURE.md`

---

## 代码结构完善

### 缺失的模块和组件

**状态**: ⏳ 部分实现  
**优先级**: 低（代码优化）  
**参考文档**: `plan.md` 二、项目结构设计

#### 需要实现的内容

1. **Agent 基类** (`app/agents/base.py`)
   - [ ] 定义 Agent 基类接口（当前仅有 `app/agents/interview/strategies/base.py` 面试策略基类）
   - [ ] 统一错误处理
   - [ ] 日志记录模板

2. **配置完善**
   - [x] LOG_LEVEL 配置项（已存在于 `app/core/config.py`，默认 INFO）
   - [x] 日志文件输出配置（已实现：`app/core/logger.py` 使用 LOG_DIR，按日写入 `app_YYYYMMDD.log` 与 `error_YYYYMMDD.log`）

---

## LLM 服务增强

### LLM 服务功能完善

**状态**: ⏳ 部分实现  
**优先级**: 低（功能增强）  
**参考文档**: `plan.md` 4.3节

#### 需要实现的内容

1. **Token 限制**
   - [ ] 输入 Token 计数
   - [ ] 输出 Token 限制
   - [ ] Token 使用统计

2. **流式输出**
   - [ ] 支持流式响应（Streaming）
   - [ ] 前端流式显示（打字机效果）

3. **Mock LLM 模式**
   - [ ] 开发环境 Mock 模式
   - [ ] 固定 JSON 响应（用于测试）
   - [ ] 避免开发时消耗 API 额度

---

## 测试覆盖

### 单元测试和集成测试

**状态**: ⏳ 待实现  
**优先级**: 中（代码质量）  
**参考文档**: `plan.md` 二、项目结构设计

#### 需要实现的内容

1. **测试框架**
   - [ ] pytest 配置
   - [ ] 测试依赖（pytest, pytest-asyncio, httpx）

2. **单元测试** (`tests/`)
   - [ ] `test_api.py` - API 接口测试
   - [ ] `test_agents.py` - Agent 功能测试
   - [ ] `test_workflow.py` - 工作流测试
   - [ ] `test_services.py` - 服务层测试

3. **测试工具**
   - [ ] Mock Redis
   - [ ] Mock LLM 响应
   - [ ] 测试数据准备

---

## 部署相关

### Docker 和部署配置

**状态**: ⏳ 待实现  
**优先级**: 中（生产部署）  
**参考文档**: `plan.md` 十、部署方案

#### 需要实现的内容

1. **Dockerfile**
   - [ ] Python 3.10 基础镜像
   - [ ] 依赖安装
   - [ ] 应用启动配置
   - [ ] 多阶段构建优化

2. **Docker Compose** (`docker-compose.yml`)
   - [ ] 应用服务
   - [ ] Redis 服务
   - [ ] PostgreSQL 服务（可选）
   - [ ] 网络配置
   - [ ] 环境变量配置

3. **部署脚本**
   - [ ] 启动脚本
   - [ ] 健康检查脚本
   - [ ] 数据库迁移脚本

---

## 其他待办事项

### 功能增强

- [ ] 错误重试机制完善（除LLM外其他服务：Redis、文件解析）
- [ ] 性能监控和日志系统（APM、指标收集）
- [ ] Token 优化和缓存机制
- [ ] API 限流（Rate Limiting）

### 优化改进

- [ ] 文件上传大小限制优化
- [ ] 工作流执行性能优化
- [ ] 前端用户体验优化
- [ ] 代码重构和优化

---

## 备注

- 所有待办事项按优先级排序
- 标记为"高优先级"的功能建议在MVP后尽快实现
- 数据库持久化和用户系统是生产环境的基础功能
- 当前MVP阶段已完成核心功能，以上为后续迭代计划
- **文档与代码同步**：本文档已根据当前代码库（config、logger、db、file_generator、api、agents、requirements 等）核对并更新