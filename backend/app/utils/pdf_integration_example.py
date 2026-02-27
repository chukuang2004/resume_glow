#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF处理集成示例
展示如何在现有的file_processor中集成PDF处理功能
"""

from app.utils.pdf import pdf_processor, process_pdf_with_ocr
import logging

logger = logging.getLogger(__name__)

def enhanced_pdf_text_extraction(file_path: str) -> str:
    """
    增强的PDF文本提取，包含图片OCR
    
    Args:
        file_path: PDF文件路径
        
    Returns:
        提取的完整文本内容
    """
    try:
        # 使用PDF处理工具进行完整处理
        full_text, images_info = process_pdf_with_ocr(file_path)
        
        # 记录处理结果
        logger.info(f"PDF处理完成:")
        logger.info(f"  - 文本长度: {len(full_text)} 字符")
        logger.info(f"  - 提取图片: {len(images_info)} 个")
        
        # 统计OCR结果
        ocr_count = sum(1 for img in images_info if img.get('ocr_text'))
        if ocr_count > 0:
            logger.info(f"  - OCR识别: {ocr_count} 个图片")
        
        return full_text
        
    except Exception as e:
        logger.error(f"PDF处理失败: {e}")
        # 降级到纯文本提取
        try:
            return pdf_processor.extract_text(file_path)
        except Exception as fallback_error:
            logger.error(f"降级处理也失败: {fallback_error}")
            raise

def get_pdf_summary(file_path: str) -> dict:
    """
    获取PDF处理摘要信息
    
    Args:
        file_path: PDF文件路径
        
    Returns:
        处理摘要字典
    """
    try:
        # 获取PDF基本信息
        pdf_info = pdf_processor.get_pdf_info(file_path)
        
        # 提取文本和图片
        text = pdf_processor.extract_text(file_path)
        images = pdf_processor.extract_images(file_path)
        
        # 构建摘要
        summary = {
            "file_info": pdf_info,
            "text_length": len(text),
            "image_count": len(images),
            "has_images": len(images) > 0,
            "ocr_available": pdf_processor.tesseract_available
        }
        
        return summary
        
    except Exception as e:
        logger.error(f"获取PDF摘要失败: {e}")
        return {"error": str(e)}

# 使用示例
if __name__ == "__main__":
    # 测试文件路径
    test_pdf = "/data/langchain-project/resume_mate/backend/uploads/【西班牙语翻译实习生 _ 上海150-200元_天】罗润博 一年以内.pdf"
    
    print("=== PDF处理集成示例 ===")
    
    # 1. 增强文本提取
    print("\n1. 增强文本提取:")
    try:
        text = enhanced_pdf_text_extraction(test_pdf)
        print(f"提取文本长度: {len(text)} 字符")
        print(f"前200字符: {text[:200]}...")
    except Exception as e:
        print(f"文本提取失败: {e}")
    
    # 2. 获取处理摘要
    print("\n2. 处理摘要:")
    try:
        summary = get_pdf_summary(test_pdf)
        for key, value in summary.items():
            print(f"  {key}: {value}")
    except Exception as e:
        print(f"获取摘要失败: {e}")