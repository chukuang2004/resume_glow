"""文件解析服务"""
import os
import re
from pathlib import Path
from typing import Optional
import pdfplumber
from docx import Document
from app.utils.exceptions import FileParseError
from app.core.logger import logger

# 尝试导入增强的PDF处理模块
try:
    from app.utils.pdf import pdf_processor, process_pdf_with_ocr
    PYMUPDF_AVAILABLE = True
    logger.info("PyMuPDF PDF处理器已加载")
except ImportError as e:
    PYMUPDF_AVAILABLE = False
    logger.warning(f"PyMuPDF PDF处理器加载失败: {e}，将使用pdfplumber作为备选")


class FileParser:
    """文件解析器"""
    
    @staticmethod
    def _validate_content_quality(text: str, file_type: str) -> None:
        """
        验证提取内容的质量
        抛出 FileParseError 如果内容看起来是乱码或无效
        """
        if not text or not text.strip():
            raise FileParseError(
                f"{file_type.upper()}文件内容为空，请检查文件是否包含有效文本内容。"
            )
        
        # 1. 长度检查 - 正常简历至少应该有100个字符
        stripped_text = text.strip()
        if len(stripped_text) < 100:
            raise FileParseError(
                f"提取的简历内容过短（仅{len(stripped_text)}字符），可能是扫描件或图片PDF。"
                f"请使用可复制的文本型PDF（从Word另存为PDF），而非扫描图片生成的PDF。"
            )
        
        # 2. 可读性检查 - 正常文本应该包含汉字或常见英文单词
        # 检查中文字符（\u4e00-\u9fff）
        has_chinese = bool(re.search(r'[\u4e00-\u9fff]', text))
        # 检查英文单词（至少3个字母的单词）
        has_english = bool(re.search(r'[a-zA-Z]{3,}', text))
        
        if not (has_chinese or has_english):
            raise FileParseError(
                f"无法从文件中提取有效文本内容（未识别到中文或英文）。"
                f"这通常是因为文件是扫描件、图片或包含非文本内容。"
                f"建议：1) 使用Word另存为PDF 2) 使用OCR软件转换后再上传 3) 上传DOCX/TXT格式"
            )
        
        # 3. 乱码检查 - 计算可读字符比例
        readable_chars = len(re.findall(r'[\u4e00-\u9fffa-zA-Z0-9\s\.,;:!?\-@/\\()\[\]{}]', text))
        total_chars = len(text)
        if total_chars > 0 and readable_chars / total_chars < 0.3:
            raise FileParseError(
                f"文件内容识别率过低（可能为乱码），请检查文件是否为有效的文本型文件。"
                f"如果PDF是扫描件，请先使用OCR工具转换。"
            )
    
    @staticmethod
    def parse_file(file_path: str, file_type: str) -> str:
        """
        解析文件并提取文本
        
        Args:
            file_path: 文件路径
            file_type: 文件类型 (pdf, docx, txt)
            
        Returns:
            提取的文本内容
            
        Raises:
            FileParseError: 文件解析失败
        """
        try:
            if file_type == "pdf":
                return FileParser._parse_pdf(file_path)
            elif file_type == "docx":
                return FileParser._parse_docx(file_path)
            elif file_type == "txt":
                return FileParser._parse_txt(file_path)
            else:
                raise FileParseError(f"不支持的文件类型: {file_type}")
        except Exception as e:
            logger.error(f"文件解析失败: {str(e)}")
            raise FileParseError(f"文件解析失败: {str(e)}")
    
    @staticmethod
    def _analyze_pdf_images(file_path: str) -> tuple:
        """
        分析PDF中的图片，检测哪些图片包含文字内容
        
        Returns:
            tuple: (包含文字的图片数量, 不包含文字的图片数量, 最佳OCR结果)
        """
        if not PYMUPDF_AVAILABLE or not pdf_processor.tesseract_available:
            return 0, 0, ""
        
        try:
            import fitz
            from PIL import Image
            import io
            
            doc = fitz.open(file_path)
            text_images = 0
            non_text_images = 0
            best_ocr_text = ""
            
            for page_num, page in enumerate(doc):
                image_list = page.get_images(full=True)
                
                for img_index, img in enumerate(image_list):
                    try:
                        xref = img[0]
                        base_image = doc.extract_image(xref)
                        image_bytes = base_image["image"]
                        
                        # 跳过太小的图片（可能是图标、水印）
                        if len(image_bytes) < 10 * 1024:  # 小于10KB
                            continue
                        
                        # 尝试OCR识别
                        image = Image.open(io.BytesIO(image_bytes))
                        ocr_text = pdf_processor.ocr_image_from_pil(image, lang='chi_sim+eng')
                        
                        # 检查OCR结果是否包含有效文字
                        has_chinese = bool(re.search(r'[\u4e00-\u9fff]', ocr_text))
                        has_english = bool(re.search(r'[a-zA-Z]{3,}', ocr_text))
                        is_valid_text = len(ocr_text.strip()) >= 50 and (has_chinese or has_english)
                        
                        if is_valid_text:
                            text_images += 1
                            logger.info(f"页面{page_num+1}图片{img_index+1}: 包含文字 ({len(ocr_text)}字符)")
                            
                            # 保留最长的OCR结果
                            if len(ocr_text) > len(best_ocr_text):
                                best_ocr_text = ocr_text
                        else:
                            non_text_images += 1
                            logger.debug(f"页面{page_num+1}图片{img_index+1}: 不包含有效文字 ({len(ocr_text)}字符)")
                        
                    except Exception as e:
                        logger.debug(f"分析页面{page_num+1}图片{img_index+1}失败: {e}")
                        continue
            
            doc.close()
            
            if text_images > 0:
                logger.info(f"PDF图片分析完成: {text_images}个图片包含文字, {non_text_images}个不包含")
            
            return text_images, non_text_images, best_ocr_text
            
        except Exception as e:
            logger.warning(f"分析PDF图片失败: {e}")
            return 0, 0, ""
    
    @staticmethod
    def _parse_pdf(file_path: str) -> str:
        """
        解析PDF文件
        
        策略：
        1. 先用 PyMuPDF 提取文本层
        2. 分析PDF中的图片，检测哪些包含文字内容
        3. 如果文本层质量差但图片包含文字，使用OCR结果
        4. 选择质量最好的结果返回
        5. 如果都失败，降级到 pdfplumber
        """
        best_text = ""
        best_source = ""
        
        # 步骤1：分析PDF图片（检测是否包含文字）
        text_image_count, _, ocr_from_analysis = "", "", ""
        if PYMUPDF_AVAILABLE and pdf_processor.tesseract_available:
            text_image_count, _, ocr_from_analysis = FileParser._analyze_pdf_images(file_path)
            if text_image_count > 0:
                logger.info(f"检测到{text_image_count}个图片包含文字内容")
                best_text = ocr_from_analysis
                best_source = "图片OCR分析"
        
        # 步骤2：使用 PyMuPDF 提取文本层
        if PYMUPDF_AVAILABLE:
            try:
                text = pdf_processor.extract_text(file_path)
                logger.info(f"PyMuPDF文本层提取完成: {len(text)} 字符")
                
                # 检查文本层质量
                try:
                    FileParser._validate_content_quality(text, "pdf")
                    # 文本层质量良好
                    if len(text) > len(best_text):
                        best_text = text
                        best_source = "PyMuPDF文本层"
                        logger.info("PyMuPDF文本层质量良好，优先使用")
                except FileParseError as e:
                    # 文本层质量差，但已经有OCR结果则忽略
                    logger.warning(f"PyMuPDF文本层质量不佳: {e}")
                    if not best_text:
                        # 没有OCR结果，尝试完整OCR流程
                        logger.info("尝试完整OCR流程...")
                        try:
                            full_text, images_info = process_pdf_with_ocr(file_path)
                            FileParser._validate_content_quality(full_text, "pdf")
                            best_text = full_text
                            best_source = "完整OCR"
                        except:
                            pass
                        
            except Exception as e:
                logger.error(f"PyMuPDF处理失败: {e}")
        
        # 步骤3：如果已有好结果，直接返回
        if best_text:
            logger.info(f"使用最佳结果（来源: {best_source}），长度: {len(best_text)} 字符")
            # 最后验证一次
            try:
                FileParser._validate_content_quality(best_text, "pdf")
                return best_text
            except FileParseError:
                # 如果最佳结果也不合格，继续降级
                pass
        
        # 步骤4：降级到 pdfplumber
        logger.info("使用pdfplumber作为备选方案")
        try:
            text_content = []
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        text_content.append(text)
            
            result = "\n".join(text_content)
            logger.info(f"pdfplumber解析完成: {len(result)} 字符")
            
            # 验证内容质量
            FileParser._validate_content_quality(result, "pdf")
            return result
            
        except FileParseError:
            # 如果 pdfplumber 也失败，返回之前最好的结果（即使质量不完美）
            if best_text:
                logger.warning(f"pdfplumber也失败了，返回之前最好的结果（来源: {best_source}）")
                return best_text
            raise
        except Exception as e:
            if best_text:
                logger.warning(f"pdfplumber失败，返回之前结果: {e}")
                return best_text
            raise FileParseError(f"PDF解析失败: {str(e)}")
    
    @staticmethod
    def _parse_docx(file_path: str) -> str:
        """解析DOCX文件"""
        try:
            doc = Document(file_path)
            paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
            result = "\n".join(paragraphs)
            
            # 验证内容质量（长度、可读性、乱码检查）
            FileParser._validate_content_quality(result, "docx")
            
            return result
        except FileParseError:
            raise
        except Exception as e:
            raise FileParseError(f"DOCX解析失败: {str(e)}")
    
    @staticmethod
    def _parse_txt(file_path: str) -> str:
        """解析TXT文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # 验证内容质量（长度、可读性、乱码检查）
            FileParser._validate_content_quality(content, "txt")
            
            return content
        except FileParseError:
            raise
        except UnicodeDecodeError:
            # 尝试其他编码
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    content = f.read()
                    
                # 验证内容质量（长度、可读性、乱码检查）
                FileParser._validate_content_quality(content, "txt")
                
                return content
            except FileParseError:
                raise
            except Exception as e:
                raise FileParseError(f"TXT解析失败（GBK编码）: {str(e)}")
        except Exception as e:
            raise FileParseError(f"TXT解析失败: {str(e)}")
    
    @staticmethod
    def get_file_type(filename: str) -> str:
        """根据文件名获取文件类型"""
        ext = Path(filename).suffix.lower()
        if ext == ".pdf":
            return "pdf"
        elif ext == ".docx":
            return "docx"
        elif ext == ".txt":
            return "txt"
        else:
            raise FileParseError(f"不支持的文件格式: {ext}")
    
    @staticmethod
    def save_uploaded_file(file_content: bytes, filename: str, upload_dir: str) -> str:
        """保存上传的文件"""
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, filename)
        with open(file_path, 'wb') as f:
            f.write(file_content)
        return file_path
