# 后端架构文档补充：Agent 通信与数据流转协议

## 1. 通信模式：共享状态机 (Shared State Machine)

各 Agent（诊断、用户画像、采访、润色）之间**不进行点对点通信**，而是通过修改和读取一个持久化在 **Redis** 中的**统一状态对象 (State Object)** 来完成接力。

### 1.1 核心通信介质 (The State)

所有 Agent 共享名为 `ResumeTaskState` 的数据结构（定义于 `app/models/state.py`）：

```python
class ResumeTaskState(TypedDict, total=False):
    # 基础上下文
    thread_id: str             # 唯一的会话 ID (Redis Key)
    resume_raw: str            # 原始简历文本
    jd_content: str            # 目标岗位描述
    
    # 诊断 Agent 输出
    radar_data: Dict[str, int]  # 五维评分: matching, tech_stack, impact, structure, professionalism
    total_score: int           # 当前匹配总分
    critical_gaps: List[Dict[str, str]]  # 缺口列表 [{"dimension", "reason", "interview_question"}]
    
    # 采访 Agent 积累
    user_answers: List[str]     # 收集到的用户补充细节
    current_question: Optional[str]  # 当前待回答的问题
    interview_history: List[Dict]    # 历史对话 [{"question", "answer", "iteration", "timestamp"}]
    
    # 岗位信息
    job_category: Optional[str]  # 岗位类型: "技术" | "翻译" | "销售" | "市场" | "设计" | "产品" | "运营" | "其他"
    
    # 用户画像
    user_profile: Optional[Dict]      # 用户画像数据
    user_profile_confirmed: Optional[bool]  # 用户画像是否已确认
    
    # 控制流
    iteration_count: int        # 采访轮次计数 (防止无限循环)
    status: str                 # 流程状态: PENDING | DIAGNOSING | PROFILE_CONFIRMING | INTERVIEWING | POLISHING | COMPLETED | ERROR
    
    # 最终输出
    optimized_content: Optional[str]
    edit_summary: Optional[str]
    
    # 错误信息 (status=ERROR 时)
    error_info: Optional[Dict]  # {"type", "message", "detail", "solution"}
```

---

## 2. 数据流转路径 (Data Flow Path)

### 工作流图结构

```
[诊断节点] (diagnostic)
    ↓
[用户画像节点] (profile)
    ↓
[画像确认节点] (profile_confirmation)
    ↓ (若未确认则等待 API)
[路由节点] (router)
    ↓
    ├─→ [采访节点] (interview) ─→ END
    │
    └─→ [润色节点] (polishing) ─→ END
```

### 阶段一：诊断 → 用户画像 → 画像确认

* **触发条件：** 诊断完成后自动进入。
* **流转数据：** `radar_data`、`critical_gaps`、`total_score`、`job_category`。
* **通信逻辑：** 诊断 Agent 将五维评分、缺口写入状态。用户画像节点（若启用）分析简历生成 `user_profile`，并设置 `status=PROFILE_CONFIRMING`。若未确认，工作流暂停，等待前端调用 `POST /confirm-profile`。

### 阶段二：画像确认 → 路由 → 采访（若需追问）

* **触发条件：** `user_profile_confirmed=True` 或用户通过 API 确认画像后。
* **流转数据：** `critical_gaps`。
* **通信逻辑：** 路由节点根据 `total_score >= SCORE_THRESHOLD` 或 `iteration_count >= MAX_ITERATIONS` 决定进入润色；否则若有 `critical_gaps` 则进入采访。采访 Agent 将问题写入 `current_question` 和 `interview_history`，设置 `status=INTERVIEWING`。

### 阶段三：采访 → 诊断（反馈循环）

* **触发条件：** 用户通过 `POST /api/v1/resume/answer` 提交补充回答。
* **流转数据：** `user_answers`、`interview_history`。
* **通信逻辑：** API 将回答追加到 `user_answers`，并更新 `interview_history` 中对应条目的 `answer`。**工作流从诊断节点重新开始**，诊断 Agent 基于 `resume_raw + interview_history` 重新评分，更新 `radar_data`、`critical_gaps`。

### 阶段四：路由 → 润色（最终交付）

* **触发条件：** `total_score >= SCORE_THRESHOLD` 或 `iteration_count >= MAX_ITERATIONS`。
* **流转数据：** 全量上下文。
* **通信逻辑：** 润色 Agent 从状态池抓取所有数据，生成 `optimized_content` 和 `edit_summary`，设置 `status=COMPLETED`。

---

## 3. 存储机制 (Storage Strategy)

### 3.1 实时存储：Redis (Checkpointing)

* **角色：** 状态中转站与 Checkpointer。
* **实现：** 使用 Redis 存储序列化后的 `ResumeTaskState`。
* **Key 设计：** `resume:task:{thread_id}`
* **TTL (过期时间)：** 由配置 `STATE_TTL` 控制，默认 24 小时（86400 秒）。

* **优势：**
  * **断点续传：** 用户回答问题时如果掉线，重新连接 `thread_id` 即可从 Redis 恢复状态。
  * **异步解耦：** API 接口层只需向 Redis 更新用户答案或画像确认，工作流会自动检测状态变更并触发下一步逻辑。

### 3.2 持久化存储：PostgreSQL

* **角色：** 预留，用于最终成果库。
* **存储内容：** 计划存储最终生成的 `optimized_content`、雷达图历史快照、用户满意度反馈（当前未实现）。

---

## 4. Agent 通信接口协议 (API Schema)

### 4.1 诊断 Agent 输出示例 (写入 Redis)

```json
{
  "radar_data": {
    "matching": 55,
    "tech_stack": 70,
    "impact": 42,
    "structure": 80,
    "professionalism": 75
  },
  "total_score": 64,
  "critical_gaps": [
    {
      "dimension": "impact",
      "reason": "缺少量化数据",
      "interview_question": "你在提到‘优化了搜索算法’时，具体的查询响应时间从多少降低到了多少？"
    }
  ]
}
```

### 4.2 状态轮询响应示例 (status=INTERVIEWING, next_action=NEED_INFO)

```json
{
  "code": 200,
  "data": {
    "status": "INTERVIEWING",
    "next_action": "NEED_INFO",
    "radar_data": {
      "matching": 55,
      "tech_stack": 70,
      "impact": 42,
      "structure": 80,
      "professionalism": 75
    },
    "score_details": {
      "current_total": 64,
      "suggestion": "您的简历还有优化空间，补充详细信息可提升匹配度。"
    },
    "interview": {
      "question": "你在提到‘优化了搜索算法’时，具体的查询响应时间从多少降低到了多少？"
    }
  }
}
```

### 4.3 状态轮询响应示例 (status=PROFILE_CONFIRMING)

```json
{
  "code": 200,
  "data": {
    "status": "PROFILE_CONFIRMING",
    "next_action": "COMPLETED",
    "radar_data": { ... },
    "score_details": { ... },
    "user_profile": {
      "experience_level": "junior",
      "resume_quality": "chronological",
      "data_richness": "poor",
      "project_experience": "moderate"
    }
  }
}
```

前端应根据 `status === "PROFILE_CONFIRMING"` 展示画像确认 UI，并调用 `POST /api/v1/resume/confirm-profile` 提交确认。

### 4.4 错误状态响应示例 (status=ERROR)

```json
{
  "code": 200,
  "data": {
    "status": "ERROR",
    "next_action": "ERROR",
    "error_info": {
      "type": "SCANNED_PDF",
      "message": "无法解析扫描件PDF",
      "detail": "文件为扫描件，无法提取文本...",
      "solution": "请上传可复制的文本型PDF（使用Word另存为PDF，而非扫描图片），或上传DOCX/TXT格式"
    }
  }
}
```

---

## 5. 状态与 next_action 映射

| status | next_action | 前端行为 |
|--------|-------------|----------|
| PENDING | PROCESSING | 显示加载中，继续轮询 |
| DIAGNOSING | COMPLETED | 继续轮询，等待下一状态 |
| PROFILE_CONFIRMING | COMPLETED | 展示用户画像，调用 confirm-profile |
| INTERVIEWING | NEED_INFO | 展示雷达图与追问问题，调用 answer |
| POLISHING | COMPLETED | 继续轮询，等待完成 |
| COMPLETED | COMPLETED | 展示优化结果，提供下载 |
| ERROR | ERROR | 展示 error_info，提示用户 |

---

## 6. 架构优势总结

1. **数据一致性：** 所有 Agent 都以 Redis 中的 `State` 为准，避免了多轮对话中信息丢失的问题。
2. **逻辑解耦：** 增加新的评估维度或节点只需修改对应 Agent 的 Prompt 和 State 定义，不影响其他 Agent。
3. **可观测性：** 后端可以通过监控 Redis 中的 `State` 变化，实时追踪 AI 修改简历的每一个步骤，便于后续调优 Prompt。
4. **用户画像确认：** 在诊断与追问/润色之间插入画像确认环节，可根据用户画像调整策略，提升个性化体验。
