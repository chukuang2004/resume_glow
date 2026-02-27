# Interview Agent 专家采访系统设计文档

> **文档与代码同步**：已根据 `app/agents/interview/`、`app/agents/context/`、`app/services/job_category_service.py`、`app/core/config.py` 等核对更新。

## 一、概述

### 1.1 系统定位

Interview Agent（专家采访代理）是简历优化系统的核心组件之一，负责通过智能对话的方式挖掘用户的工作经历和技能亮点，帮助用户补充简历中缺失的关键信息，提升简历与目标岗位的匹配度。

### 1.2 核心目标

1. **针对性提问**：根据不同岗位类型生成专业、针对性的问题
2. **智能追问**：基于用户回答进行深入追问，挖掘更多细节
3. **上下文感知**：维护完整的对话历史，避免重复提问
4. **深度挖掘**：通过多轮对话深入挖掘用户的量化成果和关键经验

### 1.3 系统特点

- **多策略引擎**：支持技术、翻译、销售、市场等多种岗位类型的专业提问策略
- **智能追问**：自动分析回答质量，识别追问点，生成针对性追问
- **上下文记忆**：维护短期和长期记忆，支持深度挖掘和上下文感知
- **可扩展性**：易于添加新的岗位类型策略和自定义策略

---

## 二、系统架构

### 2.1 整体架构

```
Interview Agent 系统架构
├── InterviewAgent (核心控制器)
│   ├── 工作流程管理
│   ├── 状态管理
│   └── 组件协调
├── StrategyEngine (策略引擎)
│   ├── 策略注册表
│   ├── 策略选择器
│   └── 策略执行器
├── AnswerAnalyzer (回答分析器)
│   ├── 回答质量评估
│   ├── 追问点识别
│   └── 完整性检查
├── FollowUpGenerator (追问生成器)
│   ├── 追问策略
│   └── 问题生成
├── ContextManager (上下文管理器)
│   ├── 上下文构建
│   ├── 上下文压缩
│   └── 关键洞察提取
└── MemoryStore (记忆存储)
    ├── 短期记忆
    ├── 长期记忆
    └── 记忆检索
```

### 2.2 模块职责

| 模块 | 职责 | 关键功能 |
|------|------|---------|
| **InterviewAgent** | 核心控制器 | 协调各组件，管理工作流程 |
| **StrategyEngine** | 策略引擎 | 根据岗位类型选择提问策略 |
| **AnswerAnalyzer** | 回答分析 | 分析回答质量，识别追问点 |
| **FollowUpGenerator** | 追问生成 | 基于追问点生成针对性追问 |
| **ContextManager** | 上下文管理 | 构建和管理完整上下文 |
| **MemoryStore** | 记忆存储 | 存储和检索关键信息 |

---

## 三、核心功能模块

### 3.1 多策略引擎

#### 3.1.1 设计理念

不同岗位类型需要不同的提问策略。例如：
- **技术岗位**：关注技术栈、系统架构、性能优化、量化指标
- **翻译岗位**：关注专业领域、翻译工具、术语库、翻译速度
- **销售岗位**：关注销售业绩、客户规模、完成率、增长率
- **市场岗位**：关注营销效果、用户增长、转化率、ROI

#### 3.1.2 策略架构

```
策略基类 (InterviewStrategy)
├── get_strategy_name() - 返回策略名称
├── get_target_categories() - 返回适用岗位类型
├── generate_question(state, critical_gaps, history_summary, user_profile) - 生成问题
├── get_prompt_template() - 获取 Prompt 模板（可选）
└── get_example_questions() - 获取示例问题（可选）

具体策略实现
├── TechnicalStrategy - 技术岗位策略
├── TranslationStrategy - 翻译岗位策略
├── SalesStrategy - 销售岗位策略
├── MarketingStrategy - 市场岗位策略
└── DefaultStrategy - 默认策略（通用）
```

#### 3.1.3 策略选择机制

1. 根据 `job_category` 字段选择匹配的策略
2. 如果未识别岗位类型，使用默认策略
3. 如果未找到匹配策略，使用默认策略

#### 3.1.4 策略示例

**技术岗位策略示例问题**：
- "这个系统支撑了多少并发？响应时间优化了多少？"
- "你使用了哪些技术栈？遇到了什么技术难点？"
- "性能优化的具体指标是什么？提升了多少？"

**翻译岗位策略示例问题**：
- "你在法律/金融领域有哪些翻译经验？使用过哪些专业术语库？"
- "请举例说明你处理过的复杂翻译任务，难点在哪里？"
- "你熟悉哪些翻译工具？CAT工具使用经验如何？"

### 3.2 智能追问

#### 3.2.1 工作流程

```
用户提交回答（通过 /answer API 写入 interview_history 最后一条的 answer）
    ↓
回答分析 (AnswerAnalyzer.analyze_answer)
    ├─ 空回答 → 返回 type="detail" 的追问点
    ├─ 调用 LLM 分析完整性、量化数据、具体案例
    └─ 返回 followup_points（含 type、description、priority）
    ↓
若有 followup_points 且 ENABLE_FOLLOWUP
    ↓
追问生成 (FollowUpGenerator.generate_followup)
    ├─ 优先选择 priority="high" 的追问点，否则取第一个
    └─ 返回 {"question", "tips"}，tips 含追问原因
    ↓
若无追问或追问生成失败 → 使用 StrategyEngine 生成新问题（基于 critical_gaps）
```

#### 3.2.2 追问点类型

| 类型 | 说明 | 示例 |
|------|------|------|
| **quantify** | 量化追问 | 缺少具体数字、百分比、指标 |
| **detail** | 细节追问 | 缺少技术细节、实施过程 |
| **impact** | 影响追问 | 缺少业务影响、用户反馈 |
| **example** | 案例追问 | 缺少具体项目、经验、成果 |

#### 3.2.3 追问优先级

- **high**：必须追问，回答明显不完整
- **medium**：建议追问，可以补充更多信息
- **low**：可选追问，已有基本信息

### 3.3 上下文记忆

#### 3.3.1 上下文组成

完整上下文包含：
- **JD内容**：目标岗位描述
- **简历原始内容**：用户原始简历
- **岗位类型**：识别出的岗位类型
- **关键缺口**：诊断出的关键缺口列表
- **历史对话**：完整的对话历史
- **关键洞察**：从历史对话中提取的关键信息

#### 3.3.2 记忆类型

**短期记忆**：
- 存储当前会话的所有对话
- 限制大小：最多保留10轮对话
- 用途：当前问题生成和追问

**长期记忆**：
- 存储从对话中提取的关键信息
- 提取方式：使用LLM从已回答的问题中提取
- 提取间隔：每N轮提取一次（可配置）
- 用途：跨轮次的信息关联和上下文补全

#### 3.3.3 上下文压缩

当上下文过长时，`ContextManager.compress_context` 会自动压缩：
- 历史对话：最多保留 2000 字符（`interview_history`）
- 简历内容：最多保留 1500 字符（`resume_raw`）
- JD 内容：最多保留 1000 字符（`jd_content`）
- 压缩触发条件：`max_context_length = MAX_INTERVIEW_HISTORY_LENGTH * 2`

---

## 四、工作流程

**调用入口**：由 `app/workflow/nodes.py` 的 `interview_node` 调用，当 `router_node` 判断有 `critical_gaps` 且 `iteration < MAX_ITERATIONS` 时进入。

### 4.1 完整流程

```
1. 接收状态 (ResumeTaskState)
   ├─ thread_id, jd_content, resume_raw
   ├─ critical_gaps, job_category
   ├─ interview_history
   └─ user_profile (可选，由策略使用)
   ↓
2. 检查是否有缺口
   ├─ 无缺口 → current_question=None, status=POLISHING，直接进入润色
   └─ 有缺口 → 继续
   ↓
3. 构建完整上下文 (ContextManager.build_context)
   ├─ include_full_history=True（深度挖掘用完整历史）
   └─ 压缩上下文 (compress_context，若总长度超 max_context_length)
   ↓
4. 构建历史对话摘要 (_build_history_summary)
   ├─ 限制条数：MAX_INTERVIEW_HISTORY_ENTRIES（默认 5）
   ├─ 限制字符数：MAX_INTERVIEW_HISTORY_LENGTH（默认 2000）
   └─ 优先保留最近对话
   ↓
5. 检索相关记忆 (MemoryStore.get_relevant_memory)
   ├─ 从长期记忆中检索（关键词匹配）
   └─ 若有相关记忆，追加到 history_summary 的 [关键记忆] 部分
   ↓
6. 检查是否有已回答的问题
   ├─ 有回答 → AnswerAnalyzer.analyze_answer → 若有追问点且 ENABLE_FOLLOWUP
   │   → FollowUpGenerator.generate_followup
   └─ 无追问或未启用 → StrategyEngine.generate_question（基于 critical_gaps）
   ↓
7. 更新状态
   ├─ 记录问题到 interview_history（question, answer=None, iteration, timestamp）
   ├─ MemoryStore.store_conversation
   └─ 每 MEMORY_EXTRACTION_INTERVAL 轮提取关键信息到长期记忆
   ↓
8. 返回更新后的状态
```

### 4.2 问题生成流程

#### 场景1：首次提问（无历史对话）

```
输入：
- critical_gaps: [{"dimension": "impact", "reason": "...", "interview_question": "..."}]
- job_category: "技术"
- interview_history: []

流程：
1. 选择策略：TechnicalStrategy
2. 构建Prompt（包含JD、简历、缺口）
3. 调用LLM生成问题
4. 记录到历史对话
5. 返回问题
```

#### 场景2：追问（有已回答的问题）

```
输入：
- interview_history: [{"question": "...", "answer": "我在XX公司..."}]
- job_category: "技术"

流程：
1. 分析回答：识别追问点（缺少量化数据）
2. 生成追问：基于追问点生成针对性问题
3. 记录到历史对话
4. 返回追问
```

#### 场景3：新问题（回答完整，无追问点）

```
输入：
- interview_history: [{"question": "...", "answer": "我负责的系统支撑了10万并发，响应时间优化了50%"}]
- critical_gaps: [{"dimension": "tech_stack", ...}]

流程：
1. 分析回答：回答完整，无追问点
2. 生成新问题：基于下一个critical_gap生成问题
3. 记录到历史对话
4. 返回新问题
```

---

## 五、数据模型

### 5.1 状态模型

**ResumeTaskState**（采访相关字段，定义见 `app/models/state.py`）：

```python
{
    "thread_id": str,
    "resume_raw": str,
    "jd_content": str,
    "job_category": Optional[str],       # 由 job_category_service 在 diagnostic_node 中填充
    "critical_gaps": List[Dict],         # 诊断输出的关键缺口
    "interview_history": List[Dict],
    "current_question": Optional[str],
    "iteration_count": int,
    "user_profile": Optional[Dict],      # 用户画像（若启用），策略生成时使用
    "status": str                        # INTERVIEWING | POLISHING
}
```

**interview_history** 格式：

```python
[
    {
        "question": "问题内容",
        "answer": "回答内容" 或 None,
        "iteration": 1,
        "timestamp": 1704067200.0
    },
    ...
]
```

### 5.2 追问点模型

```python
{
    "type": "quantify" | "detail" | "impact" | "example",
    "description": "追问点描述",
    "priority": "high" | "medium" | "low"
}
```

### 5.3 上下文模型

```python
{
    "jd_content": str,           # JD内容
    "resume_raw": str,            # 简历原始内容
    "job_category": str,          # 岗位类型
    "critical_gaps": str,         # 关键缺口（字符串格式）
    "interview_history": str,     # 历史对话摘要
    "key_insights": str           # 关键洞察
}
```

---

## 六、配置说明

### 6.1 核心配置项

**文件位置**：`backend/app/core/config.py`

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `MAX_ITERATIONS` | 2 | 最大采访轮次 |
| `MAX_INTERVIEW_HISTORY_ENTRIES` | 5 | 历史对话最大保留条数 |
| `MAX_INTERVIEW_HISTORY_LENGTH` | 2000 | 历史对话最大字符数 |
| `ENABLE_STRATEGY_ENGINE` | True | 是否启用策略引擎（当前未在 Agent 中校验，始终使用策略引擎） |
| `ENABLE_FOLLOWUP` | True | 是否启用智能追问 |
| `ENABLE_CONTEXT_MEMORY` | True | 是否启用上下文记忆 |
| `MAX_CONTEXT_LENGTH` | 5000 | 最大上下文长度（字符数） |
| `MEMORY_EXTRACTION_INTERVAL` | 2 | 关键信息提取间隔（每N轮提取一次） |

### 6.2 配置示例

**`.env` 文件**：

```bash
# 采访配置
MAX_ITERATIONS=3
MAX_INTERVIEW_HISTORY_ENTRIES=10
MAX_INTERVIEW_HISTORY_LENGTH=3000

# 策略引擎
ENABLE_STRATEGY_ENGINE=true

# 智能追问
ENABLE_FOLLOWUP=true

# 上下文记忆
ENABLE_CONTEXT_MEMORY=true
MAX_CONTEXT_LENGTH=6000
MEMORY_EXTRACTION_INTERVAL=2
```

---

## 七、技术实现

### 7.1 文件结构

```
backend/app/agents/
├── interview/                # 采访模块
│   ├── agent.py             # Interview Agent 核心
│   ├── strategies/          # 多策略引擎
│   │   ├── base.py          # 策略基类
│   │   ├── engine.py       # 策略引擎（含 StrategyEngineProxy 延迟初始化）
│   │   ├── technical.py    # 技术岗位策略
│   │   ├── translation.py  # 翻译岗位策略
│   │   ├── sales.py        # 销售岗位策略
│   │   ├── marketing.py    # 市场岗位策略
│   │   └── default.py      # 默认策略
│   └── followup/            # 智能追问
│       ├── analyzer.py     # 回答分析器
│       └── generator.py     # 追问生成器
├── context/                 # 上下文记忆
│   ├── manager.py           # 上下文管理器
│   └── memory.py            # 记忆存储
└── prompts.py               # Prompt 模板（含 INTERVIEW_SYSTEM_PROMPT 等）
```

### 7.2 核心类设计

#### InterviewAgent

```python
class InterviewAgent:
    """采访Agent - 生成追问问题"""
    
    def __init__(self):
        self.answer_analyzer = AnswerAnalyzer()
        self.followup_generator = FollowUpGenerator()
        self.context_manager = ContextManager()
        self.memory_store = MemoryStore()
    
    def run(self, state: ResumeTaskState) -> ResumeTaskState:
        """
        生成采访问题
        
        主要流程：
        1. 检查是否有缺口
        2. 构建完整上下文
        3. 构建历史对话摘要
        4. 检索相关记忆
        5. 检查是否有已回答的问题，尝试生成追问
        6. 如果没有追问，使用策略引擎生成新问题
        7. 更新状态，记录到历史对话
        8. 定期提取关键信息到长期记忆
        """
```

#### StrategyEngine

```python
# 使用 StrategyEngineProxy 延迟初始化，避免模块导入时执行
strategy_engine = StrategyEngineProxy()  # 实际调用 get_strategy_engine()

class StrategyEngine:
    """策略引擎"""
    
    def select_strategy(self, job_category: Optional[str]) -> InterviewStrategy:
        """根据岗位类型选择策略"""
    
    def generate_question(
        self,
        state: ResumeTaskState,
        critical_gaps: List[Dict[str, str]],
        history_summary: str
    ) -> Dict[str, str]:
        """使用选中的策略生成问题，内部从 state 获取 user_profile 并传入策略"""
```

#### AnswerAnalyzer

```python
class AnswerAnalyzer:
    """回答分析器"""
    
    def analyze_answer(
        self,
        question: str,
        answer: str,
        jd_content: str,
        resume_raw: str
    ) -> Dict:
        """
        分析用户回答
        
        返回：
        {
            "is_complete": bool,
            "has_quantified_data": bool,
            "has_concrete_examples": bool,
            "followup_points": List[Dict],
            "suggested_followup": str
        }
        """
```

#### FollowUpGenerator

```python
class FollowUpGenerator:
    """追问生成器"""
    
    def generate_followup(
        self,
        original_question: str,
        user_answer: str,
        followup_points: List[Dict],
        jd_content: str,
        history_summary: str
    ) -> Optional[Dict[str, str]]:
        """
        生成追问
        
        返回：
        {
            "question": str,
            "tips": str
        }
        或 None（如果没有合适的追问点）
        """
```

#### ContextManager

```python
class ContextManager:
    """上下文管理器"""
    
    def build_context(
        self,
        state: ResumeTaskState,
        include_full_history: bool = False
    ) -> Dict[str, str]:
        """构建完整上下文"""
    
    def compress_context(self, context: Dict[str, str]) -> Dict[str, str]:
        """压缩上下文（如果过长）"""
```

#### MemoryStore

```python
class MemoryStore:
    """记忆存储（实例级，短期/长期记忆存于内存）"""
    
    def store_conversation(self, question: str, answer: Optional[str], iteration: int):
        """存储对话到短期记忆，超过 10 条自动截断"""
    
    def extract_key_information(self, state: ResumeTaskState) -> Dict[str, str]:
        """从对话历史中提取关键信息到长期记忆（使用 LLM）"""
    
    def get_relevant_memory(self, current_question: str, state: ResumeTaskState) -> str:
        """检索相关记忆（关键词匹配，无问题时返回全部记忆前 3 条）"""
```

---

## 八、Prompt设计

### 8.1 策略Prompt模板

每个策略都有自己的Prompt模板，包含：
- **System Prompt**：定义角色、任务、策略、示例
- **User Prompt**：包含JD、简历、缺口、历史对话、当前上下文

**技术岗位策略示例**：

```python
SYSTEM_PROMPT = """# Role
你是一位资深技术面试官，擅长挖掘候选人的技术能力和项目经验。

# Strategy
1. 关注技术深度：架构设计、性能优化、技术选型
2. 要求量化指标：并发量、响应时间、代码量、性能提升
3. 深入技术细节：算法复杂度、系统设计、技术难点
4. 避免重复：不要重复询问简历中已有的基本信息

# Examples
- 这个系统支撑了多少并发？响应时间优化了多少？
- 你使用了哪些技术栈？遇到了什么技术难点？
- 性能优化的具体指标是什么？提升了多少？
"""

USER_PROMPT_TEMPLATE = """[Target JD]: {jd_content}
[Original Resume]: {resume_raw}
[Missing Gaps]: {critical_gaps}
[Interview History]: {interview_history}
[Current Context]: 这是第 {iteration_count} 轮对话。

你是一位技术面试官，需要挖掘候选人的技术能力和项目经验。

提问策略：
1. 关注技术栈、架构设计、性能优化
2. 要求量化数据：并发量、响应时间、代码量、性能提升百分比
3. 深入技术细节：算法复杂度、系统设计、技术选型
4. 避免重复询问简历中已有的基本信息

输出格式为JSON：
{
  "question": "你的引导话术和具体问题",
  "tips": "补充这些信息能让你的匹配度评分提升 XX 分"
}"""
```

### 8.2 回答分析Prompt

```python
ANALYSIS_SYSTEM_PROMPT = """# Role
你是一位专业的面试官，擅长分析候选人的回答质量。

# Task
分析用户回答，识别：
1. 回答是否完整（是否有遗漏信息）
2. 是否有量化数据（数字、百分比、具体指标）
3. 是否有具体案例（项目、经验、成果）
4. 是否需要深入追问（技术细节、业务理解、成果影响）

# Output Format
输出JSON格式：
{
  "is_complete": bool,
  "has_quantified_data": bool,
  "has_concrete_examples": bool,
  "followup_points": [
    {
      "type": "quantify" | "detail" | "impact" | "example",
      "description": "追问点描述",
      "priority": "high" | "medium" | "low"
    }
  ],
  "suggested_followup": "建议的追问方向"
}"""
```

### 8.3 追问生成Prompt

```python
FOLLOWUP_SYSTEM_PROMPT = """# Role
你是一位专业的面试官，擅长基于候选人的回答进行深入追问。

# Task
基于用户之前的回答，生成针对性的追问，深入挖掘细节。

# Strategy
1. 量化追问：如果回答缺少数据，追问具体数字、百分比、指标
2. 细节追问：如果回答不够具体，追问技术细节、实施过程、难点
3. 影响追问：如果回答缺少影响描述，追问业务影响、用户反馈、成果价值
4. 案例追问：如果回答缺少案例，追问具体项目、经验、成果

# Output Format
输出JSON格式：
{
  "question": "追问问题",
  "reason": "追问原因（为什么问这个问题）",
  "expected_info": "期望获得的信息"
}"""
```

---

## 九、使用示例

### 9.1 基本使用

```python
from app.agents.interview import InterviewAgent
from app.models.state import create_initial_state

# 创建初始状态
state = create_initial_state(
    thread_id="task_123456",
    resume_raw="简历内容...",
    jd_content="岗位描述..."
)

# 执行诊断（假设已完成）
state["critical_gaps"] = [
    {
        "dimension": "impact",
        "reason": "缺少量化数据",
        "interview_question": "请描述你的项目成果"
    }
]
state["job_category"] = "技术"

# 创建Interview Agent
agent = InterviewAgent()

# 生成问题
state = agent.run(state)

# 获取生成的问题
question = state["current_question"]
print(f"生成的问题: {question}")
```

### 9.2 完整对话流程

```python
# 第1轮：生成第一个问题
state = agent.run(state)
question1 = state["current_question"]
# 输出: "这个系统支撑了多少并发？响应时间优化了多少？"

# 用户回答
state["interview_history"][-1]["answer"] = "我负责的系统支撑了10万并发"

# 第2轮：分析回答，生成追问
state = agent.run(state)
question2 = state["current_question"]
# 输出: "请提供响应时间优化的具体数据，优化前和优化后分别是多少？"

# 用户回答
state["interview_history"][-1]["answer"] = "优化前响应时间是500ms，优化后降到了100ms，提升了80%"

# 第3轮：回答完整，生成新问题（基于下一个critical_gap）
state = agent.run(state)
question3 = state["current_question"]
# 输出: "你使用了哪些技术栈？遇到了什么技术难点？"
```

---

## 十、性能优化

### 10.1 历史对话优化

- **条数限制**：只保留最近N轮对话（默认5轮）
- **字符数限制**：总字符数不超过限制（默认2000字符）
- **优先保留**：优先保留最近的对话

### 10.2 上下文压缩

- **自动压缩**：当上下文超过限制时自动压缩
- **智能截断**：优先保留最重要的信息
- **压缩策略**：历史对话、简历、JD分别设置压缩阈值

### 10.3 记忆管理

- **短期记忆限制**：最多保留10轮对话
- **长期记忆提取**：定期提取，避免频繁调用LLM
- **记忆检索优化**：使用关键词匹配，快速检索相关记忆

---

## 十一、扩展性

### 11.1 添加新策略

```python
from app.agents.interview.strategies.base import InterviewStrategy

class DesignStrategy(InterviewStrategy):
    """设计岗位策略"""
    
    def get_strategy_name(self) -> str:
        return "design"
    
    def get_target_categories(self) -> List[str]:
        return ["设计"]
    
    def get_example_questions(self) -> List[str]:
        return [
            "你的设计作品获得了多少用户反馈？",
            "设计改版后转化率提升了多少？"
        ]
    
    def generate_question(self, state, critical_gaps, history_summary):
        # 实现问题生成逻辑
        pass

# 注册策略
from app.agents.interview.strategies.engine import strategy_engine
strategy_engine.register_strategy(DesignStrategy())
```

### 11.2 自定义Prompt

每个策略都可以自定义Prompt模板：

```python
def get_prompt_template(self) -> str:
    return """[Target JD]: {jd_content}
[Original Resume]: {resume_raw}
[Missing Gaps]: {critical_gaps}
[Interview History]: {interview_history}
[Current Context]: 这是第 {iteration_count} 轮对话。

你的自定义Prompt内容...

输出格式为JSON：
{
  "question": "你的引导话术和具体问题",
  "tips": "补充这些信息能让你的匹配度评分提升 XX 分"
}"""
```

---

## 十二、错误处理

### 12.1 降级机制

- **策略选择失败**：使用默认策略
- **回答分析失败**：使用默认分析结果（回答完整，无追问点）
- **追问生成失败**：生成新问题（基于critical_gaps）
- **问题生成失败**：使用缺口的默认问题

### 12.2 异常处理

所有关键操作都包含异常处理：
- LLM调用失败：记录错误日志，使用降级方案
- 状态更新失败：记录错误日志，返回当前状态
- 记忆提取失败：记录错误日志，跳过本次提取

---

## 十三、日志记录

### 13.1 日志级别

- **INFO**：关键流程节点（问题生成、追问生成、策略选择）
- **DEBUG**：详细信息（上下文构建、记忆检索、历史摘要）
- **WARNING**：异常情况（策略未匹配、回答为空）
- **ERROR**：错误信息（LLM调用失败、状态更新失败）

### 13.2 日志格式

```
[模块名] 操作描述: 关键信息
```

示例：
```
[采访Agent] 开始生成采访问题: task_123456
[策略引擎] 选择策略: technical, 岗位类型: 技术
[智能追问] 检测到已回答的问题，尝试生成追问
[回答分析] 分析完成: 完整度=False, 量化数据=False, 追问点数=2
[上下文记忆] 提取了 3 条关键信息到长期记忆
```

---

## 十四、最佳实践

### 14.1 策略设计

1. **明确岗位特点**：深入了解目标岗位的核心要求
2. **提供示例问题**：在System Prompt中提供3-5个示例问题
3. **强调量化数据**：要求策略关注量化指标
4. **避免重复**：明确要求不要重复询问简历中已有的信息

### 14.2 Prompt优化

1. **结构化输出**：使用JSON格式，便于解析
2. **明确要求**：在Prompt中明确说明期望的输出格式
3. **提供上下文**：包含JD、简历、历史对话等完整上下文
4. **温度设置**：策略生成使用0.7，分析使用0.3

### 14.3 性能优化

1. **限制历史长度**：避免Prompt过长导致成本增加
2. **压缩上下文**：自动压缩过长的上下文
3. **缓存记忆**：定期提取关键信息，避免重复分析
4. **异步处理**：关键信息提取可以异步进行

---

## 十五、总结

### 15.1 核心优势

1. **多策略支持**：针对不同岗位类型提供专业提问策略
2. **智能追问**：自动分析回答质量，生成针对性追问
3. **上下文感知**：维护完整上下文，避免重复提问
4. **深度挖掘**：通过多轮对话深入挖掘用户经历

### 15.2 技术特点

- **模块化设计**：各功能模块独立，易于维护和扩展
- **可配置性**：所有关键参数都可通过配置调整
- **降级机制**：完善的错误处理和降级方案
- **日志完善**：详细的日志记录，便于调试和监控

### 15.3 未来优化方向

1. **语义相似度**：使用向量数据库优化记忆检索
2. **策略学习**：根据用户反馈优化策略效果
3. **多语言支持**：支持英文等其他语言的提问
4. **个性化定制**：允许用户自定义提问风格

---

## 附录

### A. 岗位类型列表

岗位类型由 `app/services/job_category_service.py` 识别，`VALID_CATEGORIES` 定义：
- 技术、翻译、销售、市场、设计、产品、运营、其他

识别流程：先 `identify_job_category_by_keywords`（关键词匹配），失败则 `identify_job_category`（LLM）。识别在 `diagnostic_node` 中执行，结果写入 `state["job_category"]`。

### B. 追问点类型

- **quantify**：量化追问（缺少数字、百分比、指标）
- **detail**：细节追问（缺少技术细节、实施过程）
- **impact**：影响追问（缺少业务影响、用户反馈）
- **example**：案例追问（缺少具体项目、经验、成果）

### C. 配置项参考

详见 `backend/app/core/config.py`。岗位识别使用 `LLM_SEED` 保证相同 JD 识别出相同岗位类型；回答分析、追问生成、记忆提取均使用 `LLM_SEED` 以提升可复现性。
