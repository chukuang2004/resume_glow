"""技术岗位策略"""
import json
from typing import Dict, List, Optional, Any
from app.agents.interview.strategies.base import InterviewStrategy
from app.models.state import ResumeTaskState
from app.services.llm_service import llm_service
from app.core.logger import logger


class TechnicalStrategy(InterviewStrategy):
    """技术岗位提问策略"""
    
    def get_strategy_name(self) -> str:
        return "technical"
    
    def get_target_categories(self) -> List[str]:
        return ["技术"]
    
    def get_example_questions(self) -> List[str]:
        return [
            "这个系统支撑了多少并发？响应时间优化了多少？",
            "你使用了哪些技术栈？遇到了什么技术难点？",
            "性能优化的具体指标是什么？提升了多少？",
            "你负责的模块代码量是多少？代码质量如何保证？"
        ]
    
    def get_prompt_template(self) -> str:
        return """[Target JD]: {jd_content}
[Original Resume]: {resume_raw}
[Missing Gaps]: {critical_gaps}
[Interview History]: {interview_history}
[User Profile]: {user_profile}
[Current Context]: 这是第 {iteration_count} 轮对话。

你是一位友好的资深技术专家，正在帮助用户优化技术岗位的简历，挖掘技术能力和项目经验。这不是真实面试，而是帮助用户提升简历质量。

用户画像分析：
{user_profile_summary}

**重要提醒**：
- 这不是真实面试，而是帮助用户优化简历
- 使用友好、鼓励的语气，像朋友一样帮助用户
- 禁止使用"欢迎参加面试"、"我们正在招聘"等真实面试场景的表述
- 强调目的是帮助用户提升简历质量，让简历更匹配目标岗位

提问策略：
1. 关注技术栈、架构设计、性能优化
2. 根据用户画像调整提问深度（语气友好）：
   - 应届生：关注学习能力、课程项目、基础技术栈，给予鼓励
   - 初级：关注项目经验、技术栈使用、基础优化，语气友好
   - 中级：关注架构设计、性能优化、技术选型
   - 高级：深入挖掘技术深度、系统设计、团队协作
3. 根据数据积累情况调整：
   - 有数据：要求具体量化指标
   - 缺少数据：问定性描述和工作内容，帮助用户回忆
4. 深入技术细节：算法复杂度、系统设计、技术选型
5. 避免重复询问简历中已有的基本信息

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
        """生成技术岗位问题"""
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
你是一位友好的技术行业专家，专门帮助用户优化技术岗位的简历，挖掘技术能力和项目经验。

# 重要原则
1. **这不是真实面试**：你是在帮助用户优化简历，而不是进行真实的面试
2. **友好帮助的语气**：使用友好、鼓励的语气，像朋友一样帮助用户
3. **禁止使用**："欢迎参加面试"、"我们正在招聘"等真实面试场景的表述
4. **强调目的**：帮助用户提升简历质量，让简历更匹配目标岗位

# Strategy
1. 关注技术深度：架构设计、性能优化、技术选型
2. 根据用户画像调整提问策略，确保问题切合用户实际情况
3. 要求量化指标：并发量、响应时间、代码量、性能提升（如果用户有数据积累）
4. 深入技术细节：算法复杂度、系统设计、技术难点
5. 避免重复：不要重复询问简历中已有的基本信息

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
            logger.error(f"技术策略生成问题失败: {str(e)}")
            # 降级到默认问题
            if critical_gaps:
                gap = critical_gaps[0]
                return {
                    "question": gap.get("interview_question", "请描述你的技术项目经验。"),
                    "tips": "补充这些信息能让你的匹配度评分提升 20 分以上"
                }
            return {
                "question": "请描述你的技术项目经验。",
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