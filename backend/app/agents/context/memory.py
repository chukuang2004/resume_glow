"""记忆存储"""
from typing import Dict, List, Optional
from app.models.state import ResumeTaskState
from app.services.llm_service import llm_service
from app.core.config import settings
from app.core.logger import logger


class MemoryStore:
    """记忆存储 - 存储和检索关键信息"""
    
    def __init__(self):
        self.short_term_memory: List[Dict] = []  # 短期记忆（当前会话）
        self.long_term_memory: Dict[str, str] = {}  # 长期记忆（关键信息）
    
    def store_conversation(
        self,
        question: str,
        answer: Optional[str],
        iteration: int
    ):
        """存储对话到短期记忆"""
        self.short_term_memory.append({
            "question": question,
            "answer": answer,
            "iteration": iteration
        })
        
        # 限制短期记忆大小
        if len(self.short_term_memory) > 10:
            self.short_term_memory = self.short_term_memory[-10:]
    
    def extract_key_information(
        self,
        state: ResumeTaskState
    ) -> Dict[str, str]:
        """
        从对话历史中提取关键信息到长期记忆
        
        Args:
            state: 当前状态
            
        Returns:
            提取的关键信息
        """
        history = state.get("interview_history", [])
        if not history:
            return {}
        
        # 提取已回答的问题中的关键信息
        key_info = {}
        
        for entry in history:
            answer = entry.get("answer")
            if not answer or len(answer) < 30:  # 跳过太短的回答
                continue
            
            # 使用LLM提取关键信息
            try:
                extracted = self._extract_with_llm(
                    question=entry.get("question", ""),
                    answer=answer,
                    jd_content=state.get("jd_content", "")
                )
                if extracted:
                    iteration = entry.get("iteration", 0)
                    key_info[f"iteration_{iteration}"] = extracted
                    logger.debug(f"[记忆存储] 提取关键信息: iteration={iteration}, 信息长度={len(extracted)}")
            except Exception as e:
                logger.error(f"关键信息提取失败: {str(e)}")
        
        # 更新长期记忆
        self.long_term_memory.update(key_info)
        
        return key_info
    
    def _extract_with_llm(
        self,
        question: str,
        answer: str,
        jd_content: str
    ) -> Optional[str]:
        """使用LLM提取关键信息"""
        system_prompt = """# Role
你是一位信息提取专家，擅长从对话中提取关键信息。

# Task
从用户回答中提取与目标岗位相关的关键信息：
1. 量化数据（数字、百分比、指标）
2. 专业技能（技术栈、工具、方法）
3. 项目经验（项目名称、职责、成果）
4. 关键成就（奖项、认证、重要成果）

只返回提取的关键信息，不要添加其他内容。如果信息不够关键，返回空字符串。"""
        
        user_prompt = f"""问题：{question}
回答：{answer}
目标岗位：{jd_content[:300]}

请提取关键信息。"""
        
        try:
            response = llm_service.call_llm(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.3,
                seed=settings.LLM_SEED  # 使用固定seed保证相同内容提取相同关键信息
            )
            extracted = response.strip()
            
            # 如果提取的信息太短，可能不够关键
            if len(extracted) < 20:
                return None
            
            return extracted
        except Exception as e:
            logger.error(f"LLM提取关键信息失败: {str(e)}")
            return None
    
    def get_relevant_memory(
        self,
        current_question: str,
        state: ResumeTaskState
    ) -> str:
        """
        检索相关记忆（用于问题生成）
        
        Args:
            current_question: 当前要生成的问题（可能为空）
            state: 当前状态
            
        Returns:
            相关记忆摘要
        """
        # 从长期记忆中检索相关信息
        relevant_memories = []
        
        # 简单的关键词匹配（可以优化为语义相似度）
        if current_question:
            question_keywords = set(current_question.split()[:10])  # 取前10个词
        else:
            question_keywords = set()
        
        for key, value in self.long_term_memory.items():
            # 简单的关键词匹配
            value_keywords = set(value.split()[:10])
            if question_keywords and question_keywords.intersection(value_keywords):
                relevant_memories.append(f"- {value}")
            elif not question_keywords:
                # 如果没有当前问题，返回所有记忆
                relevant_memories.append(f"- {value}")
        
        if relevant_memories:
            result = "\n".join(relevant_memories[:3])  # 只返回前3条
            logger.debug(f"[记忆存储] 检索到 {len(relevant_memories)} 条相关记忆")
            return result
        
        return ""
    
    def clear_memory(self):
        """清空记忆（用于新任务）"""
        self.short_term_memory = []
        self.long_term_memory = {}
        logger.info("[记忆存储] 记忆已清空")
