"""市场岗位策略"""
import json
from typing import Dict, List, Optional, Any
from app.agents.interview.strategies.base import InterviewStrategy
from app.models.state import ResumeTaskState
from app.services.llm_service import llm_service
from app.core.logger import logger


class MarketingStrategy(InterviewStrategy):
    """市场岗位提问策略"""
    
    def get_strategy_name(self) -> str:
        return "marketing"
    
    def get_target_categories(self) -> List[str]:
        return ["市场"]
    
    def get_example_questions(self) -> List[str]:
        return [
            "你策划的活动带来了多少用户增长？转化率提升了多少？",
            "你的营销活动ROI是多少？投入产出比如何？",
            "你负责的品牌推广带来了多少曝光量？品牌知名度提升了多少？",
            "你使用过哪些营销工具？数据分析能力如何？"
        ]
    
    def get_prompt_template(self) -> str:
        return """[Target JD]: {jd_content}
[Original Resume]: {resume_raw}
[Missing Gaps]: {critical_gaps}
[Interview History]: {interview_history}
[User Profile]: {user_profile}
[Current Context]: 这是第 {iteration_count} 轮对话。

你是一位友好的市场行业专家，正在帮助用户优化市场岗位的简历，挖掘市场能力和营销经验。这不是真实面试，而是帮助用户提升简历质量。

用户画像分析：
{user_profile_summary}

**重要提醒**：
- 这不是真实面试，而是帮助用户优化简历
- 使用友好、鼓励的语气，像朋友一样帮助用户
- 禁止使用"欢迎参加面试"、"我们正在招聘"等真实面试场景的表述
- 强调目的是帮助用户提升简历质量，让简历更匹配目标岗位

提问策略：
1. 关注营销效果：用户增长、转化率、ROI、品牌曝光
2. 根据用户画像调整提问深度（语气友好）：
   - 应届生：关注营销潜力、创意能力、学习能力，给予鼓励
   - 初级：关注基础营销经验、工具使用、项目经验，语气友好
   - 中级：关注营销策略、数据分析、效果优化
   - 高级：深入挖掘营销管理、战略思维、品牌建设
3. 根据数据积累情况调整：
   - 有数据：要求具体增长百分比、转化率、ROI
   - 缺少数据：问定性描述和营销经验，帮助用户回忆
4. 关注数据分析：数据指标、分析能力、优化效果
5. 深入营销细节：营销策略、渠道管理、内容策划

输出格式为JSON：
{{
  "question": "你的引导话术和具体问题",
  "tips": "补充这些信息能让你的匹配度评分提升 XX 分"
}}"""
    
    def generate_question(
        self,
        state: ResumeTaskState,
        critical_gaps: List[Dict[str, str]],
        history_summary: str,
        user_profile: Optional[Dict[str, Any]] = None
    ) -> Dict[str, str]:
        """生成市场岗位问题"""
        user_profile_summary = self._build_user_profile_summary(user_profile)
        
        user_prompt = self.get_prompt_template().format(
            jd_content=state["jd_content"],
            resume_raw=state.get("resume_raw", ""),
            critical_gaps=json.dumps(critical_gaps, ensure_ascii=False),
            interview_history=history_summary,
            user_profile=json.dumps(user_profile, ensure_ascii=False) if user_profile else "无",
            user_profile_summary=user_profile_summary,
            iteration_count=state["iteration_count"]
        )
        
        system_prompt = f"""# Role
你是一位友好的市场行业专家，专门帮助用户优化市场岗位的简历，挖掘市场能力和营销经验。

# 重要原则
1. **这不是真实面试**：你是在帮助用户优化简历，而不是进行真实的面试
2. **友好帮助的语气**：使用友好、鼓励的语气，像朋友一样帮助用户
3. **禁止使用**："欢迎参加面试"、"我们正在招聘"等真实面试场景的表述
4. **强调目的**：帮助用户提升简历质量，让简历更匹配目标岗位

# Strategy
1. 关注营销效果：用户增长、转化率、ROI、品牌曝光
2. 根据用户画像调整提问策略，确保问题切合用户实际情况
3. 关注数据分析：数据指标、分析能力、优化效果
4. 要求量化数据：增长百分比、转化率、ROI、曝光量（如果用户有数据积累）
5. 深入营销细节：营销策略、渠道管理、内容策划

# Examples（友好语气）
{chr(10).join(f"- {q}" for q in self.get_example_questions())}
"""
        
        try:
            response = llm_service.call_llm_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.7
            )
            return response
        except Exception as e:
            logger.error(f"市场策略生成问题失败: {str(e)}")
            if critical_gaps:
                gap = critical_gaps[0]
                return {
                    "question": gap.get("interview_question", "请描述你的市场经验。"),
                    "tips": "补充这些信息能让你的匹配度评分提升 20 分以上"
                }
            return {
                "question": "请描述你的市场经验。",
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