"""LangGraph工作流图定义"""
import asyncio
import time
from langgraph.graph import StateGraph, END
from app.workflow.state import WorkflowState
from app.workflow.nodes import (
    diagnostic_node,
    profile_node,
    profile_confirmation_node,
    router_node,
    interview_node,
    polishing_node
)
from app.core.logger import logger


def create_workflow_graph():
    """创建工作流图"""
    # 创建状态图
    workflow = StateGraph(WorkflowState)
    
    # 添加节点
    workflow.add_node("diagnostic", diagnostic_node)
    workflow.add_node("profile", profile_node)
    workflow.add_node("profile_confirmation", profile_confirmation_node)
    workflow.add_node("interview", interview_node)
    workflow.add_node("polishing", polishing_node)
    
    # 设置入口点
    workflow.set_entry_point("diagnostic")
    
    # 诊断节点后进入用户画像分析
    workflow.add_edge("diagnostic", "profile")
    
    # 用户画像分析后进入确认节点
    workflow.add_edge("profile", "profile_confirmation")
    
    # 确认节点后进入路由节点（如果已确认，继续流程；如果未确认，等待用户确认）
    workflow.add_conditional_edges(
        "profile_confirmation",
        router_node,
        {
            "interview": "interview",
            "polish": "polishing"
        }
    )
    
    # 采访节点后回到诊断（等待用户回答后触发）
    # 注意：这里不直接连接，而是通过API触发
    workflow.add_edge("interview", END)
    
    # 润色节点结束
    workflow.add_edge("polishing", END)
    
    # 编译图
    app = workflow.compile()
    
    # 只在子进程中输出日志（避免 uvicorn reloader 主进程重复日志）
    # RUN_MAIN='true' 表示在子进程中，不存在表示非 reloader 模式
    import os
    run_main = os.environ.get('RUN_MAIN')
    if run_main != 'false':  # 非主进程或非 reloader 模式
        logger.info("工作流图创建完成")
    return app


# 全局工作流实例（延迟初始化，避免在模块导入时执行）
_workflow_app_instance = None

def get_workflow_app():
    """获取工作流应用实例（单例模式，延迟初始化）"""
    global _workflow_app_instance
    if _workflow_app_instance is None:
        _workflow_app_instance = create_workflow_graph()
    return _workflow_app_instance

# 使用类来模拟属性访问，实现延迟初始化
class WorkflowAppProxy:
    """工作流应用代理类（延迟初始化）"""
    def __getattr__(self, name):
        return getattr(get_workflow_app(), name)
    
    def __call__(self, *args, **kwargs):
        """支持函数调用"""
        app = get_workflow_app()
        return app(*args, **kwargs)

# 为了向后兼容，保留 workflow_app 变量（延迟初始化）
workflow_app = WorkflowAppProxy()


async def run_workflow_async(state: WorkflowState):
    """异步执行工作流"""
    thread_id = state.get("thread_id", "unknown")
    start_time = time.time()
    
    try:
        logger.info(f"[工作流] 开始执行: {thread_id}")
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, workflow_app.invoke, state)
        total_time = time.time() - start_time
        logger.info(f"[工作流] 执行完成: {thread_id}, 耗时={total_time:.2f}秒")
        return result
    except Exception as e:
        total_time = time.time() - start_time
        logger.error(f"[工作流] 执行失败: {thread_id}, 错误={str(e)}, 耗时={total_time:.2f}秒", exc_info=True)
        raise
