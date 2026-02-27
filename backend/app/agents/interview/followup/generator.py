"""追问生成器"""
import json
from typing import Dict, List, Optional
from app.services.llm_service import llm_service
from app.core.logger import logger


class FollowUpGenerator:
    """追问生成器 - 基于回答分析生成追问"""
    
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
}
"""
    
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
        
        Args:
            original_question: 原始问题
            user_answer: 用户回答
            followup_points: 追问点列表
            jd_content: JD内容
            history_summary: 历史对话摘要
            
        Returns:
            追问问题，如果没有合适的追问点则返回None
        """
        if not followup_points:
            logger.debug("[追问生成] 没有追问点，跳过追问生成")
            return None
        
        # 选择优先级最高的追问点
        high_priority_points = [p for p in followup_points if p.get("priority") == "high"]
        if high_priority_points:
            target_point = high_priority_points[0]
        else:
            target_point = followup_points[0]
        
        logger.info(f"[追问生成] 选择追问点: type={target_point.get('type')}, "
                   f"priority={target_point.get('priority')}, "
                   f"description={target_point.get('description', '')[:50]}")
        
        user_prompt = f"""原始问题：{original_question}
用户回答：{user_answer}
追问点：{json.dumps(target_point, ensure_ascii=False)}
目标岗位JD：{jd_content[:500]}
历史对话：{history_summary[:500]}

请基于追问点生成针对性的追问问题。"""
        
        try:
            response = llm_service.call_llm_json(
                system_prompt=self.FOLLOWUP_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.7
            )
            
            question = response.get("question", "")
            reason = response.get("reason", "")
            
            if not question:
                logger.warning("[追问生成] 生成的追问问题为空")
                return None
            
            logger.info(f"[追问生成] 追问生成成功: {question[:50]}...")
            
            return {
                "question": question,
                "tips": f"深入回答这个问题可以进一步提升匹配度（追问原因：{reason}）"
            }
        except Exception as e:
            logger.error(f"追问生成失败: {str(e)}")
            return None
