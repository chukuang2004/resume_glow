"""用户画像数据模型"""
from enum import Enum
from typing import Dict, Optional, Any
from pydantic import BaseModel, Field


class ExperienceLevel(str, Enum):
    """经验水平"""
    FRESH_GRADUATE = "fresh_graduate"  # 应届生（无工作经验或<1年）
    JUNIOR = "junior"  # 初级（1-3年）
    MID = "mid"  # 中级（3-5年）
    SENIOR = "senior"  # 高级（5年以上）


class ResumeQuality(str, Enum):
    """简历质量"""
    WELL_STRUCTURED = "well_structured"  # 结构清晰，重点突出
    CHRONOLOGICAL = "chronological"  # 流水账式，缺少重点
    FRAGMENTED = "fragmented"  # 内容零散，逻辑不清


class DataRichness(str, Enum):
    """数据积累"""
    RICH = "rich"  # 有丰富的量化数据（数字、百分比、指标）
    MODERATE = "moderate"  # 有部分量化数据
    POOR = "poor"  # 几乎没有量化数据


class ProjectExperience(str, Enum):
    """项目经验"""
    RICH = "rich"  # 有丰富的项目经验（3个以上项目）
    MODERATE = "moderate"  # 有部分项目经验（1-3个项目）
    POOR = "poor"  # 几乎没有项目经验


class UserProfile(BaseModel):
    """用户画像模型"""
    experience_level: ExperienceLevel = Field(..., description="经验水平")
    resume_quality: ResumeQuality = Field(..., description="简历质量")
    data_richness: DataRichness = Field(..., description="数据积累")
    project_experience: ProjectExperience = Field(..., description="项目经验")
    reasoning: Dict[str, str] = Field(
        default_factory=dict,
        description="分析理由，包含每个维度的分析依据"
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "experience_level": self.experience_level.value,
            "resume_quality": self.resume_quality.value,
            "data_richness": self.data_richness.value,
            "project_experience": self.project_experience.value,
            "reasoning": self.reasoning
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserProfile":
        """从字典创建实例"""
        return cls(
            experience_level=ExperienceLevel(data.get("experience_level", "junior")),
            resume_quality=ResumeQuality(data.get("resume_quality", "chronological")),
            data_richness=DataRichness(data.get("data_richness", "poor")),
            project_experience=ProjectExperience(data.get("project_experience", "poor")),
            reasoning=data.get("reasoning", {})
        )
