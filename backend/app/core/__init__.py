"""核心模块：配置、日志、数据库、缓存等基础功能"""
from app.core.config import settings
from app.core.logger import (
    setup_logger,
    get_api_logger,
    get_service_logger,
    get_database_logger,
    logger
)
from app.core.cache import cache, Cache
from app.core.db import db, Database

__all__ = [
    "settings",
    "setup_logger",
    "get_api_logger",
    "get_service_logger",
    "get_database_logger",
    "logger",
    "cache",
    "Cache",
    "db",
    "Database",
]
