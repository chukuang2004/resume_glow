"""诊断Agent"""
import time
from typing import Dict, List
from app.models.state import ResumeTaskState
from app.services.llm_service import llm_service
from app.agents.prompts import DIAGNOSTIC_SYSTEM_PROMPT, DIAGNOSTIC_USER_PROMPT_TEMPLATE
from app.core.config import settings
from app.core.logger import logger


class DiagnosticAgent:
    """诊断Agent - 执行五维评分"""
    
    def run(self, state: ResumeTaskState) -> ResumeTaskState:
        """
        执行诊断
        
        Args:
            state: 当前状态
            
        Returns:
            更新后的状态
        """
        thread_id = state.get("thread_id", "unknown")
        
        # 构建用户提示词
        user_prompt = DIAGNOSTIC_USER_PROMPT_TEMPLATE.format(
            jd_text=state["jd_content"],
            resume_text=state["resume_raw"]
        )
        
        # 调用LLM（使用较低的temperature和固定seed保证评分稳定性）
        try:
            response = llm_service.call_llm_json(
                system_prompt=DIAGNOSTIC_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.2,  # 诊断需要非常稳定的输出，使用更低的temperature
                seed=settings.LLM_SEED  # 使用固定seed保证相同输入产生相同输出
            )
            
            # 更新状态
            state["radar_data"] = response.get("radar_data", {})
            
            # 计算平均分（确保一致性）
            radar_data = state["radar_data"]
            if radar_data:
                average_score = round(
                    (radar_data.get("matching", 0) +
                     radar_data.get("tech_stack", 0) +
                     radar_data.get("impact", 0) +
                     radar_data.get("structure", 0) +
                     radar_data.get("professionalism", 0)) / 5
                )
                # 使用计算的平均分，如果LLM返回的total_score与平均分差异较大，使用平均分
                llm_total_score = response.get("total_score", 0)
                if abs(llm_total_score - average_score) <= 5:  # 允许5分误差
                    state["total_score"] = llm_total_score
                else:
                    # 如果差异较大，使用计算的平均分
                    logger.warning(f"[诊断Agent] LLM返回的total_score({llm_total_score})与计算的平均分({average_score})差异较大，使用计算的平均分")
                    state["total_score"] = average_score
            else:
                state["total_score"] = response.get("total_score", 0)
            
            state["critical_gaps"] = response.get("critical_gaps", [])
            state["status"] = "DIAGNOSING"
            
            # 输出诊断结果
            logger.info(f"[诊断Agent] 诊断完成: 总分={state['total_score']}, 缺口数={len(state['critical_gaps'])}")
            if state["critical_gaps"]:
                for i, gap in enumerate(state["critical_gaps"], 1):
                    logger.info(
                        f"[诊断Agent] 缺口{i}: 维度={gap.get('dimension', 'N/A')}, "
                        f"原因={gap.get('reason', 'N/A')}"
                    )
            
        except Exception as e:
            logger.error(f"[诊断Agent] 诊断失败: {str(e)}", exc_info=True)
            # 设置默认值
            state["radar_data"] = {
                "matching": 0,
                "tech_stack": 0,
                "impact": 0,
                "structure": 0,
                "professionalism": 0
            }
            state["total_score"] = 0
            state["critical_gaps"] = []
            state["status"] = "DIAGNOSING"
        
        return state
