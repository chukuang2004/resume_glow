"""策略基类"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from app.models.state import ResumeTaskState


class InterviewStrategy(ABC):
    """采访策略基类"""
    
    @abstractmethod
    def get_strategy_name(self) -> str:
        """返回策略名称"""
        pass
    
    @abstractmethod
    def get_target_categories(self) -> List[str]:
        """返回该策略适用的岗位类型列表"""
        pass
    
    @abstractmethod
    def generate_question(
        self,
        state: ResumeTaskState,
        critical_gaps: List[Dict[str, str]],
        history_summary: str,
        user_profile: Optional[Dict[str, any]] = None
    ) -> Dict[str, str]:
        """
        生成问题
        
        Args:
            state: 当前状态
            critical_gaps: 关键缺口列表
            history_summary: 历史对话摘要
            user_profile: 用户画像（可选）
            
        Returns:
            {"question": str, "tips": str}
        """
        pass
    
    def get_prompt_template(self) -> str:
        """获取策略特定的Prompt模板"""
        return ""
    
    def get_example_questions(self) -> List[str]:
        """获取示例问题（用于System Prompt）"""
        return []
