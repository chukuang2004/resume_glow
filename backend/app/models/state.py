"""状态模型定义"""
from typing import TypedDict, List, Optional, Dict, Any


class ResumeTaskState(TypedDict, total=False):
    """简历任务状态"""
    # 基础上下文
    thread_id: str
    resume_raw: str
    jd_content: str
    
    # 诊断输出
    radar_data: Dict[str, int]  # {"matching": int, "tech_stack": int, ...}
    total_score: int
    critical_gaps: List[Dict[str, str]]  # [{"dimension": str, "reason": str, "interview_question": str}]
    
    # 采访积累
    user_answers: List[str]
    current_question: Optional[str]
    interview_history: List[Dict[str, Any]]  # 历史对话记录 [{"question": str, "answer": Optional[str], "iteration": int, "timestamp": float}]
    
    # 岗位信息
    job_category: Optional[str]  # 岗位类型: "技术" | "翻译" | "销售" | "市场" | "设计" | "产品" | "运营" | "其他"
    
    # 用户画像
    user_profile: Optional[Dict[str, Any]]  # 用户画像数据
    user_profile_confirmed: Optional[bool]  # 用户画像是否已确认
    
    # 控制流
    iteration_count: int
    status: str  # DIAGNOSING | PROFILE_CONFIRMING | INTERVIEWING | POLISHING | COMPLETED
    
    # 最终输出
    optimized_content: Optional[str]
    edit_summary: Optional[str]


def create_initial_state(thread_id: str, resume_raw: str, jd_content: str) -> ResumeTaskState:
    """创建初始状态"""
    return ResumeTaskState(
        thread_id=thread_id,
        resume_raw=resume_raw,
        jd_content=jd_content,
        radar_data={},
        total_score=0,
        critical_gaps=[],
        user_answers=[],
        current_question=None,
        interview_history=[],  # 初始为空列表
        job_category=None,  # 初始为空，由岗位识别模块填充
        iteration_count=0,
        status="DIAGNOSING",
        optimized_content=None,
        edit_summary=None
    )
