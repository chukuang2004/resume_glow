"""工作流节点函数"""
import time
from app.workflow.state import WorkflowState
from app.agents.diagnostic import DiagnosticAgent
from app.agents.interview import InterviewAgent
from app.agents.polishing import PolishingAgent
from app.agents.profile import ProfileAnalyzer
from app.services.redis_service import redis_service
from app.core.config import settings
from app.core.logger import logger


def diagnostic_node(state: WorkflowState) -> WorkflowState:
    """诊断节点"""
    thread_id = state.get("thread_id", "unknown")
    start_time = time.time()
    
    from app.models.state import ResumeTaskState
    task_state = ResumeTaskState(**state)
    
    # 识别岗位类型
    if not task_state.get("job_category"):
        from app.services.job_category_service import identify_job_category, identify_job_category_by_keywords
        job_category = identify_job_category_by_keywords(task_state["jd_content"])
        if not job_category:
            job_category = identify_job_category(task_state["jd_content"])
        if job_category:
            task_state["job_category"] = job_category
            logger.info(f"[诊断节点] 岗位类型: {job_category}")
    
    # 执行诊断
    agent = DiagnosticAgent()
    updated_state = agent.run(task_state)
    
    # 保存到Redis
    redis_service.save_state(updated_state)
    
    total_time = time.time() - start_time
    logger.info(f"[诊断节点] 完成: {thread_id}, 耗时={total_time:.2f}秒")
    
    return WorkflowState(**updated_state)


def profile_node(state: WorkflowState) -> WorkflowState:
    """用户画像分析节点"""
    thread_id = state.get("thread_id", "unknown")
    start_time = time.time()
    
    # 检查是否启用用户画像分析
    if not settings.ENABLE_USER_PROFILE:
        logger.info(f"[用户画像节点] 未启用，跳过分析: {thread_id}")
        return state
    
    # 检查是否已经分析过
    if state.get("user_profile") and state.get("user_profile_confirmed"):
        logger.info(f"[用户画像节点] 已确认，跳过分析: {thread_id}")
        return state
    
    try:
        resume_text = state.get("resume_raw", "")
        jd_text = state.get("jd_content", "")
        
        if not resume_text:
            logger.warning(f"[用户画像节点] 简历内容为空，跳过分析: {thread_id}")
            return state
        
        # 执行画像分析
        analyzer = ProfileAnalyzer()
        profile = analyzer.analyze(resume_text, jd_text)
        
        # 更新状态
        state["user_profile"] = profile.to_dict()
        state["user_profile_confirmed"] = False  # 等待用户确认
        state["status"] = "PROFILE_CONFIRMING"
        
        # 保存到Redis
        from app.models.state import ResumeTaskState
        task_state = ResumeTaskState(**state)
        redis_service.save_state(task_state)
        
        total_time = time.time() - start_time
        logger.info(f"[用户画像节点] 完成: {thread_id}, 耗时={total_time:.2f}秒")
        
    except Exception as e:
        logger.error(f"[用户画像节点] 分析失败: {thread_id}, 错误={str(e)}", exc_info=True)
        # 分析失败时，使用默认画像并跳过确认
        from app.agents.profile.models import UserProfile
        default_profile = UserProfile(
            experience_level="junior",
            resume_quality="chronological",
            data_richness="poor",
            project_experience="moderate",
            reasoning={
                "experience_level": "分析失败，使用默认值",
                "resume_quality": "分析失败，使用默认值",
                "data_richness": "分析失败，使用默认值",
                "project_experience": "分析失败，使用默认值"
            }
        )
        state["user_profile"] = default_profile.to_dict()
        state["user_profile_confirmed"] = True  # 分析失败时自动确认，避免阻塞流程
    
    return state


def profile_confirmation_node(state: WorkflowState) -> WorkflowState:
    """用户画像确认节点"""
    thread_id = state.get("thread_id", "unknown")
    
    # 检查是否已确认
    if state.get("user_profile_confirmed"):
        logger.info(f"[画像确认节点] 已确认，继续流程: {thread_id}")
        # 已确认，继续到路由节点
        return state
    
    # 如果未确认，设置状态为PROFILE_CONFIRMING，等待用户确认
    # 注意：此时工作流会暂停，等待用户通过API确认
    state["status"] = "PROFILE_CONFIRMING"
    
    # 保存到Redis
    from app.models.state import ResumeTaskState
    task_state = ResumeTaskState(**state)
    redis_service.save_state(task_state)
    
    logger.info(f"[画像确认节点] 等待用户确认: {thread_id}")
    # 返回状态，工作流会结束，等待confirm-profile API继续
    return state


def router_node(state: WorkflowState) -> str:
    """路由节点 - 决定下一步"""
    # 检查用户画像是否已确认（如果启用了用户画像分析）
    if settings.ENABLE_USER_PROFILE:
        if not state.get("user_profile_confirmed"):
            # 如果未确认，应该还在等待用户确认，不应该到达这里
            # 但如果到达了，说明可能有问题，记录警告并继续流程
            logger.warning(f"[路由节点] 用户画像未确认，但已到达路由节点，继续流程")
    
    score = state.get("total_score", 0)
    iteration = state.get("iteration_count", 0)
    
    logger.info(f"路由判断: score={score}, iteration={iteration}")
    
    # 如果分数达标或达到最大轮次，进入润色
    if score >= settings.SCORE_THRESHOLD or iteration >= settings.MAX_ITERATIONS:
        return "polish"
    
    # 如果有缺口且未达到最大轮次，进入采访
    if state.get("critical_gaps") and iteration < settings.MAX_ITERATIONS:
        return "interview"
    
    # 默认进入润色
    return "polish"


def interview_node(state: WorkflowState) -> WorkflowState:
    """采访节点"""
    logger.info(f"执行采访节点: {state['thread_id']}")
    
    # 转换为ResumeTaskState格式
    from app.models.state import ResumeTaskState
    task_state = ResumeTaskState(**state)
    
    # 执行采访
    agent = InterviewAgent()
    updated_state = agent.run(task_state)
    
    # 保存到Redis
    redis_service.save_state(updated_state)
    
    # 转换回WorkflowState
    return WorkflowState(**updated_state)


def polishing_node(state: WorkflowState) -> WorkflowState:
    """润色节点"""
    logger.info(f"执行润色节点: {state['thread_id']}")
    
    # 转换为ResumeTaskState格式
    from app.models.state import ResumeTaskState
    task_state = ResumeTaskState(**state)
    
    # 执行润色
    agent = PolishingAgent()
    updated_state = agent.run(task_state)
    
    # 保存到Redis
    redis_service.save_state(updated_state)
    
    # 转换回WorkflowState
    return WorkflowState(**updated_state)
