#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日志配置模块
"""
import logging
import sys
from pathlib import Path
from datetime import datetime
from app.core.config import settings


def setup_logger(name: str = None, level: str = None) -> logging.Logger:
    """
    设置日志记录器
    
    Args:
        name: 日志记录器名称
        level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)，如果为None则使用配置中的LOG_LEVEL
    
    Returns:
        logging.Logger: 配置好的日志记录器
    """
    # 创建日志记录器
    logger = logging.getLogger(name or __name__)
    
    # 避免重复添加处理器
    if logger.handlers:
        return logger
    
    # 设置日志级别（优先使用参数，否则使用配置）
    log_level_str = level or settings.LOG_LEVEL
    log_level = getattr(logging, log_level_str.upper(), logging.INFO)
    logger.setLevel(log_level)
    
    # 创建日志目录（使用配置中的LOG_DIR）
    log_dir = Path(settings.LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # 创建格式化器
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 文件处理器 - 所有日志
    all_log_file = log_dir / f"app_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.FileHandler(all_log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # 错误日志文件处理器
    error_log_file = log_dir / f"error_{datetime.now().strftime('%Y%m%d')}.log"
    error_handler = logging.FileHandler(error_log_file, encoding='utf-8')
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    logger.addHandler(error_handler)
    
    return logger


def get_api_logger() -> logging.Logger:
    """获取API日志记录器"""
    return setup_logger("api", "INFO")


def get_service_logger() -> logging.Logger:
    """获取服务日志记录器"""
    return setup_logger("service", "INFO")


def get_database_logger() -> logging.Logger:
    """获取数据库日志记录器"""
    return setup_logger("database", "INFO")


def log_request(logger: logging.Logger, method: str, path: str, params: dict = None):
    """记录请求日志"""
    logger.info(f"=== {method} {path} 请求开始 ===")
    if params:
        for key, value in params.items():
            logger.info(f"请求参数 - {key}: {value}")


def log_response(logger: logging.Logger, status_code: int, response_data: dict = None):
    """记录响应日志"""
    logger.info(f"响应状态码: {status_code}")
    if response_data:
        logger.info(f"响应数据: {response_data}")
    logger.info("=== 请求处理完成 ===")


def log_error(logger: logging.Logger, error: Exception, context: str = None):
    """记录错误日志"""
    error_msg = f"错误发生"
    if context:
        error_msg += f" - 上下文: {context}"
    logger.error(f"{error_msg}: {str(error)}", exc_info=True)


# 创建默认日志记录器
logger = setup_logger("resume_glow")
