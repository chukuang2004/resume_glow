"""用户画像分析器"""
import json
from typing import Dict, Any
from app.agents.profile.models import UserProfile
from app.agents.prompts import PROFILE_ANALYSIS_SYSTEM_PROMPT, PROFILE_ANALYSIS_USER_PROMPT_TEMPLATE
from app.services.llm_service import llm_service
from app.core.config import settings
from app.core.logger import logger


class ProfileAnalyzer:
    """用户画像分析器"""
    
    def analyze(self, resume_text: str, jd_text: str = "") -> UserProfile:
        """
        分析用户画像
        
        Args:
            resume_text: 简历文本
            jd_text: JD文本（可选，用于上下文）
            
        Returns:
            UserProfile: 用户画像对象
        """
        logger.info(f"[用户画像分析] 开始分析简历，简历长度: {len(resume_text)}")
        
        # 构建用户提示词
        user_prompt = PROFILE_ANALYSIS_USER_PROMPT_TEMPLATE.format(
            resume_text=resume_text,
            jd_text=jd_text
        )
        
        try:
            # 调用LLM分析
            response = llm_service.call_llm_json(
                system_prompt=PROFILE_ANALYSIS_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=settings.PROFILE_ANALYSIS_TEMPERATURE,
                seed=settings.LLM_SEED
            )
            
            # 解析响应
            profile = UserProfile.from_dict(response)
            
            logger.info(
                f"[用户画像分析] 分析完成: "
                f"经验水平={profile.experience_level.value}, "
                f"简历质量={profile.resume_quality.value}, "
                f"数据积累={profile.data_richness.value}, "
                f"项目经验={profile.project_experience.value}"
            )
            
            return profile
            
        except Exception as e:
            logger.error(f"[用户画像分析] 分析失败: {str(e)}", exc_info=True)
            # 返回默认画像（保守估计）
            default_profile = UserProfile(
                experience_level="junior",
                resume_quality="chronological",
                data_richness="poor",
                project_experience="moderate",
                reasoning={
                    "experience_level": "分析失败，使用默认值",
                    "resume_quality": "分析失败，使用默认值",
                    "data_richness": "分析失败，使用默认值",
                    "project_experience": "分析失败，使用默认值"
                }
            )
            logger.warning("[用户画像分析] 使用默认画像")
            return default_profile
