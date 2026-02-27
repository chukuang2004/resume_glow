"""结构化数据定义"""
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from enum import Enum


class DataSource(str, Enum):
    """数据来源"""
    RESUME = "resume"
    ANSWER = "answer"  # 格式: answer_1, answer_2, ...


class DataType(str, Enum):
    """数据类型"""
    PROJECT = "project"
    WORK_EXPERIENCE = "work_experience"
    SKILL = "skill"
    ACHIEVEMENT = "achievement"
    METRIC = "metric"
    EDUCATION = "education"
    CERTIFICATION = "certification"


class ConfidenceLevel(str, Enum):
    """置信度"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class MetricData:
    """量化指标数据"""
    value: str  # 指标值（如"30%"、"1000万"）
    description: str  # 指标描述（如"性能提升"、"用户数量"）
    context: str  # 上下文（原始文本片段）
    source: str  # 数据来源
    source_text: str  # 源文本
    confidence: ConfidenceLevel = ConfidenceLevel.HIGH


@dataclass
class SkillData:
    """技能数据"""
    name: str  # 技能名称
    level: Optional[str] = None  # 熟练程度（如果有）
    context: str = ""  # 上下文
    source: str = ""  # 数据来源
    source_text: str = ""  # 源文本
    confidence: ConfidenceLevel = ConfidenceLevel.HIGH


@dataclass
class ProjectData:
    """项目数据"""
    name: str  # 项目名称
    company: Optional[str] = None  # 公司名称
    time_period: Optional[str] = None  # 时间
    description: str = ""  # 描述
    tech_stack: List[str] = field(default_factory=list)  # 技术栈
    metrics: List[MetricData] = field(default_factory=list)  # 量化指标
    responsibilities: List[str] = field(default_factory=list)  # 职责
    achievements: List[str] = field(default_factory=list)  # 成果
    source: str = ""  # 数据来源
    source_text: str = ""  # 源文本
    confidence: ConfidenceLevel = ConfidenceLevel.HIGH


@dataclass
class WorkExperienceData:
    """工作经历数据"""
    company: str  # 公司名称
    position: str  # 职位
    time_period: Optional[str] = None  # 时间
    description: str = ""  # 描述
    tech_stack: List[str] = field(default_factory=list)  # 技术栈
    metrics: List[MetricData] = field(default_factory=list)  # 量化指标
    responsibilities: List[str] = field(default_factory=list)  # 职责
    achievements: List[str] = field(default_factory=list)  # 成果
    source: str = ""  # 数据来源
    source_text: str = ""  # 源文本
    confidence: ConfidenceLevel = ConfidenceLevel.HIGH


@dataclass
class AchievementData:
    """成就数据"""
    title: str  # 成就标题
    description: str = ""  # 描述
    metrics: List[MetricData] = field(default_factory=list)  # 量化指标
    source: str = ""  # 数据来源
    source_text: str = ""  # 源文本
    confidence: ConfidenceLevel = ConfidenceLevel.HIGH


@dataclass
class MissingData:
    """缺失数据"""
    category: str  # 类别（量化数据、技术栈、项目成果等）
    description: str  # 缺失的数据描述
    suggested_placeholder: str  # 建议的占位表述（如"显著提升"）


@dataclass
class StructuredResumeData:
    """结构化简历数据"""
    projects: List[ProjectData] = field(default_factory=list)
    work_experiences: List[WorkExperienceData] = field(default_factory=list)
    skills: List[SkillData] = field(default_factory=list)
    achievements: List[AchievementData] = field(default_factory=list)
    metrics: List[MetricData] = field(default_factory=list)  # 全局指标
    missing_data: List[MissingData] = field(default_factory=list)
    
    def get_all_metrics(self) -> List[MetricData]:
        """获取所有量化指标（包括项目和经历中的）"""
        all_metrics = list(self.metrics)
        for project in self.projects:
            all_metrics.extend(project.metrics)
        for work in self.work_experiences:
            all_metrics.extend(work.metrics)
        for achievement in self.achievements:
            all_metrics.extend(achievement.metrics)
        return all_metrics
    
    def get_all_tech_stack(self) -> List[str]:
        """获取所有技术栈"""
        tech_stack = set()
        for project in self.projects:
            tech_stack.update(project.tech_stack)
        for work in self.work_experiences:
            tech_stack.update(work.tech_stack)
        return list(tech_stack)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典（用于JSON序列化）"""
        return {
            "projects": [
                {
                    "name": p.name,
                    "company": p.company,
                    "time_period": p.time_period,
                    "description": p.description,
                    "tech_stack": p.tech_stack,
                    "metrics": [
                        {
                            "value": m.value,
                            "description": m.description,
                            "context": m.context,
                            "source": m.source
                        }
                        for m in p.metrics
                    ],
                    "source": p.source
                }
                for p in self.projects
            ],
            "work_experiences": [
                {
                    "company": w.company,
                    "position": w.position,
                    "time_period": w.time_period,
                    "description": w.description,
                    "tech_stack": w.tech_stack,
                    "metrics": [
                        {
                            "value": m.value,
                            "description": m.description,
                            "context": m.context,
                            "source": m.source
                        }
                        for m in w.metrics
                    ],
                    "source": w.source
                }
                for w in self.work_experiences
            ],
            "skills": [
                {
                    "name": s.name,
                    "level": s.level,
                    "source": s.source
                }
                for s in self.skills
            ],
            "achievements": [
                {
                    "title": a.title,
                    "description": a.description,
                    "metrics": [
                        {
                            "value": m.value,
                            "description": m.description,
                            "context": m.context,
                            "source": m.source
                        }
                        for m in a.metrics
                    ],
                    "source": a.source
                }
                for a in self.achievements
            ],
            "missing_data": [
                {
                    "category": m.category,
                    "description": m.description,
                    "suggested_placeholder": m.suggested_placeholder
                }
                for m in self.missing_data
            ]
        }
