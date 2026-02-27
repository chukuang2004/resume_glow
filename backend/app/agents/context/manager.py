"""上下文管理器"""
from typing import Dict, List, Optional
from app.models.state import ResumeTaskState
from app.core.config import settings
from app.core.logger import logger


class ContextManager:
    """上下文管理器 - 管理对话历史和上下文信息"""
    
    def __init__(self):
        self.max_history_entries = settings.MAX_INTERVIEW_HISTORY_ENTRIES
        self.max_context_length = settings.MAX_INTERVIEW_HISTORY_LENGTH * 2  # 上下文可以比历史对话稍长
    
    def build_context(
        self,
        state: ResumeTaskState,
        include_full_history: bool = False
    ) -> Dict[str, str]:
        """
        构建完整上下文
        
        Args:
            state: 当前状态
            include_full_history: 是否包含完整历史（用于深度挖掘）
            
        Returns:
            上下文字典
        """
        context = {
            "jd_content": state.get("jd_content", ""),
            "resume_raw": state.get("resume_raw", ""),
            "job_category": state.get("job_category", ""),
            "critical_gaps": str(state.get("critical_gaps", [])),
            "interview_history": self._build_history_summary(
                state,
                include_full_history
            ),
            "key_insights": self._extract_key_insights(state)
        }
        
        return context
    
    def _build_history_summary(
        self,
        state: ResumeTaskState,
        include_full_history: bool = False
    ) -> str:
        """构建历史对话摘要"""
        history = state.get("interview_history", [])
        if not history:
            return "暂无历史对话记录。"
        
        if include_full_history:
            # 包含完整历史（用于深度挖掘）
            return self._format_full_history(history)
        else:
            # 只包含最近N轮（用于常规问题生成）
            return self._format_recent_history(history)
    
    def _format_full_history(self, history: List[Dict]) -> str:
        """格式化完整历史"""
        summary_parts = []
        for entry in history:
            iteration = entry.get("iteration", 0)
            question = entry.get("question", "")
            answer = entry.get("answer")
            
            if answer:
                summary_parts.append(
                    f"第{iteration}轮对话：\n"
                    f"问题：{question}\n"
                    f"回答：{answer}\n"
                    f"---"
                )
            else:
                summary_parts.append(
                    f"第{iteration}轮对话：\n"
                    f"问题：{question}\n"
                    f"回答：（待回答）\n"
                    f"---"
                )
        
        return "\n".join(summary_parts)
    
    def _format_recent_history(self, history: List[Dict]) -> str:
        """格式化最近历史（复用InterviewAgent的逻辑）"""
        # 限制条数
        if len(history) > self.max_history_entries:
            history = history[-self.max_history_entries:]
        
        summary_parts = []
        total_length = 0
        max_length = settings.MAX_INTERVIEW_HISTORY_LENGTH
        
        # 从最近的对话开始，倒序处理
        for entry in reversed(history):
            iteration = entry.get("iteration", 0)
            question = entry.get("question", "")
            answer = entry.get("answer")
            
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
            
            if total_length > 0 and total_length + entry_length + len("\n\n") > max_length:
                break
            
            summary_parts.insert(0, entry_text)
            total_length += entry_length
            if len(summary_parts) > 1:
                total_length += len("\n\n")
        
        result = "\n\n".join(summary_parts)
        
        if len(result) > max_length:
            result = result[:max_length] + "...（历史对话已截断）"
        
        return result
    
    def _extract_key_insights(self, state: ResumeTaskState) -> str:
        """
        提取关键洞察（从历史对话中提取关键信息）
        
        Returns:
            关键洞察摘要
        """
        history = state.get("interview_history", [])
        if not history:
            return ""
        
        # 提取已回答的问题中的关键信息
        insights = []
        for entry in history:
            answer = entry.get("answer")
            if answer and len(answer) > 50:  # 只提取较长的回答
                # 简单提取：问题+回答摘要
                question = entry.get("question", "")[:50]
                answer_summary = answer[:100]
                insights.append(f"- {question}...: {answer_summary}...")
        
        if insights:
            return "\n".join(insights[:5])  # 只保留前5条
        return ""
    
    def compress_context(self, context: Dict[str, str]) -> Dict[str, str]:
        """
        压缩上下文（如果过长）
        
        Args:
            context: 原始上下文
            
        Returns:
            压缩后的上下文
        """
        total_length = sum(len(str(v)) for v in context.values())
        
        if total_length <= self.max_context_length:
            return context
        
        # 压缩策略：优先保留最近的历史
        compressed = context.copy()
        
        # 压缩历史对话
        if len(compressed["interview_history"]) > 2000:
            compressed["interview_history"] = compressed["interview_history"][:2000] + "...（已截断）"
        
        # 压缩简历内容
        if len(compressed["resume_raw"]) > 1500:
            compressed["resume_raw"] = compressed["resume_raw"][:1500] + "...（已截断）"
        
        # 压缩JD内容
        if len(compressed["jd_content"]) > 1000:
            compressed["jd_content"] = compressed["jd_content"][:1000] + "...（已截断）"
        
        logger.info(f"[上下文管理] 上下文已压缩：原始长度 {total_length}，压缩后 {sum(len(str(v)) for v in compressed.values())}")
        
        return compressed
