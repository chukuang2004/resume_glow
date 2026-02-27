"""默认策略"""
import json
from typing import Dict, List, Optional, Any
from app.agents.interview.strategies.base import InterviewStrategy
from app.models.state import ResumeTaskState
from app.services.llm_service import llm_service
from app.agents.prompts import INTERVIEW_SYSTEM_PROMPT, INTERVIEW_USER_PROMPT_TEMPLATE
from app.core.logger import logger


class DefaultStrategy(InterviewStrategy):
    """默认提问策略（通用策略）"""
    
    def get_strategy_name(self) -> str:
        return "default"
    
    def get_target_categories(self) -> List[str]:
        return ["其他"]  # 默认策略适用于所有未匹配的岗位类型
    
    def get_example_questions(self) -> List[str]:
        return [
            "请描述你的项目经验和工作成果。",
            "你在相关领域有哪些具体经验？",
            "请提供量化数据来证明你的能力。"
        ]
    
    def generate_question(
        self,
        state: ResumeTaskState,
        critical_gaps: List[Dict[str, str]],
        history_summary: str,
        user_profile: Optional[Dict[str, Any]] = None
    ) -> Dict[str, str]:
        """生成默认问题（使用原有的Prompt）"""
        # 构建用户画像摘要
        user_profile_summary = self._build_user_profile_summary(user_profile)
        
        user_prompt = INTERVIEW_USER_PROMPT_TEMPLATE.format(
            jd_content=state["jd_content"],
            resume_raw=state.get("resume_raw", ""),
            critical_gaps=json.dumps(critical_gaps, ensure_ascii=False),
            interview_history=history_summary,
            user_profile=json.dumps(user_profile, ensure_ascii=False) if user_profile else "无",
            user_profile_summary=user_profile_summary,
            iteration_count=state["iteration_count"]
        )
        
        try:
            response = llm_service.call_llm_json(
                system_prompt=INTERVIEW_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.7
            )
            return response
        except Exception as e:
            logger.error(f"默认策略生成问题失败: {str(e)}")
            # 降级到默认问题
            if critical_gaps:
                gap = critical_gaps[0]
                return {
                    "question": gap.get("interview_question", "请补充更多细节信息。"),
                    "tips": "补充这些信息能让你的匹配度评分提升 20 分以上"
                }
            return {
                "question": "请补充更多细节信息。",
                "tips": "补充这些信息能让你的匹配度评分提升 20 分以上"
            }
    
    def _build_user_profile_summary(self, user_profile: Optional[Dict[str, Any]]) -> str:
        """构建用户画像摘要"""
        if not user_profile:
            return "无用户画像信息"
        
        reasoning = user_profile.get("reasoning", {})
        return f"""- 经验水平：{user_profile.get('experience_level', 'unknown')} - {reasoning.get('experience_level', '无分析理由')}
- 简历质量：{user_profile.get('resume_quality', 'unknown')} - {reasoning.get('resume_quality', '无分析理由')}
- 数据积累：{user_profile.get('data_richness', 'unknown')} - {reasoning.get('data_richness', '无分析理由')}
- 项目经验：{user_profile.get('project_experience', 'unknown')} - {reasoning.get('project_experience', '无分析理由')}"""