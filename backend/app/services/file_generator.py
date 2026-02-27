"""文件生成服务"""
import os
import re
from io import BytesIO
from typing import List, Tuple
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from app.core.logger import logger


class FileGenerator:
    """文件生成器"""
    
    # 使用类变量，确保字体只注册一次
    _font_registered = False
    _chinese_font_name = 'Helvetica'
    
    def __init__(self):
        """初始化文件生成器"""
        if not FileGenerator._font_registered:
            FileGenerator._register_fonts()
            FileGenerator._font_registered = True
        self.chinese_font_name = FileGenerator._chinese_font_name
    
    @staticmethod
    def _register_fonts():
        """注册中文字体"""
        FileGenerator._chinese_font_name = 'Helvetica'  # 默认字体（不支持中文）
        
        try:
            # 尝试注册常见中文字体（按优先级排序）
            font_paths = [
                # Linux常见字体（使用find命令查找）
                '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',  # 文泉驿微米黑
                '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',  # 文泉驿正黑
                '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',  # Noto Sans CJK
                '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttf',  # Noto Sans CJK (TTF格式)
                '/usr/share/fonts/truetype/arphic/uming.ttc',  # AR PL UMing
                '/usr/share/fonts/truetype/arphic/ukai.ttc',  # AR PL UKai
                '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',  # DejaVu Sans（不支持中文，但作为备选）
                # 尝试查找系统中的中文字体
                '/usr/share/fonts/truetype/wqy/wqy-microhei.ttf',
                '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttf',
                # macOS字体
                '/System/Library/Fonts/PingFang.ttc',
                '/System/Library/Fonts/STHeiti Light.ttc',
                '/System/Library/Fonts/STSong.ttc',
                '/Library/Fonts/Microsoft/Microsoft YaHei.ttf',  # macOS上的微软雅黑
                # Windows字体
                'C:/Windows/Fonts/simsun.ttc',  # 宋体
                'C:/Windows/Fonts/simhei.ttf',  # 黑体
                'C:/Windows/Fonts/msyh.ttc',  # 微软雅黑
                'C:/Windows/Fonts/msyhbd.ttf',  # 微软雅黑 Bold
                'C:/Windows/Fonts/simkai.ttf',  # 楷体
            ]
            
            # 尝试使用find命令查找字体（Linux系统）
            if os.path.exists('/usr/share/fonts'):
                try:
                    import subprocess
                    # 查找wqy字体
                    result = subprocess.run(
                        ['find', '/usr/share/fonts', '-name', '*wqy*', '-type', 'f'],
                        capture_output=True,
                        text=True,
                        timeout=2
                    )
                    if result.returncode == 0 and result.stdout.strip():
                        found_fonts = result.stdout.strip().split('\n')
                        font_paths = found_fonts[:3] + font_paths  # 将找到的字体放在前面
                    
                    # 查找noto字体
                    result = subprocess.run(
                        ['find', '/usr/share/fonts', '-name', '*noto*cjk*', '-type', 'f'],
                        capture_output=True,
                        text=True,
                        timeout=2
                    )
                    if result.returncode == 0 and result.stdout.strip():
                        found_fonts = result.stdout.strip().split('\n')
                        font_paths = found_fonts[:2] + font_paths  # 将找到的字体放在前面
                except Exception as e:
                    logger.debug(f"查找字体失败: {str(e)}")
            
            for font_path in font_paths:
                try:
                    if os.path.exists(font_path):
                        # 对于.ttc文件，尝试指定字体索引（通常0是常规字体）
                        if font_path.endswith('.ttc'):
                            # TTC文件可能包含多个字体，尝试索引0
                            try:
                                # 先尝试使用subfontIndex参数（reportlab 3.6+支持）
                                pdfmetrics.registerFont(TTFont('ChineseFont', font_path, subfontIndex=0))
                                # 验证字体是否注册成功
                                if 'ChineseFont' in pdfmetrics.getRegisteredFontNames():
                                    FileGenerator._chinese_font_name = 'ChineseFont'
                                    logger.info(f"成功注册中文字体 (TTC索引0): {font_path}")
                                    return
                            except TypeError:
                                # 如果subfontIndex参数不支持，尝试不指定索引
                                try:
                                    pdfmetrics.registerFont(TTFont('ChineseFont', font_path))
                                    if 'ChineseFont' in pdfmetrics.getRegisteredFontNames():
                                        FileGenerator._chinese_font_name = 'ChineseFont'
                                        logger.info(f"成功注册中文字体 (TTC无索引): {font_path}")
                                        return
                                except Exception as e2:
                                    logger.debug(f"字体注册失败 {font_path} (TTC无索引): {str(e2)}")
                                    continue
                            except Exception as e1:
                                # 其他错误，尝试不指定索引
                                try:
                                    pdfmetrics.registerFont(TTFont('ChineseFont', font_path))
                                    if 'ChineseFont' in pdfmetrics.getRegisteredFontNames():
                                        FileGenerator._chinese_font_name = 'ChineseFont'
                                        logger.info(f"成功注册中文字体 (TTC异常后重试): {font_path}")
                                        return
                                except Exception as e2:
                                    logger.debug(f"字体注册失败 {font_path} (TTC异常后重试): {str(e1)}, {str(e2)}")
                                    continue
                        else:
                            # TTF文件直接注册
                            pdfmetrics.registerFont(TTFont('ChineseFont', font_path))
                            # 验证字体是否注册成功
                            if 'ChineseFont' in pdfmetrics.getRegisteredFontNames():
                                FileGenerator._chinese_font_name = 'ChineseFont'
                                logger.info(f"成功注册中文字体: {font_path}")
                                return
                            else:
                                logger.debug(f"字体注册后验证失败: {font_path}")
                                continue
                except Exception as e:
                    logger.debug(f"字体注册失败 {font_path}: {str(e)}")
                    continue
            
            # 如果所有字体都失败，抛出异常而不是使用不支持中文的字体
            error_msg = "未找到可用的中文字体，PDF生成将出现乱码。请安装中文字体（如：sudo apt-get install fonts-wqy-microhei）"
            logger.error(error_msg)
            # 不抛出异常，而是使用默认字体，但记录严重警告
            
        except Exception as e:
            logger.error(f"字体注册过程出错: {str(e)}")
    
    def _parse_markdown(self, content: str) -> List[Tuple[str, str]]:
        """
        解析Markdown内容为结构化数据
        
        Returns:
            List[Tuple[type, content]]: [(类型, 内容), ...]
            类型: 'h1', 'h2', 'h3', 'h4', 'p', 'ul', 'ol', 'hr', 'spacer'
        """
        if not content:
            return []
        
        lines = content.split('\n')
        result = []
        i = 0
        
        while i < len(lines):
            line = lines[i]
            original_line = line
            line_stripped = line.strip()
            
            # 空行处理：添加spacer，但连续空行只添加一个
            if not line_stripped:
                # 如果上一个元素不是spacer，添加一个spacer
                if not result or result[-1][0] != 'spacer':
                    result.append(('spacer', ''))
                i += 1
                continue
            
            # 标题（按顺序检查，从多到少，必须从行首开始）
            # 注意：允许前导空格，但标题标记必须在行首或紧跟在空格后
            # 空格是可选的（LLM可能输出###标题或### 标题）
            if re.match(r'^#{4}\s*', line_stripped):
                result.append(('h4', re.sub(r'^#{4}\s*', '', line_stripped).strip()))
                i += 1
                continue
            elif re.match(r'^###\s*', line_stripped):
                result.append(('h3', re.sub(r'^###\s*', '', line_stripped).strip()))
                i += 1
                continue
            elif re.match(r'^##\s*', line_stripped):
                result.append(('h2', re.sub(r'^##\s*', '', line_stripped).strip()))
                i += 1
                continue
            elif re.match(r'^#\s*', line_stripped):
                result.append(('h1', re.sub(r'^#\s*', '', line_stripped).strip()))
                i += 1
                continue
            
            # 无序列表（支持 - 和 *，允许前导空格）
            if re.match(r'^\s*[-*]\s+', line):
                items = []
                # 获取当前缩进级别
                current_indent = len(line) - len(line.lstrip())
                # 提取第一个列表项
                item_text = re.sub(r'^\s*[-*]\s+', '', line).strip()
                if item_text:
                    items.append(item_text)
                
                i += 1
                # 收集连续列表项
                while i < len(lines):
                    next_line = lines[i]
                    next_stripped = next_line.strip()
                    
                    # 空行：如果是单个空行，继续；如果是多个空行，结束列表
                    if not next_stripped:
                        i += 1
                        # 检查下一个非空行是否是列表项
                        if i < len(lines):
                            peek_line = lines[i]
                            peek_stripped = peek_line.strip()
                            if peek_stripped and re.match(r'^\s*[-*]\s+', peek_line):
                                # 下一个是列表项，继续
                                continue
                        # 否则结束列表
                        break
                    
                    # 检查是否是列表项
                    if re.match(r'^\s*[-*]\s+', next_line):
                        next_indent = len(next_line) - len(next_line.lstrip())
                        # 如果是同一层级或子层级（缩进更多），都收集
                        if next_indent >= current_indent - 2:  # 允许2个字符的差异
                            item_text = re.sub(r'^\s*[-*]\s+', '', next_line).strip()
                            if item_text:
                                items.append(item_text)
                            i += 1
                            continue
                        else:
                            # 缩进减少，可能是新列表，结束当前列表
                            break
                    
                    # 检查是否是其他Markdown元素
                    if (re.match(r'^#+\s+', next_stripped) or
                        re.match(r'^\s*\d+\.\s+', next_stripped) or
                        next_stripped.startswith('---') or
                        next_stripped.startswith('***')):
                        break
                    
                    # 其他内容，结束列表
                    break
                
                if items:
                    result.append(('ul', items))
                continue
            
            # 有序列表
            if re.match(r'^\s*\d+\.\s+', line):
                items = []
                current_indent = len(line) - len(line.lstrip())
                item_text = re.sub(r'^\s*\d+\.\s+', '', line).strip()
                if item_text:
                    items.append(item_text)
                
                i += 1
                # 收集连续列表项
                while i < len(lines):
                    next_line = lines[i]
                    next_stripped = next_line.strip()
                    
                    if not next_stripped:
                        i += 1
                        if i < len(lines):
                            peek_line = lines[i]
                            peek_stripped = peek_line.strip()
                            if peek_stripped and re.match(r'^\s*\d+\.\s+', peek_line):
                                continue
                        break
                    
                    if re.match(r'^\s*\d+\.\s+', next_line):
                        next_indent = len(next_line) - len(next_line.lstrip())
                        if next_indent >= current_indent - 2:
                            item_text = re.sub(r'^\s*\d+\.\s+', '', next_line).strip()
                            if item_text:
                                items.append(item_text)
                            i += 1
                            continue
                        else:
                            break
                    
                    if (re.match(r'^#+\s+', next_stripped) or
                        re.match(r'^\s*[-*]\s+', next_line) or
                        next_stripped.startswith('---') or
                        next_stripped.startswith('***')):
                        break
                    
                    break
                
                if items:
                    result.append(('ol', items))
                continue
            
            # 分隔线
            if line_stripped.startswith('---') or line_stripped.startswith('***') or line_stripped.startswith('___'):
                result.append(('hr', ''))
                i += 1
                continue
            
            # 普通段落：收集连续的非Markdown元素行
            paragraph_lines = [line_stripped]
            i += 1
            
            while i < len(lines):
                next_line = lines[i]
                next_stripped = next_line.strip()
                
                # 空行结束段落
                if not next_stripped:
                    break
                
                # 如果是Markdown元素，结束段落
                if (re.match(r'^#+\s+', next_stripped) or
                    re.match(r'^\s*[-*]\s+', next_line) or
                    re.match(r'^\s*\d+\.\s+', next_line) or
                    next_stripped.startswith('---') or
                    next_stripped.startswith('***') or
                    next_stripped.startswith('___')):
                    break
                
                # 否则是段落的一部分
                paragraph_lines.append(next_stripped)
                i += 1
            
            # 合并段落行
            paragraph_text = ' '.join(paragraph_lines)
            if paragraph_text.strip():
                result.append(('p', paragraph_text))
        
        return result
    
    def _process_text_formatting(self, text: str) -> str:
        """
        处理文本格式（加粗、斜体等）
        
        Args:
            text: 原始文本
            
        Returns:
            处理后的文本（HTML格式用于reportlab）
        """
        if not text:
            return ""
        
        # 转义HTML特殊字符（必须在其他处理之前）
        # 注意：reportlab的Paragraph使用XML格式，需要正确转义
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('"', '&quot;')
        text = text.replace("'", '&apos;')
        
        # 处理加粗 **text**
        text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
        # 处理斜体 *text*（但不能是**的一部分）
        text = re.sub(r'(?<!\*)\*([^*]+?)\*(?!\*)', r'<i>\1</i>', text)
        # 处理行内代码 `code`
        text = re.sub(r'`([^`]+?)`', r'<font name="Courier">\1</font>', text)
        
        return text
    
    def _remove_source_tags(self, content: str) -> str:
        """
        移除数据来源标记（用于下载文件）
        
        Args:
            content: 包含来源标记的内容
            
        Returns:
            移除来源标记后的内容
        """
        # 移除 [来源: xxx] 格式的标记
        content = re.sub(r'\[来源:\s*[^\]]+\]', '', content)
        # 移除可能的多个空格（只替换空格和Tab，保留换行符）
        content = re.sub(r'[ \t]+', ' ', content)
        # 移除行尾空格
        content = re.sub(r' +\n', '\n', content)
        return content
    
    def generate_pdf(self, content: str, title: str = "简历") -> BytesIO:
        """
        生成PDF文件
        
        Args:
            content: Markdown格式的内容
            title: 文档标题
            
        Returns:
            PDF文件的BytesIO对象
        """
        try:
            # 移除数据来源标记（下载文件不需要显示来源）
            content = self._remove_source_tags(content)
            # 创建PDF文档
            pdf_bytes = BytesIO()
            doc = SimpleDocTemplate(
                pdf_bytes,
                pagesize=A4,
                rightMargin=20*mm,
                leftMargin=20*mm,
                topMargin=20*mm,
                bottomMargin=20*mm
            )
            
            # 获取样式
            styles = getSampleStyleSheet()
            
            # 使用注册的字体
            chinese_font = self.chinese_font_name
            
            # 验证字体是否可用
            if chinese_font == 'Helvetica':
                error_msg = "警告：未找到中文字体，使用默认字体Helvetica（不支持中文），PDF将出现乱码。请安装中文字体：sudo apt-get install fonts-wqy-microhei"
                logger.error(error_msg)
                # 不抛出异常，但记录严重警告，让用户知道问题
            else:
                # 验证字体是否真的注册成功
                registered_fonts = pdfmetrics.getRegisteredFontNames()
                if chinese_font not in registered_fonts:
                    error_msg = f"警告：字体 {chinese_font} 未在reportlab中注册，PDF可能出现乱码"
                    logger.error(error_msg)
                    chinese_font = 'Helvetica'  # 回退到默认字体
                else:
                    logger.info(f"使用中文字体: {chinese_font}")
            
            # 标题样式
            h1_style = ParagraphStyle(
                'CustomH1',
                parent=styles['Heading1'],
                fontName=chinese_font,
                fontSize=18,
                textColor=colors.HexColor('#2c3e50'),
                spaceAfter=12,
                alignment=TA_LEFT
            )
            
            h2_style = ParagraphStyle(
                'CustomH2',
                parent=styles['Heading2'],
                fontName=chinese_font,
                fontSize=16,
                textColor=colors.HexColor('#2c3e50'),
                spaceAfter=10,
                alignment=TA_LEFT
            )
            
            h3_style = ParagraphStyle(
                'CustomH3',
                parent=styles['Heading3'],
                fontName=chinese_font,
                fontSize=14,
                textColor=colors.HexColor('#2c3e50'),
                spaceAfter=8,
                alignment=TA_LEFT
            )
            
            h4_style = ParagraphStyle(
                'CustomH4',
                parent=styles['Heading4'],
                fontName=chinese_font,
                fontSize=12,
                textColor=colors.HexColor('#595959'),
                spaceAfter=6,
                alignment=TA_LEFT
            )
            
            # 段落样式
            p_style = ParagraphStyle(
                'CustomP',
                parent=styles['Normal'],
                fontName=chinese_font,
                fontSize=11,
                leading=16,
                spaceAfter=8,
                alignment=TA_JUSTIFY
            )
            
            # 列表样式
            ul_style = ParagraphStyle(
                'CustomUL',
                parent=styles['Normal'],
                fontName=chinese_font,
                fontSize=11,
                leading=16,
                leftIndent=20,
                bulletIndent=10,
                spaceAfter=6
            )
            
            # 解析Markdown
            logger.info(f"PDF生成 - 输入内容长度: {len(content)} 字符")
            logger.info(f"PDF生成 - 输入内容前300字符:\n{content[:300]}")
            
            # 检测输入格式
            has_headers = bool(re.search(r'^#{1,6}\s+', content, re.MULTILINE))
            has_lists = bool(re.search(r'^\s*[-*]\s+', content, re.MULTILINE))
            logger.info(f"PDF生成 - 输入格式检测: 标题={has_headers}, 列表={has_lists}")
            
            parsed = self._parse_markdown(content)
            logger.info(f"PDF生成 - 解析了 {len(parsed)} 个Markdown元素")
            
            # 统计各类型元素数量
            type_counts = {}
            for item_type, _ in parsed:
                type_counts[item_type] = type_counts.get(item_type, 0) + 1
            logger.info(f"PDF生成 - 元素类型分布: {type_counts}")
            
            if parsed:
                logger.info(f"PDF生成 - 前5个元素: {[(t, str(c)[:50]) for t, c in parsed[:5]]}")
            
            # 构建PDF内容
            story = []
            
            for item_type, item_content in parsed:
                try:
                    if item_type == 'h1':
                        text = self._process_text_formatting(item_content)
                        story.append(Paragraph(text, h1_style))
                        story.append(Spacer(1, 6))
                    elif item_type == 'h2':
                        text = self._process_text_formatting(item_content)
                        story.append(Paragraph(text, h2_style))
                        story.append(Spacer(1, 6))
                    elif item_type == 'h3':
                        text = self._process_text_formatting(item_content)
                        story.append(Paragraph(text, h3_style))
                        story.append(Spacer(1, 6))
                    elif item_type == 'h4':
                        text = self._process_text_formatting(item_content)
                        story.append(Paragraph(text, h4_style))
                        story.append(Spacer(1, 4))
                    elif item_type == 'spacer':
                        story.append(Spacer(1, 6))
                    elif item_type == 'p':
                        text = self._process_text_formatting(item_content)
                        if text.strip():  # 只添加非空段落
                            story.append(Paragraph(text, p_style))
                    elif item_type == 'ul':
                        for item in item_content:
                            if item.strip():  # 只添加非空列表项
                                text = self._process_text_formatting(f"• {item}")
                                story.append(Paragraph(text, ul_style))
                    elif item_type == 'ol':
                        for idx, item in enumerate(item_content, 1):
                            if item.strip():  # 只添加非空列表项
                                text = self._process_text_formatting(f"{idx}. {item}")
                                story.append(Paragraph(text, ul_style))
                    elif item_type == 'hr':
                        story.append(Spacer(1, 12))
                except Exception as e:
                    logger.warning(f"处理内容项失败 ({item_type}): {str(e)}, 内容: {item_content[:50]}")
                    # 如果处理失败，尝试使用默认样式添加纯文本
                    try:
                        if item_type in ['p', 'h1', 'h2', 'h3']:
                            # 转义HTML特殊字符
                            safe_text = item_content.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                            story.append(Paragraph(safe_text, p_style))
                    except:
                        pass  # 如果还是失败，跳过该项
                    continue
            
            # 生成PDF
            doc.build(story)
            pdf_bytes.seek(0)
            
            logger.info(f"PDF生成成功: {len(pdf_bytes.getvalue())} 字节")
            return pdf_bytes
            
        except Exception as e:
            logger.error(f"PDF生成失败: {str(e)}")
            raise
    
    def generate_docx(self, content: str, title: str = "简历") -> BytesIO:
        """
        生成Word文档
        
        Args:
            content: Markdown格式的内容
            title: 文档标题
            
        Returns:
            DOCX文件的BytesIO对象
        """
        try:
            # 移除数据来源标记（下载文件不需要显示来源）
            content = self._remove_source_tags(content)
            
            # 创建Word文档
            doc = Document()
            
            # 设置默认字体
            style = doc.styles['Normal']
            font = style.font
            font.name = 'Microsoft YaHei'
            font.size = Pt(11)
            
            # 解析Markdown
            logger.info(f"Word生成 - 输入内容长度: {len(content)} 字符")
            logger.info(f"Word生成 - 输入内容前300字符:\n{content[:300]}")
            
            # 检测输入格式
            has_headers = bool(re.search(r'^#{1,6}\s+', content, re.MULTILINE))
            has_lists = bool(re.search(r'^\s*[-*]\s+', content, re.MULTILINE))
            logger.info(f"Word生成 - 输入格式检测: 标题={has_headers}, 列表={has_lists}")
            
            parsed = self._parse_markdown(content)
            logger.info(f"Word生成 - 解析了 {len(parsed)} 个Markdown元素")
            
            # 统计各类型元素数量
            type_counts = {}
            for item_type, _ in parsed:
                type_counts[item_type] = type_counts.get(item_type, 0) + 1
            logger.info(f"Word生成 - 元素类型分布: {type_counts}")
            
            if parsed:
                logger.info(f"Word生成 - 前5个元素: {[(t, str(c)[:50]) for t, c in parsed[:5]]}")
            
            # 构建Word内容
            for item_type, item_content in parsed:
                if item_type == 'h1':
                    heading = doc.add_heading(item_content, level=1)
                    heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
                elif item_type == 'h2':
                    heading = doc.add_heading(item_content, level=2)
                    heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
                elif item_type == 'h3':
                    heading = doc.add_heading(item_content, level=3)
                    heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
                elif item_type == 'h4':
                    heading = doc.add_heading(item_content, level=4)
                    heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
                elif item_type == 'spacer':
                    doc.add_paragraph()  # 添加空段落作为间距
                elif item_type == 'p':
                    # 处理段落中的格式
                    p = doc.add_paragraph()
                    self._add_formatted_text(p, item_content)
                elif item_type == 'ul':
                    for item in item_content:
                        if item.strip():  # 只添加非空列表项
                            p = doc.add_paragraph(style='List Bullet')
                            # 处理列表项中的格式
                            self._add_formatted_text(p, item, is_list=True)
                elif item_type == 'ol':
                    for item in item_content:
                        if item.strip():  # 只添加非空列表项
                            p = doc.add_paragraph(style='List Number')
                            # 处理列表项中的格式
                            self._add_formatted_text(p, item, is_list=True)
                elif item_type == 'hr':
                    # 添加分隔线（使用段落边框）
                    p = doc.add_paragraph()
                    p_format = p.paragraph_format
                    p_format.border_bottom.color.rgb = RGBColor(200, 200, 200)
                    p_format.border_bottom.width = Pt(0.5)
                    p_format.space_after = Pt(12)
            
            # 保存到BytesIO
            docx_bytes = BytesIO()
            try:
                doc.save(docx_bytes)
            except Exception as e:
                logger.error(f"Word文档保存失败: {str(e)}")
                # 尝试使用临时文件保存
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as tmp_file:
                    doc.save(tmp_file.name)
                    with open(tmp_file.name, 'rb') as f:
                        docx_bytes.write(f.read())
                    os.unlink(tmp_file.name)
            docx_bytes.seek(0)
            
            logger.info(f"Word文档生成成功: {len(docx_bytes.getvalue())} 字节")
            return docx_bytes
            
        except Exception as e:
            logger.error(f"Word文档生成失败: {str(e)}")
            raise
    
    def _add_formatted_text(self, paragraph, text: str, is_list: bool = False):
        """
        添加格式化文本到段落
        
        Args:
            paragraph: Word段落对象
            text: 文本内容
            is_list: 是否为列表项
        """
        # 如果已经是列表，先清空默认文本
        if is_list:
            paragraph.clear()
        
        if not text or not text.strip():
            return
        
        # 移除数据来源标记（如果还有残留）
        text = re.sub(r'\[来源:\s*[^\]]+\]', '', text)
        
        # 处理加粗 **text** 和普通文本混合
        # 使用更精确的正则表达式
        parts = re.split(r'(\*\*[^*]+\*\*)', text)
        for part in parts:
            if not part:
                continue
            if part.startswith('**') and part.endswith('**') and len(part) > 4:
                # 加粗文本
                run = paragraph.add_run(part[2:-2])
                run.bold = True
                run.font.color.rgb = RGBColor(24, 144, 255)  # 蓝色高亮
            else:
                # 普通文本
                paragraph.add_run(part)


# 全局实例
# 全局文件生成器实例（延迟初始化，避免在模块导入时执行）
_file_generator_instance = None

def get_file_generator() -> FileGenerator:
    """获取文件生成器实例（单例模式，延迟初始化）"""
    global _file_generator_instance
    if _file_generator_instance is None:
        _file_generator_instance = FileGenerator()
    return _file_generator_instance

# 使用类来模拟属性访问，实现延迟初始化
class FileGeneratorProxy:
    """文件生成器代理类（延迟初始化）"""
    def __getattr__(self, name):
        return getattr(get_file_generator(), name)
    
    def __call__(self, *args, **kwargs):
        """支持函数调用"""
        generator = get_file_generator()
        return generator(*args, **kwargs)

# 为了向后兼容，保留 file_generator 变量（延迟初始化）
file_generator = FileGeneratorProxy()
