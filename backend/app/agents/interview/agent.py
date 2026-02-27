"""采访Agent"""
import time
import json
from app.models.state import ResumeTaskState
from app.services.llm_service import llm_service
from app.agents.prompts import INTERVIEW_SYSTEM_PROMPT, INTERVIEW_USER_PROMPT_TEMPLATE
from app.agents.interview.strategies.engine import strategy_engine
from app.agents.interview.followup.analyzer import AnswerAnalyzer
from app.agents.interview.followup.generator import FollowUpGenerator
from app.agents.context.manager import ContextManager
from app.agents.context.memory import MemoryStore
from app.core.config import settings
from app.core.logger import logger


class InterviewAgent:
    """采访Agent - 生成追问问题"""
    
    def __init__(self):
        """初始化采访Agent"""
        self.answer_analyzer = AnswerAnalyzer()
        self.followup_generator = FollowUpGenerator()
        self.context_manager = ContextManager()
        self.memory_store = MemoryStore()
    
    def run(self, state: ResumeTaskState) -> ResumeTaskState:
        """
        生成采访问题
        
        Args:
            state: 当前状态
            
        Returns:
            更新后的状态
        """
        logger.info(f"开始生成采访问题: {state['thread_id']}")
        
        # 检查是否有缺口
        if not state.get("critical_gaps"):
            logger.warning("没有缺口，跳过采访")
            state["current_question"] = None
            state["status"] = "POLISHING"
            return state
        
        # 调试：输出关键信息
        logger.info(f"采访Agent - JD内容长度: {len(state.get('jd_content', ''))}")
        logger.info(f"采访Agent - 简历内容长度: {len(state.get('resume_raw', ''))}")
        logger.info(f"采访Agent - 缺口数量: {len(state['critical_gaps'])}")
        logger.info(f"采访Agent - 岗位类型: {state.get('job_category', '未识别')}")
        logger.info(f"采访Agent - 历史对话轮数: {len(state.get('interview_history', []))}")
        logger.debug(f"采访Agent - JD内容预览: {state.get('jd_content', '')[:100]}...")
        
        # 构建完整上下文（用于深度挖掘）
        context = self.context_manager.build_context(
            state,
            include_full_history=True  # 深度挖掘时使用完整历史
        )
        
        # 压缩上下文（如果过长）
        context = self.context_manager.compress_context(context)
        
        # 构建历史对话摘要（用于问题生成）
        history_summary = self._build_history_summary(state)
        
        # 检索相关记忆
        relevant_memory = self.memory_store.get_relevant_memory(
            current_question="",  # 当前要生成的问题（可能为空）
            state=state
        )
        
        # 如果有相关记忆，添加到历史摘要中
        if relevant_memory:
            history_summary = f"{history_summary}\n\n[关键记忆]:\n{relevant_memory}"
            logger.debug(f"[上下文记忆] 已添加相关记忆到历史摘要")
        
        # 检查是否有待回答的问题，如果有回答，尝试生成追问
        question = None
        tips = None
        
        if state.get("interview_history"):
            last_entry = state["interview_history"][-1]
            if last_entry.get("answer"):
                # 有回答，尝试生成追问
                logger.info(f"[智能追问] 检测到已回答的问题，尝试生成追问")
                
                analysis = self.answer_analyzer.analyze_answer(
                    question=last_entry["question"],
                    answer=last_entry["answer"],
                    jd_content=state["jd_content"],
                    resume_raw=state.get("resume_raw", "")
                )
                
                # 检查是否有追问点
                followup_points = analysis.get("followup_points", [])
                if followup_points and settings.ENABLE_FOLLOWUP:
                    # 生成追问
                    followup = self.followup_generator.generate_followup(
                        original_question=last_entry["question"],
                        user_answer=last_entry["answer"],
                        followup_points=followup_points,
                        jd_content=state["jd_content"],
                        history_summary=history_summary
                    )
                    
                    if followup:
                        question = followup.get("question", "")
                        tips = followup.get("tips", "")
                        logger.info(f"[智能追问] 追问生成成功: {question[:50]}...")
                    else:
                        logger.info(f"[智能追问] 追问生成失败或无合适追问点，生成新问题")
                else:
                    logger.info(f"[智能追问] 回答完整或未启用追问，生成新问题")
        
        # 如果没有生成追问，使用策略引擎生成新问题（基于critical_gaps）
        if not question:
            try:
                response = strategy_engine.generate_question(
                    state=state,
                    critical_gaps=state["critical_gaps"],
                    history_summary=history_summary
                )
                # user_profile会在策略引擎内部从state中获取
                
                question = response.get("question", "")
                tips = response.get("tips", "")
                
            except Exception as e:
                logger.error(f"生成采访问题失败: {str(e)}")
                # 使用第一个缺口的默认问题
                if state["critical_gaps"]:
                    gap = state["critical_gaps"][0]
                    question = gap.get("interview_question", "请补充更多细节信息。")
                    tips = "补充这些信息能让你的匹配度评分提升 20 分以上"
                else:
                    question = None
        
        # 更新状态
        if question:
            state["current_question"] = question
            state["status"] = "INTERVIEWING"
            state["iteration_count"] += 1
            
            # 记录到历史对话
            interview_entry = {
                "question": question,
                "answer": None,  # 待用户回答
                "iteration": state["iteration_count"],
                "timestamp": time.time()
            }
            # 确保 interview_history 存在
            if "interview_history" not in state:
                state["interview_history"] = []
            state["interview_history"].append(interview_entry)
            
            # 存储到记忆
            self.memory_store.store_conversation(
                question=question,
                answer=None,
                iteration=state["iteration_count"]
            )
            
            logger.info(f"问题已记录到历史对话: iteration={state['iteration_count']}")
        else:
            state["current_question"] = None
            state["status"] = "POLISHING"
        
        # 定期提取关键信息到长期记忆（每2轮提取一次）
        if settings.ENABLE_CONTEXT_MEMORY and state["iteration_count"] % settings.MEMORY_EXTRACTION_INTERVAL == 0:
            try:
                key_info = self.memory_store.extract_key_information(state)
                if key_info:
                    logger.info(f"[上下文记忆] 提取了 {len(key_info)} 条关键信息到长期记忆")
            except Exception as e:
                logger.error(f"[上下文记忆] 关键信息提取失败: {str(e)}")
        
        logger.info(f"采访问题已生成: {state['thread_id']}")
        
        return state
    
    def _build_history_summary(self, state: ResumeTaskState) -> str:
        """
        构建历史对话摘要
        
        优化策略：
        1. 只保留最近 N 轮对话（MAX_INTERVIEW_HISTORY_ENTRIES）
        2. 总字符数不超过限制（MAX_INTERVIEW_HISTORY_LENGTH）
        3. 优先保留最近的对话
        
        Args:
            state: 当前状态
            
        Returns:
            str: 历史对话摘要文本
        """
        history = state.get("interview_history", [])
        if not history:
            return "暂无历史对话记录。"
        
        # 1. 限制条数：只保留最近 N 轮对话
        max_entries = settings.MAX_INTERVIEW_HISTORY_ENTRIES
        if len(history) > max_entries:
            history = history[-max_entries:]
            logger.debug(f"[历史对话] 条数限制：保留最近 {max_entries} 轮对话")
        
        # 2. 构建摘要，同时限制总字符数
        summary_parts = []
        total_length = 0
        max_length = settings.MAX_INTERVIEW_HISTORY_LENGTH
        
        # 从最近的对话开始，倒序处理（优先保留最新对话）
        for entry in reversed(history):
            iteration = entry.get("iteration", 0)
            question = entry.get("question", "")
            answer = entry.get("answer")
            
            # 构建单条对话文本
            if answer:
                entry_text = (
                    f"第{iteration}轮对话：\n"
                    f"问题：{question}\n"
                    f"回答：{answer}"
                )
            else:
                entry_text = (
                    f"第{iteration}轮对话：\n"
                    f"问题：{question}\n"
                    f"回答：（待回答）"
                )
            
            entry_length = len(entry_text)
            
            # 检查是否超过字符数限制
            # 如果加上这条对话会超过限制，且已有其他对话，则停止添加
            if total_length > 0 and total_length + entry_length + len("\n\n") > max_length:
                logger.debug(
                    f"[历史对话] 字符数限制：已保留 {len(summary_parts)} 轮对话，"
                    f"总长度 {total_length} 字符"
                )
                break
            
            # 添加到摘要（插入到列表开头，因为我们是倒序处理）
            summary_parts.insert(0, entry_text)
            total_length += entry_length
            if len(summary_parts) > 1:  # 除了第一条，都需要添加分隔符
                total_length += len("\n\n")
        
        result = "\n\n".join(summary_parts)
        
        # 如果结果仍然超过限制，进行截断（保留前面的部分）
        if len(result) > max_length:
            result = result[:max_length] + "...（历史对话已截断）"
            logger.warning(
                f"[历史对话] 字符数截断：原始长度 {len(result)} 字符，"
                f"截断后 {max_length} 字符"
            )
        
        logger.debug(
            f"[历史对话] 摘要构建完成：保留 {len(summary_parts)} 轮对话，"
            f"总长度 {len(result)} 字符"
        )
        
        return result
