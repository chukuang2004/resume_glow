# 润色 Agent 设计文档

> 对应代码：`app/agents/polishing/agent.py`、`data_extractor.py`、`data_validator.py`、`content_validator.py`、`structured_data.py`，以及 `app/services/llm_service.py`、`app/core/config.py`。

---

## 一、概述

### 1.1 系统定位

Polishing Agent（润色代理）是简历优化系统的终态产出组件，负责在诊断与采访完成后，将原始简历与用户补充信息整合为一份与目标 JD 高度匹配、结构清晰、量化充分的最终简历内容（Markdown 文本）。其核心职责是**生成可信的优化结果**，同时**严格避免编造数据**。

### 1.2 核心目标

1. **JD 匹配**：生成与目标岗位高度匹配的简历内容，突出相关技能与成果
2. **结构清晰**：输出规范的 Markdown 格式（标题、列表、加粗等），便于 PDF/Word 下载
3. **量化充分**：在允许范围内强化量化描述，提升说服力
4. **防编造**：所有数字、技术栈、项目/公司信息必须有明确来源，不得凭空生成

### 1.3 系统特点

- **严格模式**：通过数据提取 → 数据验证 → 受限生成 → 内容验证四阶段，层层把关数据真实性
- **来源追溯**：每个数据点标注 `source`（resume/answer_1/answer_2 等）与 `confidence`
- **可回退**：验证失败或异常时，可回退到原始简历并给出明确提示
- **可配置**：支持关闭严格模式走旧逻辑，便于调试或追求更大胆的生成效果

---

## 二、系统架构

### 2.1 整体架构

```
Polishing Agent 系统架构
├── PolishingAgent (核心控制器)
│   ├── 工作流程编排
│   ├── 严格模式/旧版分支
│   └── 结果落盘与异常处理
├── DataExtractor (数据提取器)
│   ├── LLM 结构化提取
│   ├── JSON 解析与类型映射
│   └── 缺失数据识别
├── DataValidator (数据验证器)
│   ├── 量化指标回查
│   ├── 技术栈同义词验证
│   └── 项目/公司名称验证
├── ContentValidator (内容验证器)
│   ├── 生成内容数字校验
│   ├── 技术栈反向比对
│   └── 可疑项标记
└── StructuredResumeData (结构化数据模型)
    ├── ProjectData / WorkExperienceData
    ├── SkillData / MetricData / AchievementData
    └── MissingData
```

### 2.2 模块职责

| 模块 | 职责 | 关键功能 |
|------|------|---------|
| **PolishingAgent** | 核心控制器 | 编排四阶段流程，处理严格/旧版分支，结果落盘与异常回退 |
| **DataExtractor** | 数据提取 | 从简历与回答中提取结构化数据，标注来源与置信度 |
| **DataValidator** | 数据验证 | 回查指标/技术栈/名称，降权或移除无法验证的数据 |
| **ContentValidator** | 内容验证 | 对 LLM 生成结果做数字/技术栈反向比对，标记可疑项 |
| **StructuredResumeData** | 数据模型 | 定义项目、工作经历、技能、指标、缺失数据等结构 |

---

## 三、核心功能模块

### 3.1 数据提取（DataExtractor）

#### 3.1.1 设计理念

将非结构化的简历文本与用户回答，通过 LLM 抽取为强类型结构化数据，便于后续验证与受限生成。**只提取源文本中明确存在的信息**，并记录 `source`、`source_text`、`confidence`。

#### 3.1.2 输入输出

| 输入 | 说明 |
|------|------|
| `resume_text` | 原始简历文本（解析后的纯文本） |
| `interview_history` | 采访历史，含多轮 question/answer |
| `jd_content` | 目标 JD（用于识别相关数据） |

| 输出 | 说明 |
|------|------|
| `StructuredResumeData` | 项目、工作经历、技能、成就、指标、缺失数据 |

#### 3.1.3 提取类型

| type | 说明 | 主要字段 |
|------|------|---------|
| project | 项目经历 | name, company, time_period, description, tech_stack, metrics |
| work_experience | 工作经历 | company, position, time_period, description, tech_stack, metrics |
| skill | 技能 | name, level |
| achievement | 成就 | title, description, metrics |
| metric | 量化指标 | value, description, context |

### 3.2 数据验证（DataValidator）

#### 3.2.1 设计理念

对提取出的数据做**回查**：数字、技术栈、名称是否在对应 source 的源文本中出现。无法验证的降权或移除，减少 LLM 生成时“编造”的输入基础。

#### 3.2.2 验证规则

| 验证项 | 规则 | 处理方式 |
|--------|------|---------|
| 量化指标 | 数字是否在 source 文本中出现 | 找不到 → confidence=LOW；有上下文但数字不匹配 → MEDIUM |
| 技术栈 | 是否在 source 文本或同义词中出现 | 找不到 → 从 projects/work_experiences 中移除 |
| 项目/公司名 | 是否在 source 文本中出现 | 找不到 → confidence=LOW |

### 3.3 内容验证（ContentValidator）

#### 3.3.1 设计理念

对 LLM 生成结果做**反向比对**：生成内容中的数字、技术栈是否都来自已验证的 `StructuredResumeData`。发现“凭空出现”的标记为可疑，供结果落盘时决定是否附加警告。

#### 3.3.2 验证规则

| 验证项 | 规则 | 可疑标记 |
|--------|------|---------|
| 数字 | 是否在合法集合（metrics、time_period、源文本日期等）中 | `可疑数字: {num}` |
| 技术栈 | 是否在 get_all_tech_stack + 同义词中 | `可疑技术栈: {tech}` |
| 名称 | 预留，当前返回空 | - |

---

## 四、工作流程

### 4.1 完整流程

```
1. 接收状态 (ResumeTaskState)
   ├─ thread_id, resume_raw, jd_content
   ├─ interview_history
   └─ user_profile (可选)
   ↓
2. 严格模式判断
   ├─ POLISHING_ENABLE_STRICT_MODE=False → _run_legacy() 旧逻辑
   └─ True → 继续
   ↓
3. 阶段1：数据提取 (DataExtractor)
   ├─ 构建提取 Prompt
   ├─ 调用 LLM 输出 JSON
   └─ 解析为 StructuredResumeData
   ↓
4. 阶段2：数据验证 (DataValidator)
   ├─ 验证量化指标
   ├─ 验证技术栈（移除未验证项）
   └─ 验证项目/公司名称
   ↓
5. 阶段3：受限内容生成 (_generate_content)
   ├─ 序列化 structured_data
   ├─ 构建 missing_data、user_profile_summary
   ├─ 调用 POLISHING_SYSTEM_PROMPT + 用户 Prompt
   └─ LLM 返回 optimized_content、edit_summary
   ↓
6. 阶段4：内容验证 (ContentValidator)
   ├─ 数字/技术栈反向比对
   └─ 返回 (is_valid, suspicious_items)
   ↓
7. 结果落盘
   ├─ 正常 → state["optimized_content"] = optimized_content
   ├─ 可疑 → 保留内容 + 在 edit_summary 中附加警告
   └─ 异常 → 回退 resume_raw + 错误提示
   ↓
8. state["status"] = "COMPLETED"
```

### 4.2 场景化工作流

#### 场景1：无采访数据，直接润色

```
输入：
- resume_raw: "2023-2024 某公司 后端开发，负责搜索模块..."
- interview_history: []
- jd_content: "要求 Java、Spring、MySQL..."

流程：
1. DataExtractor：仅从 resume_raw 提取，source 均为 "resume"
2. DataValidator：回查简历文本，清洗无效技术栈/指标
3. 生成：基于验证后数据 + JD 生成优化内容
4. ContentValidator：检查生成内容中的数字/技术栈
5. 输出：optimized_content + edit_summary
```

#### 场景2：有大量补充回答

```
输入：
- resume_raw: "优化了搜索算法..."
- interview_history: [
    {"question": "具体优化了多少？", "answer": "响应时间从 500ms 降到 80ms"}
  ]
- jd_content: "要求性能优化经验..."

流程：
1. DataExtractor：从 resume + answer 提取，source 含 "resume"、"answer_1"
2. DataValidator：在 resume 与 answer_1 文本中回查 "500"、"80" 等数字
3. 生成：可引用 answer 中的量化数据
4. ContentValidator：合法数字集合包含 500、80
5. 输出：optimized_content 中可安全使用这些数字
```

#### 场景3：内容验证发现可疑数据

```
输入：
- 生成内容中出现 "Redis" 但 structured_data 中无此技术栈
- ContentValidator 返回 is_valid=False, suspicious_items=["可疑技术栈: Redis"]

流程：
1. 仍保留 optimized_content（不丢弃生成结果）
2. 根据 POLISHING_FALLBACK_ON_VALIDATION_FAIL：
   - True：edit_summary = "⚠️ 内容验证失败，发现可疑数据: 可疑技术栈: Redis。请仔细核实。"
   - False：在原有 edit_summary 后附加警告段落
3. state["status"] = "COMPLETED"，用户可下载并自行核查
```

#### 场景4：异常回退

```
输入：
- 任一阶段抛出异常（如 LLM 调用失败、JSON 解析失败）

流程：
1. run() 的 except 捕获
2. optimized_content = resume_raw
3. edit_summary = "润色过程中出现错误: {异常信息}。已回退到原始简历。"
4. state["status"] = "COMPLETED"
5. 用户仍可下载原始简历
```

---

## 五、状态字段与交互

### 5.1 润色阶段使用的状态字段

| 字段 | 类型 | 来源 | 用途 |
|------|------|------|------|
| `thread_id` | str | 工作流 | 日志与追踪 |
| `resume_raw` | str | 文件解析 | 数据提取主输入 |
| `jd_content` | str | 用户上传 | 数据提取参考、生成时 JD 匹配 |
| `interview_history` | List[Dict] | Interview Agent | 数据提取补充来源 |
| `user_profile` | Dict | Profile Analyzer | 润色策略参考（可选） |

### 5.2 润色阶段写回的状态字段

| 字段 | 类型 | 用途 |
|------|------|------|
| `optimized_content` | str | 最终 Markdown 简历正文，供前端展示与下载 |
| `edit_summary` | str | 修改摘要或风险提示 |
| `status` | str | 设为 `"COMPLETED"`，表示任务结束 |

### 5.3 与其他模块的交互

| 上游模块 | 依赖字段 | 说明 |
|----------|----------|------|
| Diagnostic Agent | radar_data, total_score, critical_gaps | 间接影响：决定是否进入采访，采访完成才到润色 |
| Interview Agent | interview_history | 直接依赖：补充回答作为数据提取来源 |
| Profile Analyzer | user_profile | 可选依赖：用于润色风格与深度控制 |

| 下游模块 | 消费字段 | 说明 |
|----------|----------|------|
| 前端 ResultStage | optimized_content, edit_summary | 展示优化结果与摘要 |
| 下载接口 | optimized_content | 生成 PDF/Word 文件 |

---

## 六、异常处理与监控

### 6.1 异常类型与处理

| 异常类型 | 发生阶段 | 处理方式 |
|----------|----------|----------|
| LLM 调用失败 | DataExtractor / _generate_content | 捕获后回退：optimized_content=resume_raw，edit_summary=错误提示 |
| JSON 解析失败 | DataExtractor._parse_extracted_data | 返回空 StructuredResumeData，后续生成可能内容较少 |
| 内容验证失败 | ContentValidator | 保留生成内容，在 edit_summary 中附加可疑数据警告 |

### 6.2 日志关键点

| 日志标识 | 说明 |
|----------|------|
| `[润色Agent] 开始润色` | 入口 |
| `[润色Agent] 阶段1/2/3/4` | 各阶段开始 |
| `[数据提取] 提取完成` | 提取的项目/工作经历/技能/指标数量 |
| `[数据验证] 验证完成` | 数据验证结束 |
| `[内容验证] 发现 N 个可疑数据` | 内容验证失败时的可疑项列表 |
| `[润色Agent] 润色完成` | 正常结束 |
| `[润色Agent] 润色失败` | 异常捕获 |

### 6.3 监控建议

- **成功率**：status=COMPLETED 且 edit_summary 中无“回退”“错误”的比例
- **验证失败率**：ContentValidator 返回 is_valid=False 的比例
- **异常率**：run() 进入 except 的比例
- **耗时**：各阶段耗时，便于定位瓶颈（DataExtractor、_generate_content 通常最慢）

---

## 七、配置与扩展点

### 7.1 配置项（`app/core/config.py`）

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `POLISHING_ENABLE_STRICT_MODE` | True | 是否启用严格模式，False 时走旧逻辑 |
| `POLISHING_REQUIRE_DATA_SOURCE` | True | 是否要求数据来源标注（当前依赖 Prompt 约束） |
| `POLISHING_FALLBACK_ON_VALIDATION_FAIL` | True | 验证失败或异常时是否回退到原始简历 |
| `LLM_SEED` | 42 | 润色阶段使用的随机种子，保证输出可复现 |
| `LLM_MODEL` / `LLM_TEMPERATURE` | - | 润色阶段温度固定 0.3 |

### 7.2 可扩展方向

- **更丰富的结构化 schema**：已预留 EDUCATION、CERTIFICATION 类型
- **更精细的内容验证**：项目名/公司名/时间线一致性检查
- **生成风格多样化**：利用 user_profile 控制段落长度、术语密度
- **多轮修订**：ContentValidator 失败时自动触发二次生成并修正可疑项

---

## 八、示例

### 8.1 结构化数据示例（DataExtractor 输出）

```json
{
  "projects": [
    {
      "name": "搜索系统优化",
      "company": "某科技公司",
      "time_period": "2023.01-2023.05",
      "description": "负责搜索模块性能优化",
      "tech_stack": ["Java", "Spring", "Elasticsearch"],
      "metrics": [
        {"value": "80ms", "description": "响应时间", "source": "answer_1"}
      ],
      "source": "resume"
    }
  ],
  "work_experiences": [...],
  "missing_data": [
    {"category": "量化数据", "description": "缺少用户规模", "suggested_placeholder": "显著提升"}
  ]
}
```

### 8.2 生成内容示例（optimized_content）

```markdown
### 工作经历

**某科技公司** | 后端开发
*2023.01 - 2023.05*

- **负责**搜索系统性能优化，通过引入 Elasticsearch 将响应时间从 **500ms** 降至 **80ms** [来源: answer_1]
- **参与**技术选型与架构设计，使用 Java、Spring 等技术栈保障系统稳定性 [来源: resume]
```

### 8.3 验证失败时的 edit_summary 示例

```
⚠️ 内容验证失败，发现可疑数据: 可疑技术栈: Redis, 可疑数字: 99。生成的简历内容已展示，但请仔细核实可疑数据。建议补充更多信息后重试。
```

---

## 九、总结

当前润色 Agent 实现的是一条 **“结构化 + 验证 + 受限生成 + 二次校验”** 的严格链路：

- 上游提供的所有信息都会先被**抽取成结构化数据并清洗**；
- LLM 生成阶段则被限制在这个“经过验证的数据子集”范围内；
- 生成后再做一次**数字 / 技术栈**的反向对比，尽量抓出“凭空出现”的数据；
- 在任何失败分支上，都会给用户一个「可解释的结果」（生成稿 + 风险提示 或 原始简历 + 错误说明），避免空返回。

这套设计的核心 trade-off 是：**牺牲一定创作自由，换取更可控、更可信的输出**，同时通过配置保留了“宽松模式”（旧逻辑）的能力。
