"""自定义异常"""
from fastapi import HTTPException, status


class ResumeGlowException(HTTPException):
    """基础异常类"""
    def __init__(self, status_code: int, message: str, detail: str = None):
        super().__init__(status_code=status_code, detail=detail or message)
        self.message = message


class FileParseError(ResumeGlowException):
    """文件解析错误"""
    def __init__(self, message: str = "文件解析失败", detail: str = None):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            message=message,
            detail=detail
        )


class StateNotFoundError(ResumeGlowException):
    """状态不存在错误"""
    def __init__(self, thread_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            message="任务不存在或已过期",
            detail=f"Thread ID: {thread_id}"
        )


class WorkflowError(ResumeGlowException):
    """工作流执行错误"""
    def __init__(self, message: str = "工作流执行失败", detail: str = None):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            message=message,
            detail=detail
        )


class LLMError(ResumeGlowException):
    """LLM调用错误"""
    def __init__(self, message: str = "AI服务调用失败", detail: str = None):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            message=message,
            detail=detail
        )
