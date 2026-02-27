"""工作流状态定义（LangGraph兼容）"""
from typing import TypedDict, List, Optional, Dict, Annotated, Any
from langgraph.graph.message import AnyMessage


class WorkflowState(TypedDict, total=False):
    """工作流状态（LangGraph格式）"""
    # 基础上下文
    thread_id: str
    resume_raw: str
    jd_content: str
    
    # 诊断输出
    radar_data: Dict[str, int]
    total_score: int
    critical_gaps: List[Dict[str, str]]
    
    # 采访积累
    user_answers: Annotated[List[str], "append"]  # LangGraph的append操作
    current_question: Optional[str]
    interview_history: List[Dict[str, Any]]  # 历史对话记录
    
    # 岗位信息
    job_category: Optional[str]  # 岗位类型
    
    # 用户画像
    user_profile: Optional[Dict[str, Any]]  # 用户画像数据
    user_profile_confirmed: Optional[bool]  # 用户画像是否已确认
    
    # 控制流
    iteration_count: int
    status: str
    
    # 最终输出
    optimized_content: Optional[str]
    edit_summary: Optional[str]
