"""回答分析器"""
import json
from typing import Dict, List, Optional
from app.services.llm_service import llm_service
from app.core.config import settings
from app.core.logger import logger


class AnswerAnalyzer:
    """回答分析器 - 分析用户回答，识别追问点"""
    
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
  "is_complete": bool,  // 回答是否完整
  "has_quantified_data": bool,  // 是否有量化数据
  "has_concrete_examples": bool,  // 是否有具体案例
  "followup_points": [  // 追问点列表
    {
      "type": "quantify" | "detail" | "impact" | "example",
      "description": "追问点描述",
      "priority": "high" | "medium" | "low"
    }
  ],
  "suggested_followup": "建议的追问方向"
}
"""
    
    def analyze_answer(
        self,
        question: str,
        answer: str,
        jd_content: str,
        resume_raw: str
    ) -> Dict:
        """
        分析用户回答
        
        Args:
            question: 原始问题
            answer: 用户回答
            jd_content: JD内容
            resume_raw: 简历原始内容
            
        Returns:
            分析结果
        """
        if not answer or not answer.strip():
            return {
                "is_complete": False,
                "has_quantified_data": False,
                "has_concrete_examples": False,
                "followup_points": [{
                    "type": "detail",
                    "description": "回答为空，需要补充信息",
                    "priority": "high"
                }],
                "suggested_followup": "请提供更详细的回答"
            }
        
        user_prompt = f"""请分析以下问答：

问题：{question}
回答：{answer}
目标岗位JD：{jd_content[:500]}  # 截取前500字符
简历内容：{resume_raw[:500]}  # 截取前500字符

请分析回答质量，识别追问点。"""
        
        try:
            response = llm_service.call_llm_json(
                system_prompt=self.ANALYSIS_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.3,
                seed=settings.LLM_SEED  # 使用固定seed保证相同回答分析出相同结果
            )
            
            # 验证响应格式
            if not isinstance(response, dict):
                logger.warning("回答分析返回格式错误，使用默认分析结果")
                return self._get_default_analysis()
            
            # 确保必要字段存在
            if "followup_points" not in response:
                response["followup_points"] = []
            
            logger.info(f"[回答分析] 分析完成: 完整度={response.get('is_complete', False)}, "
                       f"量化数据={response.get('has_quantified_data', False)}, "
                       f"追问点数={len(response.get('followup_points', []))}")
            
            return response
        except Exception as e:
            logger.error(f"回答分析失败: {str(e)}")
            return self._get_default_analysis()
    
    def _get_default_analysis(self) -> Dict:
        """返回默认分析结果"""
        return {
            "is_complete": True,
            "has_quantified_data": False,
            "has_concrete_examples": False,
            "followup_points": [],
            "suggested_followup": ""
        }
