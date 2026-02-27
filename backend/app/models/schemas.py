"""Pydantic请求/响应模型"""
from typing import Optional, List, Dict
from pydantic import BaseModel, Field


# 请求模型
class UploadResumeRequest(BaseModel):
    """上传简历请求（通过FormData，这里仅用于文档）"""
    jd_content: str = Field(..., description="目标岗位描述")
    user_id: Optional[str] = Field(None, description="用户ID")


class SubmitAnswerRequest(BaseModel):
    """提交回答请求"""
    thread_id: str = Field(..., description="任务ID")
    answer: str = Field(..., description="用户回答内容")


# 响应模型
class InitResponse(BaseModel):
    """初始化响应"""
    thread_id: str
    status: str


class RadarData(BaseModel):
    """雷达图数据"""
    matching: int = Field(..., ge=0, le=100)
    tech_stack: int = Field(..., ge=0, le=100)
    impact: int = Field(..., ge=0, le=100)
    structure: int = Field(..., ge=0, le=100)
    professionalism: int = Field(..., ge=0, le=100)


class ScoreDetails(BaseModel):
    """评分详情"""
    current_total: int
    suggestion: str


class InterviewInfo(BaseModel):
    """采访信息"""
    question: str
    field_key: Optional[str] = None


class StatusResponse(BaseModel):
    """状态响应"""
    status: str  # ANALYZING | INTERVIEWING | SUCCESS
    next_action: str  # NEED_INFO | COMPLETED
    radar_data: Optional[RadarData] = None
    score_details: Optional[ScoreDetails] = None
    interview: Optional[InterviewInfo] = None
    optimized_content: Optional[str] = None
    edit_summary: Optional[str] = None


class ApiResponse(BaseModel):
    """统一API响应"""
    code: int = 200
    data: Optional[Dict] = None
    message: str = "success"
