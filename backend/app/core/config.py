#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用配置
所有配置项都可以通过环境变量或.env文件设置
"""
import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用设置"""
    
    # 应用配置
    APP_NAME: str = Field(default="Resume Glow API", description="应用名称")
    APP_VERSION: str = Field(default="1.0.0", description="应用版本")
    DEBUG: bool = Field(default=False, description="调试模式")
    
    # 服务器配置
    HOST: str = Field(default="0.0.0.0", description="服务器监听地址")
    PORT: int = Field(default=8000, description="服务器监听端口")
    
    # Redis配置
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis连接URL"
    )
    STATE_TTL: int = Field(
        default=86400,
        description="状态过期时间（秒），默认24小时"
    )
    
    # LLM配置
    LLM_PROVIDER: str = Field(
        default="openai",
        description="LLM提供商：openai, anthropic, siliconflow"
    )
    OPENAI_API_KEY: Optional[str] = Field(
        default=None,
        description="OpenAI API密钥"
    )
    ANTHROPIC_API_KEY: Optional[str] = Field(
        default=None,
        description="Anthropic API密钥"
    )
    SILICONFLOW_API_KEY: Optional[str] = Field(
        default=None,
        description="SiliconFlow API密钥"
    )
    SILICONFLOW_BASE_URL: str = Field(
        default="https://api.siliconflow.cn/v1",
        description="SiliconFlow API基础URL"
    )
    LLM_MODEL: str = Field(
        default="gpt-4o",
        description="LLM模型名称"
    )
    LLM_TEMPERATURE: float = Field(
        default=0.7,
        description="LLM温度参数"
    )
    LLM_SEED: Optional[int] = Field(
        default=42,
        description="LLM随机种子（用于保证输出稳定性），None表示不使用seed，默认42用于润色场景保证输出一致性"
    )
    LLM_TIMEOUT: int = Field(
        default=60,
        description="LLM调用超时时间（秒），默认60秒"
    )
    
    # 文件配置
    UPLOAD_DIR: str = Field(
        default="./uploads",
        description="文件上传目录"
    )
    MAX_FILE_SIZE: int = Field(
        default=5242880,  # 5MB
        description="最大文件大小（字节）"
    )
    
    # 工作流配置
    SCORE_THRESHOLD: int = Field(
        default=80,
        description="分数阈值，达到此分数后进入润色阶段"
    )
    MAX_ITERATIONS: int = Field(
        default=2,
        description="最大采访轮次"
    )
    MAX_INTERVIEW_HISTORY_ENTRIES: int = Field(
        default=5,
        description="历史对话最大保留条数（只保留最近N轮对话）"
    )
    MAX_INTERVIEW_HISTORY_LENGTH: int = Field(
        default=2000,
        description="历史对话最大字符数（超过此长度将截断）"
    )
    
    # 策略引擎配置
    ENABLE_STRATEGY_ENGINE: bool = Field(
        default=True,
        description="是否启用策略引擎（默认启用）"
    )
    
    # 智能追问配置
    ENABLE_FOLLOWUP: bool = Field(
        default=True,
        description="是否启用智能追问（默认启用）"
    )
    FOLLOWUP_THRESHOLD: float = Field(
        default=0.6,
        description="追问阈值（回答完整度低于此值才追问，暂未使用）"
    )
    MAX_FOLLOWUP_DEPTH: int = Field(
        default=2,
        description="最大追问深度（同一问题的追问次数，暂未使用）"
    )
    
    # 上下文记忆配置
    ENABLE_CONTEXT_MEMORY: bool = Field(
        default=True,
        description="是否启用上下文记忆（默认启用）"
    )
    MAX_CONTEXT_LENGTH: int = Field(
        default=5000,
        description="最大上下文长度（字符数）"
    )
    MEMORY_EXTRACTION_INTERVAL: int = Field(
        default=2,
        description="关键信息提取间隔（每N轮提取一次）"
    )
    
    # 用户画像分析配置
    ENABLE_USER_PROFILE: bool = Field(
        default=True,
        description="是否启用用户画像分析（默认启用）"
    )
    PROFILE_ANALYSIS_TEMPERATURE: float = Field(
        default=0.3,
        description="用户画像分析的温度参数（默认0.3，保证分析稳定性）"
    )
    
    # 润色节点配置
    POLISHING_ENABLE_STRICT_MODE: bool = Field(
        default=True,
        description="是否启用严格模式（禁止编造数据，默认启用）"
    )
    POLISHING_REQUIRE_DATA_SOURCE: bool = Field(
        default=True,
        description="是否要求标注数据来源（默认启用）"
    )
    POLISHING_FALLBACK_ON_VALIDATION_FAIL: bool = Field(
        default=True,
        description="验证失败时是否回退到原始简历（默认启用）"
    )
    
    # 日志配置
    LOG_DIR: str = Field(
        default="./logs",
        description="日志文件目录"
    )
    LOG_LEVEL: str = Field(
        default="INFO",
        description="日志级别：DEBUG, INFO, WARNING, ERROR, CRITICAL"
    )
    UVICORN_ACCESS_LOG: bool = Field(
        default=False,
        description="是否启用 uvicorn 访问日志（默认关闭）"
    )
    
    # 数据库配置（预留，用于将来的PostgreSQL支持）
    DATABASE_URL: Optional[str] = Field(
        default=None,
        description="数据库连接URL（PostgreSQL等）"
    )
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"


# 创建全局设置实例
settings = Settings()
