"""Redis状态管理服务"""
from typing import Optional
from app.core.config import settings
from app.core.cache import cache
from app.models.state import ResumeTaskState
from app.utils.exceptions import StateNotFoundError
from app.core.logger import logger


class RedisService:
    """Redis服务 - 基于core.cache的简历任务状态管理"""
    
    def __init__(self):
        """初始化Redis服务"""
        # 确保缓存连接已建立
        if not cache.is_connected():
            if not cache.connect():
                logger.warning("Redis连接未建立，将在首次使用时尝试连接")
    
    def _get_key(self, thread_id: str) -> str:
        """生成Redis key"""
        return f"resume:task:{thread_id}"
    
    def save_state(self, state: ResumeTaskState) -> bool:
        """
        保存状态到Redis
        
        Args:
            state: 简历任务状态
            
        Returns:
            bool: 是否保存成功
        """
        try:
            key = self._get_key(state["thread_id"])
            # 使用cache的set_json方法，自动处理JSON序列化和TTL
            success = cache.set_json(key, state, ttl=settings.STATE_TTL)
            if success:
                logger.debug(f"状态已保存: {state['thread_id']}")
            return success
        except Exception as e:
            logger.error(f"保存状态失败: {str(e)}")
            return False
    
    def get_state(self, thread_id: str) -> Optional[ResumeTaskState]:
        """
        从Redis获取状态
        
        Args:
            thread_id: 任务ID
            
        Returns:
            Optional[ResumeTaskState]: 状态对象，不存在返回None
        """
        try:
            key = self._get_key(thread_id)
            # 使用cache的get_json方法，自动处理JSON反序列化
            state_dict = cache.get_json(key)
            if not state_dict:
                return None
            return ResumeTaskState(**state_dict)
        except Exception as e:
            logger.error(f"获取状态失败: {str(e)}")
            return None
    
    def update_user_answer(self, thread_id: str, answer: str) -> bool:
        """
        更新用户回答
        
        Args:
            thread_id: 任务ID
            answer: 用户回答内容
            
        Returns:
            bool: 是否更新成功
        """
        try:
            state = self.get_state(thread_id)
            if not state:
                raise StateNotFoundError(thread_id)
            
            # 追加回答
            state["user_answers"].append(answer)
            state["current_question"] = None
            state["status"] = "DIAGNOSING"  # 重新进入诊断状态
            
            # 保存更新后的状态
            return self.save_state(state)
        except StateNotFoundError:
            raise
        except Exception as e:
            logger.error(f"更新用户回答失败: {str(e)}")
            return False
    
    def delete_state(self, thread_id: str) -> bool:
        """
        删除状态
        
        Args:
            thread_id: 任务ID
            
        Returns:
            bool: 是否删除成功
        """
        try:
            key = self._get_key(thread_id)
            success = cache.delete(key)
            if success:
                logger.debug(f"状态已删除: {thread_id}")
            return success
        except Exception as e:
            logger.error(f"删除状态失败: {str(e)}")
            return False
    
    def exists(self, thread_id: str) -> bool:
        """
        检查状态是否存在
        
        Args:
            thread_id: 任务ID
            
        Returns:
            bool: 是否存在
        """
        key = self._get_key(thread_id)
        return cache.exists(key)


# 全局Redis服务实例
redis_service = RedisService()
