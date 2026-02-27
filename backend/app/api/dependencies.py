"""API依赖注入"""
from app.services.redis_service import redis_service


def get_redis_service():
    """获取Redis服务"""
    return redis_service
