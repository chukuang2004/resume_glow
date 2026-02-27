# AI 简历优化系统：后端 API 技术规格文档 (V1.0)

**文档与代码同步**：已根据当前 `app/api/routes.py`、`app/models/schemas.py`、`app/main.py` 核对更新。

## 1. 总体交互流程

1. **初始化：** 用户上传文件和 JD，后端立即返回 `thread_id`，文件解析与工作流在**后台异步执行**，状态先为 `PENDING`。
2. **轮询与诊断：** 前端轮询 `GET /api/v1/resume/status/{thread_id}`，根据 `status` / `next_action` 展示雷达图、追问或用户画像确认。
3. **补充信息：** 用户通过 `POST /api/v1/resume/answer` 提交回答，或通过 `POST /api/v1/resume/confirm-profile` 确认画像；系统继续工作流并更新状态。
4. **交付：** 当 `status === "COMPLETED"` 时，可展示 `optimized_content` 并提供 `GET /api/v1/resume/download/{thread_id}` 下载。

---

## 2. API 接口详解

**基础路径：** 简历相关接口统一前缀为 `/api/v1/resume`（见 `app/api/routes.py` 中 `router = APIRouter(prefix="/api/v1/resume", tags=["resume"])`）。

### 2.1 初始化优化任务 (Upload & Initialize)

将原始文件和目标岗位描述一次性提交，创建任务。**接口立即返回**，文件解析与 AI 工作流在后台异步执行。

* **Endpoint:** `POST /api/v1/resume/optimize`
* **Content-Type:** `multipart/form-data`

| 参数名 | 位置 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `resume_file` | body | File | 是 | 支持 .pdf, .docx, .txt（最大 5MB，由 `MAX_FILE_SIZE` 配置） |
| `jd_content` | body | String | 是 | 目标岗位的职位描述文本 |
| `user_id` | body | String | 否 | 预留，用于将来用户鉴权及历史记录关联（当前未校验） |

* **Response (200 OK):**

```json
{
  "code": 200,
  "data": {
    "thread_id": "task_81b8603b9fb4",
    "status": "PENDING"
  },
  "message": "文件上传成功，正在处理中..."
}
```

* **说明：** 解析或工作流若失败，状态会变为 `ERROR`，轮询时可从 `data.error_info` 获取原因与建议（见 2.2）。
* **错误响应：** `400` 文件格式不支持/文件过大；`500` 保存状态失败等。

---

### 2.2 任务状态轮询 (Status Polling)

前端可每隔 2–3 秒调用一次，根据 `data.status` 与 `data.next_action` 驱动 UI。可选返回字段：`resume_raw`、`user_profile`、`error_info`（失败时含 type、message、detail、solution）。

* **Endpoint:** `GET /api/v1/resume/status/{thread_id}`
* **Response (状态：需要补充信息 - NEED_INFO):**

```json
{
  "code": 200,
  "data": {
    "status": "INTERVIEWING",
    "next_action": "NEED_INFO",
    "radar_data": {
      "matching": 55, "tech_stack": 70, "impact": 42, "structure": 80, "professionalism": 75
    },
    "score_details": {
      "current_total": 64,
      "suggestion": "您的项目影响力维度得分较低，补充具体的量化指标可大幅提升匹配度。"
    },
    "interview": {
      "question": "你在提到‘优化了搜索算法’时，具体的查询响应时间从多少降低到了多少？"
    }
  }
}

```

* **Response (状态：已完成 - COMPLETED):**

```json
{
  "code": 200,
  "data": {
    "status": "COMPLETED",
    "next_action": "COMPLETED",
    "radar_data": {
      "matching": 92, "tech_stack": 88, "impact": 90, "structure": 95, "professionalism": 92
    },
    "optimized_content": "### 核心项目经历\n- **主导**搜索算法重构，通过引入向量索引将响应时间从 **500ms** 降至 **80ms**...",
    "edit_summary": "已强化技术栈描述，补充了量化成果，并修正了 3 处表述不专业的弱动词。"
  }
}

```

---

### 2.3 提交补充回答 (Submit Answer)

将用户的回答存入 Redis，触发 Agent 重新进行诊断。

* **Endpoint:** `POST /api/v1/resume/answer`
* **Content-Type:** `application/json`

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `thread_id` | String | 是 | 初始化时返回的任务 ID |
| `answer` | String | 是 | 用户对 AI 问题的补充回答内容 |

* **Response:**

```json
{
  "code": 200,
  "message": "信息提交成功，正在重新评估并生成最终方案。"
}

```

---

### 2.4 下载优化后的简历 (Download)

在任务完成后，将最终文本转换为格式化的文件。

* **Endpoint:** `GET /api/v1/resume/download/{thread_id}`
* **Query Params:** `format=pdf|docx` (默认 pdf)
* **状态:** ✅ 已实现

**功能说明：**
- 支持PDF和Word两种格式下载
- PDF使用 `reportlab` 生成，支持Markdown格式转换、中文字体、样式定制
- Word使用 `python-docx` 生成，支持Markdown格式转换、列表、标题、加粗等
- 自动处理Markdown格式（标题、段落、列表、加粗等）

**Response:**
* 成功：返回二进制文件流
  - PDF: `application/pdf`
  - Word: `application/vnd.openxmlformats-officedocument.wordprocessingml.document`
* 失败：
  - `400 Bad Request`: 不支持的 `format`（仅支持 `pdf`、`docx`）
  - `404 Not Found`: 任务不存在、简历尚未准备就绪或优化内容为空
  - `500 Internal Server Error`: 文件生成失败

**实现细节：**
- 文件生成服务：`app/services/file_generator.py`
- 支持格式：PDF (`.pdf`), Word (`.docx`)
- 文件名格式：`优化后的简历_{thread_id}.{format}`

---

### 2.5 确认用户画像 (Confirm Profile)

当状态为 `PROFILE_CONFIRMING` 时，前端展示画像并调用本接口确认后，工作流继续（进入追问或润色）。

* **Endpoint:** `POST /api/v1/resume/confirm-profile`
* **Content-Type:** `application/json`

| 参数名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `thread_id` | String | 是 | 任务 ID |
| `user_profile` | Object | 是 | 画像对象，须包含：`experience_level`, `resume_quality`, `data_richness`, `project_experience` |

* **Response (200 OK):**

```json
{
  "code": 200,
  "message": "画像确认成功，正在继续处理...",
  "data": {
    "status": "DIAGNOSING",
    "next_action": "继续工作流"
  }
}
```

* **错误响应：** `400` 缺少 `thread_id` / `user_profile` 或必填字段；`404` 任务不存在；`500` 处理失败。

---

## 3. 后端处理逻辑与存储映射

| 业务步骤 | 后端处理动作 | 数据持久化 (Redis) |
| --- | --- | --- |
| **上传返回** | 校验文件 -> 写待处理状态 -> 立即返回 | 整状态 `status=PENDING`，含 `thread_id`, `jd_content` 等 |
| **后台解析** | `FileParser`（PyMuPDF / pdfplumber / python-docx）解析 -> 提取纯文本 | 整状态更新：`resume_raw`，`status=DIAGNOSING`；解析失败则 `status=ERROR`，`error_info` |
| **诊断 Agent** | 调用 LLM 评分 -> 生成雷达图与缺口 | `radar_data`, `total_score`, `critical_gaps`；可能进入 `PROFILE_CONFIRMING` 或 `INTERVIEWING` |
| **采访 Agent** | 生成追问 -> 挂起等待用户 | `current_question`, `interview_history` |
| **用户回答/确认画像** | 接收 Answer 或 confirm-profile -> 更新状态 | `user_answers` / `user_profile`，`user_profile_confirmed`；触发工作流继续 |
| **润色 Agent** | 拼接全量上下文 -> 生成 Markdown | `optimized_content`, `edit_summary`, `status=COMPLETED` |

状态整体以 JSON 存于 Redis（`app/services/redis_service.py`），TTL 由配置 `STATE_TTL` 决定（默认 24 小时）。

---

## 4. 异常处理协议

* **400 Bad Request:** 文件格式不支持、文件过大、必填参数缺失（如 `thread_id`/`answer`）、或 `user_profile` 缺少必填字段。
* **404 Not Found:** `thread_id` 在 Redis 中不存在或已过期（默认 TTL 24h）；或下载时任务未完成/优化内容为空。
* **500 Internal Server Error:** 保存状态失败、工作流异常、文件生成失败等。

* **说明：** 当前未实现 `user_id` 鉴权，故无 401。解析失败时不上抛 400，而是将任务状态置为 `ERROR` 并写入 `error_info`（type、message、detail、solution），前端通过轮询状态获取。
* **其他接口：** 根路径 `GET /` 返回应用名与版本；`GET /health` 返回健康状态，用于探活。
