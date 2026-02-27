#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
岗位类型识别服务
"""
import time
from typing import Optional
from app.services.llm_service import llm_service
from app.core.config import settings
from app.core.logger import logger

# 岗位类型识别 Prompt
JOB_CATEGORY_SYSTEM_PROMPT = """你是一位专业的HR专家，擅长分析岗位描述并识别岗位类型。

请仔细分析岗位描述，从以下类型中选择最匹配的一个：
- 技术：软件开发、系统架构、运维、测试、算法工程师等
- 翻译：翻译、口译、本地化、语言服务等
- 销售：销售、商务、客户经理、业务拓展等
- 市场：市场、营销、推广、品牌、PR等
- 设计：UI/UX设计、平面设计、视觉设计等
- 产品：产品经理、产品运营、产品设计等
- 运营：运营、内容运营、用户运营、社区运营等
- 其他：不属于以上类型的其他岗位

只返回类型名称，不要返回其他内容。"""

JOB_CATEGORY_USER_PROMPT_TEMPLATE = """请分析以下岗位描述，识别岗位类型。

岗位描述：
{jd_content}

请从以下类型中选择最匹配的一个：技术、翻译、销售、市场、设计、产品、运营、其他

只返回类型名称。"""

# 有效的岗位类型列表
VALID_CATEGORIES = ["技术", "翻译", "销售", "市场", "设计", "产品", "运营", "其他"]


def identify_job_category(jd_content: str) -> Optional[str]:
    """
    识别岗位类型
    
    Args:
        jd_content: 岗位描述内容
        
    Returns:
        Optional[str]: 岗位类型，识别失败返回"其他"
    """
    if not jd_content or not jd_content.strip():
        return "其他"
    
    try:
        user_prompt = JOB_CATEGORY_USER_PROMPT_TEMPLATE.format(jd_content=jd_content)
        response = llm_service.call_llm(
            system_prompt=JOB_CATEGORY_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.3,
            seed=settings.LLM_SEED  # 使用固定seed保证相同JD识别出相同岗位类型
        )
        
        # 清理响应，提取类型
        category = response.strip()
        category = category.replace("岗位类型：", "").replace("类型：", "").strip()
        category = category.replace("。", "").replace(".", "").strip()
        
        # 验证类型是否有效
        if category in VALID_CATEGORIES:
            logger.info(f"[岗位识别] 识别成功: {category}")
            return category
        else:
            logger.warning(f"[岗位识别] 无法识别: {category}，使用默认值'其他'")
            return "其他"
            
    except Exception as e:
        logger.error(f"[岗位识别] 识别失败: {str(e)}")
        return "其他"


def get_category_keywords() -> dict:
    """
    获取岗位类型关键词（用于快速匹配，作为后备方案）
    
    Returns:
        dict: 岗位类型到关键词列表的映射
    """
    return {
        "技术": ["开发", "工程师", "程序员", "架构", "算法", "运维", "测试", "后端", "前端", "全栈"],
        "翻译": ["翻译", "口译", "本地化", "语言服务", "笔译", "同传"],
        "销售": ["销售", "商务", "客户经理", "业务拓展", "BD", "客户开发"],
        "市场": ["市场", "营销", "推广", "品牌", "PR", "市场推广", "市场营销"],
        "设计": ["设计", "UI", "UX", "视觉设计", "平面设计", "交互设计"],
        "产品": ["产品经理", "产品运营", "产品设计", "PM"],
        "运营": ["运营", "内容运营", "用户运营", "社区运营", "活动运营"],
    }


def identify_job_category_by_keywords(jd_content: str) -> Optional[str]:
    """
    通过关键词匹配识别岗位类型（快速后备方案）
    
    Args:
        jd_content: 岗位描述内容
        
    Returns:
        Optional[str]: 岗位类型，未匹配到返回None
    """
    jd_lower = jd_content.lower()
    keywords_map = get_category_keywords()
    
    # 统计每个类型的关键词匹配数
    category_scores = {}
    for category, keywords in keywords_map.items():
        score = sum(1 for keyword in keywords if keyword.lower() in jd_lower)
        if score > 0:
            category_scores[category] = score
    
    if category_scores:
        best_category = max(category_scores.items(), key=lambda x: x[1])[0]
        logger.info(f"[岗位识别] 关键词匹配: {best_category}")
        return best_category
    
    return None
