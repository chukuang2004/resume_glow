"""数据提取模块"""
import re
import json
from typing import List, Dict, Any, Optional
from app.services.llm_service import llm_service
from app.core.config import settings
from app.core.logger import logger
from app.agents.polishing.structured_data import (
    StructuredResumeData,
    ProjectData,
    WorkExperienceData,
    SkillData,
    AchievementData,
    MetricData,
    MissingData,
    DataType,
    ConfidenceLevel
)


DATA_EXTRACTION_SYSTEM_PROMPT = """# Role
你是一位专业的数据提取专家，擅长从简历文本和用户回答中提取结构化数据。

# Task
从提供的文本中提取以下信息：
1. 项目经历：项目名称、公司、时间、描述、技术栈、量化指标
2. 工作经历：公司、职位、时间、描述、技术栈、量化指标
3. 技能：技能名称、熟练程度
4. 成就：成就标题、描述、量化指标
5. 量化指标：数字、百分比、指标值及其上下文

# Rules
1. **严格基于源文本**：只能提取文本中明确存在的信息
2. **标注来源**：每个数据点必须标注来源（"resume"或"answer_1"、"answer_2"等）
3. **保留上下文**：提取数据时保留原始文本片段作为上下文
4. **识别缺失**：如果发现应该存在但缺失的数据，记录到missing_data中

# Output Format
输出JSON格式：
{
  "extracted_data": [
    {
      "type": "project" | "work_experience" | "skill" | "achievement" | "metric",
      "content": {
        // 根据type不同，content结构不同
        // project: {name, company, time_period, description, tech_stack, metrics, responsibilities}
        // work_experience: {company, position, time_period, description, tech_stack, metrics, responsibilities}
        // skill: {name, level}
        // achievement: {title, description, metrics}
        // metric: {value, description, context}
      },
      "source": "resume" | "answer_1" | "answer_2" | ...,
      "source_text": "原始文本片段",
      "confidence": "high" | "medium" | "low"
    }
  ],
  "missing_data": [
    {
      "category": "量化数据" | "技术栈" | "项目成果" | "工作职责",
      "description": "缺失的数据描述",
      "suggested_placeholder": "建议的占位表述（如'显著提升'、'大幅优化'）"
    }
  ]
}
"""


class DataExtractor:
    """数据提取器"""
    
    def __init__(self):
        self.tech_synonyms = self._load_tech_synonyms()
    
    def _load_tech_synonyms(self) -> Dict[str, List[str]]:
        """加载技术栈同义词库"""
        # 常见技术栈同义词映射
        return {
            "Java": ["Java", "Java开发", "Java编程", "Java技术"],
            "Python": ["Python", "Python开发", "Python编程"],
            "JavaScript": ["JavaScript", "JS", "前端开发"],
            "React": ["React", "React.js", "React框架"],
            "Spring": ["Spring", "Spring Boot", "Spring框架"],
            "MySQL": ["MySQL", "mysql", "数据库"],
            "Redis": ["Redis", "redis", "缓存"],
        }
    
    def extract(
        self,
        resume_text: str,
        interview_history: List[Dict[str, Any]],
        jd_content: str = ""
    ) -> StructuredResumeData:
        """
        提取结构化数据
        
        Args:
            resume_text: 原始简历文本
            interview_history: 历史对话记录
            jd_content: 目标岗位JD（用于识别相关数据）
            
        Returns:
            StructuredResumeData: 结构化数据
        """
        logger.info("[数据提取] 开始提取数据")
        
        # 构建用户回答文本
        answer_texts = []
        for i, entry in enumerate(interview_history):
            if entry.get("answer"):
                answer_texts.append(f"回答 {i+1}:\n{entry['answer']}")
        
        # 构建提取提示词
        user_prompt = f"""请从以下文本中提取结构化数据：

[原始简历]：
{resume_text[:3000]}  # 限制长度避免token过多

[用户补充回答]：
{chr(10).join(answer_texts) if answer_texts else "无补充回答"}

[目标岗位JD]（用于识别相关数据）：
{jd_content[:500]}

请提取所有可用的真实数据，包括：
- 项目经历（名称、公司、时间、描述、技术栈、量化指标）
- 工作经历（公司、职位、时间、描述、技术栈、量化指标）
- 技能（技能名称、熟练程度）
- 成就（标题、描述、量化指标）
- 量化指标（数字、百分比、指标值）

**重要**：
1. 只能提取文本中明确存在的信息
2. 每个数据点必须标注来源（"resume"或"answer_1"、"answer_2"等）
3. 如果发现应该存在但缺失的数据，记录到missing_data中
"""
        
        try:
            # 调用LLM提取数据
            response = llm_service.call_llm_json(
                system_prompt=DATA_EXTRACTION_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.2,  # 低temperature保证提取准确性
                seed=settings.LLM_SEED
            )
            
            # 解析提取的数据
            structured_data = self._parse_extracted_data(
                response,
                resume_text,
                interview_history
            )
            
            logger.info(f"[数据提取] 提取完成: "
                       f"项目={len(structured_data.projects)}, "
                       f"工作经历={len(structured_data.work_experiences)}, "
                       f"技能={len(structured_data.skills)}, "
                       f"指标={len(structured_data.get_all_metrics())}")
            
            return structured_data
            
        except Exception as e:
            logger.error(f"[数据提取] 提取失败: {str(e)}")
            # 返回空的结构化数据
            return StructuredResumeData()
    
    def _parse_extracted_data(
        self,
        response: Dict[str, Any],
        resume_text: str,
        interview_history: List[Dict[str, Any]]
    ) -> StructuredResumeData:
        """解析提取的数据"""
        structured_data = StructuredResumeData()
        
        extracted_items = response.get("extracted_data", [])
        missing_data_list = response.get("missing_data", [])
        
        # 处理提取的数据项
        for item in extracted_items:
            data_type = item.get("type")
            content = item.get("content", {})
            source = item.get("source", "resume")
            source_text = item.get("source_text", "")
            confidence = ConfidenceLevel(item.get("confidence", "medium"))
            
            if data_type == "project":
                project = ProjectData(
                    name=content.get("name", ""),
                    company=content.get("company"),
                    time_period=content.get("time_period"),
                    description=content.get("description", ""),
                    tech_stack=content.get("tech_stack", []),
                    metrics=self._parse_metrics(content.get("metrics", []), source),
                    responsibilities=content.get("responsibilities", []),
                    achievements=content.get("achievements", []),
                    source=source,
                    source_text=source_text,
                    confidence=confidence
                )
                structured_data.projects.append(project)
                
            elif data_type == "work_experience":
                work = WorkExperienceData(
                    company=content.get("company", ""),
                    position=content.get("position", ""),
                    time_period=content.get("time_period"),
                    description=content.get("description", ""),
                    tech_stack=content.get("tech_stack", []),
                    metrics=self._parse_metrics(content.get("metrics", []), source),
                    responsibilities=content.get("responsibilities", []),
                    achievements=content.get("achievements", []),
                    source=source,
                    source_text=source_text,
                    confidence=confidence
                )
                structured_data.work_experiences.append(work)
                
            elif data_type == "skill":
                skill = SkillData(
                    name=content.get("name", ""),
                    level=content.get("level"),
                    context=content.get("context", ""),
                    source=source,
                    source_text=source_text,
                    confidence=confidence
                )
                structured_data.skills.append(skill)
                
            elif data_type == "achievement":
                achievement = AchievementData(
                    title=content.get("title", ""),
                    description=content.get("description", ""),
                    metrics=self._parse_metrics(content.get("metrics", []), source),
                    source=source,
                    source_text=source_text,
                    confidence=confidence
                )
                structured_data.achievements.append(achievement)
                
            elif data_type == "metric":
                # 全局指标
                metric = MetricData(
                    value=content.get("value", ""),
                    description=content.get("description", ""),
                    context=content.get("context", ""),
                    source=source,
                    source_text=source_text,
                    confidence=confidence
                )
                structured_data.metrics.append(metric)
        
        # 处理缺失数据
        for missing in missing_data_list:
            missing_data = MissingData(
                category=missing.get("category", ""),
                description=missing.get("description", ""),
                suggested_placeholder=missing.get("suggested_placeholder", "待补充")
            )
            structured_data.missing_data.append(missing_data)
        
        return structured_data
    
    def _parse_metrics(
        self,
        metrics_list: List[Dict[str, Any]],
        default_source: str
    ) -> List[MetricData]:
        """解析量化指标"""
        parsed_metrics = []
        for metric in metrics_list:
            parsed_metric = MetricData(
                value=str(metric.get("value", "")),
                description=metric.get("description", ""),
                context=metric.get("context", ""),
                source=metric.get("source", default_source),
                source_text=metric.get("source_text", ""),
                confidence=ConfidenceLevel(metric.get("confidence", "medium"))
            )
            parsed_metrics.append(parsed_metric)
        return parsed_metrics
