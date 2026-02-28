# 工作流执行流程说明

## 一、工作流图结构

当前工作流采用 LangGraph 实现，**图内仅有 5 个节点**，节点连接关系如下：

```
[诊断节点] (diagnostic)
    ↓
[用户画像节点] (profile)
    ↓
[画像确认节点] (profile_confirmation)
    ↓
    │  （由 router_node 条件边决定下一跳，无单独「路由节点」）
    ├─→ [采访节点] (interview) ─→ [END]
    │
    └─→ [润色节点] (polishing) ─→ [END]
```

**说明**：
- 图内不存在名为 "router" 的节点；从 `profile_confirmation` 出来通过 `add_conditional_edges(..., router_node, ...)` 直接进入 `interview` 或 `polishing`。
- 若用户画像未确认，工作流在 `profile_confirmation` 结束后结束，等待 `POST /confirm-profile` 后由 API 手动执行 `router_node` 及后续节点。
- 采访节点结束后 `interview → END`，图内无「采访 → 诊断」的边；用户提交回答后由 `POST /answer` **重新从头触发工作流**（入口为 diagnostic），因此会回到诊断节点重新评估。

## 二、详细执行流程

### 阶段1：初始诊断与用户画像

1. **入口**：用户提交简历和 JD，触发 `POST /api/v1/resume/optimize` 接口
2. **诊断节点** (`diagnostic_node`)：
   - 识别岗位类型（技术/翻译/销售/市场等）
   - 执行五维评分（Matching, TechStack, Impact, Structure, Professionalism）
   - 识别关键缺口（critical_gaps）
   - 保存状态到 Redis

3. **用户画像节点** (`profile_node`)：
   - 若 `ENABLE_USER_PROFILE=False` 则跳过
   - 若已分析且已确认则跳过
   - 分析简历与 JD，生成 `user_profile`，设置 `user_profile_confirmed=False`、`status=PROFILE_CONFIRMING`
   - 分析失败时使用默认画像并自动确认，避免阻塞

4. **画像确认节点** (`profile_confirmation_node`)：
   - 若 `user_profile_confirmed=True`：直接进入路由节点
   - 若未确认：设置 `status=PROFILE_CONFIRMING`，保存状态，**工作流结束**，等待用户通过 `POST /api/v1/resume/confirm-profile` 确认

### 阶段2：画像确认后的继续（API 触发）

5. **用户确认画像**：
   - 前端在 `status=PROFILE_CONFIRMING` 时展示画像，用户确认后调用 `POST /api/v1/resume/confirm-profile`
   - API 更新 `user_profile`、`user_profile_confirmed=True`，**手动执行** `router_node` → `interview_node` 或 `polishing_node`
   - 代码位置：`backend/app/api/routes.py` 约 446-459 行

### 阶段3：路由与专家采访

6. **路由节点** (`router_node`)：
   - 若 `total_score >= SCORE_THRESHOLD` 或 `iteration_count >= MAX_ITERATIONS` → 进入 **润色节点**
   - 若存在 `critical_gaps` 且 `iteration_count < MAX_ITERATIONS` → 进入 **采访节点**
   - 默认进入润色

7. **采访节点** (`interview_node`)：
   - Interview Agent 生成问题
   - 更新 `current_question`、`interview_history`，设置 `status=INTERVIEWING`
   - 保存状态到 Redis
   - **工作流结束**（`interview → END`）

8. **等待用户回答**：
   - 前端显示问题，用户填写答案
   - 用户提交到 `POST /api/v1/resume/answer`

### 阶段4：重新评估（用户提交回答后）

9. **更新状态**：
   - 将用户回答追加到 `user_answers`
   - 更新 `interview_history` 中对应条目的 `answer`
   - 保存到 Redis

10. **重新触发工作流**：
    - **从诊断节点重新开始**（不是直接进入润色）
    - 代码位置：`backend/app/api/routes.py` 约 381-384 行
    ```python
    from app.workflow.graph import run_workflow_async
    workflow_state = WorkflowState(**state)
    asyncio.create_task(run_workflow_async(workflow_state))
    ```

11. **重新诊断**：
    - 诊断节点基于**更新后的状态**（包含 `interview_history` 中的回答）重新评分
    - 重新识别缺口

12. **路由判断**：
    - 若分数达标 → 进入 **润色节点**
    - 若仍有缺口且未达到最大轮次 → 再次进入 **采访节点**

### 阶段5：最终润色

13. **润色节点** (`polishing_node`)：
    - Polishing Agent 生成优化后的简历内容
    - 保存 `optimized_content`、`edit_summary` 到状态，设置 `status=COMPLETED`
    - **工作流结束**（`polishing → END`）

## 三、关键代码位置

### 工作流图定义
- **文件**：`backend/app/workflow/graph.py`
- **关键点**：
  - 第 31-35 行：`diagnostic → profile → profile_confirmation`
  - 第 38-45 行：`profile_confirmation` 条件边到 `router_node`
  - 第 49 行：`workflow.add_edge("interview", END)`
  - 第 52 行：`workflow.add_edge("polishing", END)`

### 用户回答处理
- **文件**：`backend/app/api/routes.py`
- **关键点**：约 381-384 行，用户提交回答后**重新从诊断节点开始**

### 画像确认处理
- **文件**：`backend/app/api/routes.py`
- **关键点**：约 446-459 行，手动执行 `router_node` 及后续 `interview_node` 或 `polishing_node`

### 路由逻辑
- **文件**：`backend/app/workflow/nodes.py`
- **函数**：`router_node(state: WorkflowState) -> str`
- **判断条件**：
  ```python
  if score >= settings.SCORE_THRESHOLD or iteration >= settings.MAX_ITERATIONS:
      return "polish"
  if state.get("critical_gaps") and iteration < settings.MAX_ITERATIONS:
      return "interview"
  return "polish"
  ```

## 四、流程总结

**专家采访结束后，流程是重新交给诊断节点吗？**

**答案**：**是，重新交给诊断节点**

**流程说明**：
1. 采访节点结束后，工作流直接结束（`interview → END`）
2. 等待用户提交回答
3. 用户提交回答后，通过 `/answer` API 重新触发工作流
4. **重新从诊断节点开始**（不是直接进入润色）
5. 诊断节点基于更新后的状态（包含用户回答）重新评分
6. 路由节点根据新的评分决定：分数达标 → 润色；仍有缺口 → 再次采访

**设计原因**：
- 需要基于用户补充的信息重新评估简历匹配度
- 确保评分准确反映最新状态
- 支持多轮迭代优化（最多 `MAX_ITERATIONS` 轮）

## 五、状态流转示例

```
初始状态：
  iteration_count = 0
  total_score = 60
  critical_gaps = [{"dimension": "impact", "reason": "缺少量化数据", "interview_question": "..."}]

第1轮：
  diagnostic → profile → profile_confirmation → router → interview → END
  生成问题："请补充项目的具体数据..."

（若启用画像且未确认，则 profile_confirmation 后工作流结束，等待 confirm-profile）

用户提交回答后：
  iteration_count 由 Interview Agent 更新
  状态更新：interview_history 包含用户回答

第2轮（重新开始）：
  diagnostic（重新评分，可能 score = 75） → profile（已确认则跳过） → profile_confirmation → router → polishing → END
  或
  diagnostic（仍有缺口） → ... → router → interview → END
```

## 六、配置参数

相关配置在 `backend/app/core/config.py`：

- `SCORE_THRESHOLD`：分数阈值（默认 80），达到此分数进入润色
- `MAX_ITERATIONS`：最大迭代轮次（默认 2），防止无限循环
- `ENABLE_USER_PROFILE`：是否启用用户画像分析（默认 True）
