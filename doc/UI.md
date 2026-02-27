# 前端 UI 设计文档

为配合后端 Agent 架构，前端 UI 设计为**沉浸式诊断与实时反馈**的交互系统。

---

## 一、应用阶段 (AppStage)

前端使用 `AppStage` 管理整体流程，与后端 `status` 对应关系如下：

| AppStage | 说明 | 对应后端 status |
|----------|------|-----------------|
| UPLOAD | 上传简历与 JD | - |
| ANALYZING | 诊断中 / 等待轮询 | PENDING, DIAGNOSING |
| PROFILE_CONFIRMING | 等待用户确认画像 | PROFILE_CONFIRMING |
| INTERVIEWING | 展示追问，等待用户回答 | INTERVIEWING |
| COMPLETED | 展示优化结果 | COMPLETED |
| ERROR | 展示错误信息 | ERROR |

---

## 二、阶段与组件

### 1. 上传阶段 (UploadStage)

**入口**：用户首次进入或点击「重新开始」。

**界面布局**：
- 左侧：简历上传区（支持拖拽 PDF/DOCX/TXT，最大 5MB）
- 右侧：目标岗位描述 (JD) 输入框
- 底部：三步走示意图（上传资料 → 智能追问 → 生成简历）、「开始智能诊断」按钮

**交互**：
- 支持拖拽上传、点击选择
- 一键粘贴 URL（招聘链接，需后端支持）、加载示例 JD
- 上传后显示 Loading：「AI 专家正在阅读您的简历...」
- 校验：文件格式（PDF/DOCX/TXT）、大小（5MB）、JD 非空

**API**：`POST /api/v1/resume/optimize`

---

### 2. 诊断与采访阶段 (DiagnosticStage)

**触发**：上传成功后 `stage` 设为 `ANALYZING`，进入本阶段。

**界面布局**：
- **左侧**：五维雷达图
  - 维度：岗位匹配度、技术栈完备度、影响力与量化、逻辑与结构、职业化程度
  - 对应 `radar_data`：`matching`、`tech_stack`、`impact`、`structure`、`professionalism`
  - 下方：维度状态列表（优秀/良好/待补充），总分与建议
- **右侧**：AI 采访窗口
  - 展示当前 AI 问题（`interview.question`）
  - 用户输入回答并提交

**状态与轮询**：
- `PENDING`：显示「正在处理上传的文件...」
- `ANALYZING` / `DIAGNOSING`：显示「AI 专家正在分析您的简历...」
- `PROFILE_CONFIRMING`：调用 `onProfileConfirming`，切换到画像确认阶段
- `INTERVIEWING`：展示 `interview.question`，等待用户提交回答
- `COMPLETED`：调用 `onComplete`，传入雷达图、优化内容、摘要、原始内容
- `ERROR`：调用 `onError`，传入 `error_info`，切换到错误阶段

**轮询**：每 3 秒调用 `GET /api/v1/resume/status/{thread_id}`，`ERROR` 时停止。

**API**：`GET /api/v1/resume/status/{thread_id}`、`POST /api/v1/resume/answer`

---

### 3. 画像确认阶段 (ProfileConfirmationStage)

**触发**：`status === 'PROFILE_CONFIRMING'` 时由 `DiagnosticStage` 的 `onProfileConfirming` 切换。

**界面布局**：
- 标题：「AI 已分析您的简历」
- 四个维度卡片，可编辑：
  - 经验水平：应届生 / 初级 / 中级 / 高级
  - 简历质量：结构清晰 / 流水账式 / 内容零散
  - 数据积累：丰富 / 部分 / 几乎没有
  - 项目经验：丰富 / 部分 / 几乎没有
- 每个维度显示 AI 分析理由（`reasoning`）

**交互**：用户确认或修正后点击「确认并继续」，工作流继续（进入追问或润色）。

**API**：`GET /api/v1/resume/status/{thread_id}`、`POST /api/v1/resume/confirm-profile`

---

### 4. 结果阶段 (ResultStage)

**触发**：`status === 'COMPLETED'` 且 `optimized_content` 存在时。

**界面布局**：
- 顶部：最终评分（五维平均分）
- 优化摘要：`edit_summary`
- 左右对比：原始简历 vs 优化后的简历
- 优化内容使用 Markdown 渲染（ReactMarkdown + remarkGfm）
- 自动高亮关键词（数字、百分比、技术栈等）
- 底部：下载 PDF / 下载 Word 按钮

**验证失败**：若 `edit_summary` 含「验证失败」「可疑数据」等，显示警告，下载按钮禁用。

**API**：`GET /api/v1/resume/download/{thread_id}?format=pdf|docx`

---

### 5. 错误阶段 (ErrorStage)

**触发**：`status === 'ERROR'` 且 `error_info` 存在时。

**界面布局**：
- 根据 `error_info.type` 显示不同图标和文案
- 错误详情：`error_info.detail`
- 解决方案：`error_info.solution`
- 按钮：「重新上传简历」

**错误类型**：`SCANNED_PDF`、`FILE_PASSWORD_PROTECTED`、`EMPTY_FILE`、`FILE_CORRUPTED`、`UNSUPPORTED_FORMAT`、`PARSE_ERROR` 等。

---

## 三、状态管理逻辑（伪代码）

```typescript
// 核心状态
const [stage, setStage] = useState<AppStage>('UPLOAD');
const [threadId, setThreadId] = useState<string | null>(null);
const [radarData, setRadarData] = useState<RadarData | null>(null);
const [optimizedContent, setOptimizedContent] = useState<string | null>(null);
const [originalContent, setOriginalContent] = useState<string | null>(null);
const [editSummary, setEditSummary] = useState<string | null>(null);
const [errorInfo, setErrorInfo] = useState<ErrorInfo | null>(null);

// 轮询逻辑（DiagnosticStage 内）
const pollStatus = async () => {
  const res = await getStatus(threadId);
  const { status, next_action, radar_data, interview, optimized_content, edit_summary, error_info, user_profile } = res.data;

  if (status === 'PROFILE_CONFIRMING') {
    onProfileConfirming();  // 切换到 ProfileConfirmationStage
  } else if (next_action === 'NEED_INFO' && interview?.question) {
    setStatus('INTERVIEWING');
    setCurrentQuestion(interview.question);
  } else if (next_action === 'COMPLETED' && optimized_content) {
    onComplete(radar_data, optimized_content, edit_summary, resume_raw);
  } else if (status === 'ERROR' && error_info) {
    onError(error_info);
  }
};
```

---

## 四、技术栈

- **框架**：React + TypeScript
- **UI 库**：Ant Design
- **图表**：ECharts（雷达图）
- **Markdown**：react-markdown + remark-gfm
- **HTTP**：Axios

---

## 五、用户体验建议

1. **打字机效果**：AI 追问和润色结果可考虑打字机式流式输出。
2. **进度提示**：诊断阶段可显示「AI 专家诊断进度：2/3 个维度已完成」等，缓解等待焦虑。
3. **空状态**：未上传 JD 时，雷达图可显示灰色轮廓，提示「加入 JD 后可进行精准匹配度评分」。
4. **即时反馈**：用户提交回答后，雷达图分值更新时可配合动画或提示，增强正反馈。

---

## 六、用户流程概览

```
1. 上传简历 + JD
   ↓
2. AI 诊断（轮询状态）
   ↓
3a. 若启用画像且未确认 → 画像确认 → 确认后回到 2
3b. 若需追问 → 展示问题，用户回答 → 回到 2（重新诊断）
   ↓
4. 分数达标或达到最大轮次 → 润色完成
   ↓
5. 展示 Before/After 对比，提供 PDF/Word 下载
```

---

## 七、参考

- API 规格：`doc/api.md`
- 通信协议：`doc/Communication_Protocol.md`
- 工作流：`doc/WORKFLOW_FLOW.md`
