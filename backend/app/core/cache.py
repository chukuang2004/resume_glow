#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Redis缓存配置模块
提供Redis连接管理和通用缓存操作
"""
import json
import redis
from typing import Optional, Any, Union
from app.core.config import settings
from app.core.logger import get_service_logger

logger = get_service_logger()


class Cache:
    """Redis缓存连接管理类"""
    
    def __init__(self):
        """初始化Redis连接"""
        self.redis_url: str = settings.REDIS_URL
        self.default_ttl: int = settings.STATE_TTL
        self._client: Optional[redis.Redis] = None
        self._connected: bool = False
    
    def connect(self) -> bool:
        """
        建立Redis连接
        
        Returns:
            bool: 连接是否成功
        """
        try:
            if self._client is None:
                self._client = redis.from_url(
                    self.redis_url,
                    decode_responses=True,
                    encoding='utf-8'
                )
            
            # 测试连接
            self._client.ping()
            self._connected = True
            logger.info(f"Redis连接成功: {self.redis_url}")
            return True
        except Exception as e:
            logger.error(f"Redis连接失败: {str(e)}")
            self._connected = False
            return False
    
    def disconnect(self):
        """关闭Redis连接"""
        if self._client:
            try:
                self._client.close()
                logger.info("Redis连接已关闭")
            except Exception as e:
                logger.error(f"关闭Redis连接失败: {str(e)}")
            finally:
                self._client = None
                self._connected = False
    
    def is_connected(self) -> bool:
        """检查是否已连接"""
        if not self._connected or self._client is None:
            return False
        try:
            self._client.ping()
            return True
        except Exception:
            self._connected = False
            return False
    
    def get(self, key: str) -> Optional[str]:
        """
        获取缓存值
        
        Args:
            key: 缓存键
            
        Returns:
            Optional[str]: 缓存值，不存在返回None
        """
        if not self.is_connected():
            if not self.connect():
                return None
        
        try:
            return self._client.get(key)
        except Exception as e:
            logger.error(f"获取缓存失败 [key={key}]: {str(e)}")
            return None
    
    def set(
        self, 
        key: str, 
        value: Union[str, dict, list], 
        ttl: Optional[int] = None
    ) -> bool:
        """
        设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存值（字符串、字典或列表）
            ttl: 过期时间（秒），None则使用默认TTL
            
        Returns:
            bool: 是否设置成功
        """
        if not self.is_connected():
            if not self.connect():
                return False
        
        try:
            # 如果value是字典或列表，转换为JSON字符串
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False)
            
            ttl = ttl if ttl is not None else self.default_ttl
            
            if ttl > 0:
                self._client.setex(key, ttl, value)
            else:
                self._client.set(key, value)
            
            logger.debug(f"缓存已设置 [key={key}, ttl={ttl}]")
            return True
        except Exception as e:
            logger.error(f"设置缓存失败 [key={key}]: {str(e)}")
            return False
    
    def delete(self, key: str) -> bool:
        """
        删除缓存
        
        Args:
            key: 缓存键
            
        Returns:
            bool: 是否删除成功
        """
        if not self.is_connected():
            if not self.connect():
                return False
        
        try:
            result = self._client.delete(key)
            logger.debug(f"缓存已删除 [key={key}]")
            return result > 0
        except Exception as e:
            logger.error(f"删除缓存失败 [key={key}]: {str(e)}")
            return False
    
    def exists(self, key: str) -> bool:
        """
        检查缓存是否存在
        
        Args:
            key: 缓存键
            
        Returns:
            bool: 是否存在
        """
        if not self.is_connected():
            if not self.connect():
                return False
        
        try:
            return self._client.exists(key) > 0
        except Exception as e:
            logger.error(f"检查缓存存在性失败 [key={key}]: {str(e)}")
            return False
    
    def get_json(self, key: str) -> Optional[Any]:
        """
        获取JSON格式的缓存值
        
        Args:
            key: 缓存键
            
        Returns:
            Optional[Any]: 解析后的JSON对象，不存在或解析失败返回None
        """
        value = self.get(key)
        if value is None:
            return None
        
        try:
            return json.loads(value)
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败 [key={key}]: {str(e)}")
            return None
    
    def set_json(
        self, 
        key: str, 
        value: Any, 
        ttl: Optional[int] = None
    ) -> bool:
        """
        设置JSON格式的缓存值
        
        Args:
            key: 缓存键
            value: 要缓存的对象（会被序列化为JSON）
            ttl: 过期时间（秒），None则使用默认TTL
            
        Returns:
            bool: 是否设置成功
        """
        try:
            json_str = json.dumps(value, ensure_ascii=False)
            return self.set(key, json_str, ttl)
        except Exception as e:
            logger.error(f"JSON序列化失败 [key={key}]: {str(e)}")
            return False
    
    def expire(self, key: str, ttl: int) -> bool:
        """
        设置缓存过期时间
        
        Args:
            key: 缓存键
            ttl: 过期时间（秒）
            
        Returns:
            bool: 是否设置成功
        """
        if not self.is_connected():
            if not self.connect():
                return False
        
        try:
            return self._client.expire(key, ttl)
        except Exception as e:
            logger.error(f"设置过期时间失败 [key={key}]: {str(e)}")
            return False
    
    def ttl(self, key: str) -> int:
        """
        获取缓存剩余过期时间
        
        Args:
            key: 缓存键
            
        Returns:
            int: 剩余秒数，-1表示永不过期，-2表示不存在
        """
        if not self.is_connected():
            if not self.connect():
                return -2
        
        try:
            return self._client.ttl(key)
        except Exception as e:
            logger.error(f"获取过期时间失败 [key={key}]: {str(e)}")
            return -2
    
    def keys(self, pattern: str = "*") -> list:
        """
        获取匹配模式的键列表
        
        Args:
            pattern: 匹配模式，默认"*"表示所有键
            
        Returns:
            list: 键列表
        """
        if not self.is_connected():
            if not self.connect():
                return []
        
        try:
            return list(self._client.keys(pattern))
        except Exception as e:
            logger.error(f"获取键列表失败 [pattern={pattern}]: {str(e)}")
            return []
    
    def clear_pattern(self, pattern: str) -> int:
        """
        清除匹配模式的所有键
        
        Args:
            pattern: 匹配模式
            
        Returns:
            int: 清除的键数量
        """
        keys = self.keys(pattern)
        count = 0
        for key in keys:
            if self.delete(key):
                count += 1
        logger.info(f"清除缓存 [pattern={pattern}, count={count}]")
        return count
    
    def __enter__(self):
        """上下文管理器入口"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.disconnect()
    
    @property
    def client(self) -> Optional[redis.Redis]:
        """获取Redis客户端实例（用于高级操作）"""
        if not self.is_connected():
            self.connect()
        return self._client


# 创建全局缓存实例
cache = Cache()
