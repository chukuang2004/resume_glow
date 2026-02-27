# PDF处理工具模块

## 概述

`app/utils/pdf.py` 提供了完整的PDF处理功能，包括文本提取、图片提取和OCR识别。

## 功能特性

- ✅ **纯文本提取**: 从PDF中提取可选择的文本内容
- ✅ **图片提取**: 提取PDF中的图片并保存到指定目录
- ✅ **OCR识别**: 使用Tesseract对图片进行文字识别
- ✅ **内存优化**: 逐页处理，避免内存溢出
- ✅ **错误处理**: 完善的异常处理和降级机制
- ✅ **日志记录**: 详细的操作日志

## 依赖要求

### Python包依赖
```bash
pip install PyMuPDF pytesseract Pillow
```

### 系统依赖
```bash
# Ubuntu/Debian
sudo apt-get install tesseract-ocr tesseract-ocr-chi-sim tesseract-ocr-eng

# CentOS/RHEL
sudo yum install tesseract tesseract-langpack-chi_sim tesseract-langpack-eng
```

## 使用方法

### 1. 基本导入

```python
from app.utils.pdf import (
    PDFProcessor,
    extract_pdf_text,
    extract_pdf_images,
    process_pdf_with_ocr,
    get_pdf_metadata
)
```

### 2. 纯文本提取

```python
# 简单文本提取
text = extract_pdf_text("path/to/file.pdf")
print(f"提取文本长度: {len(text)} 字符")
```

### 3. 图片提取

```python
# 提取PDF中的图片
images = extract_pdf_images("path/to/file.pdf", "output_dir")
print(f"提取了 {len(images)} 个图片")

for img in images:
    print(f"图片: {img['file_path']}, 大小: {img['file_size']} bytes")
```

### 4. 完整处理（包含OCR）

```python
# 提取文本和图片，并对图片进行OCR识别
full_text, images_info = process_pdf_with_ocr("path/to/file.pdf")

print(f"完整文本长度: {len(full_text)} 字符")
print(f"处理了 {len(images_info)} 个图片")

# 查看OCR结果
for img in images_info:
    if 'ocr_text' in img:
        print(f"OCR结果: {img['ocr_text']}")
```

### 5. 获取PDF元数据

```python
# 获取PDF基本信息
info = get_pdf_metadata("path/to/file.pdf")
print(f"页数: {info['page_count']}")
print(f"文件大小: {info['file_size']} bytes")
print(f"创建者: {info['creator']}")
```

### 6. 高级用法

```python
# 创建PDFProcessor实例
processor = PDFProcessor()

# 检查OCR是否可用
if processor.tesseract_available:
    print("OCR功能可用")
else:
    print("OCR功能不可用")

# 自定义OCR语言
ocr_text = processor.ocr_image("image.png", lang='chi_sim+eng')
```

## 集成到现有系统

### 在file_processor.py中使用

```python
from app.utils.pdf import process_pdf_with_ocr

def _extract_pdf_text(self, file_path: str) -> str:
    """增强的PDF文本提取"""
    try:
        # 使用PDF处理工具进行完整处理
        full_text, images_info = process_pdf_with_ocr(file_path)
        
        # 记录处理结果
        self.logger.info(f"PDF处理完成，文本长度: {len(full_text)}")
        if images_info:
            self.logger.info(f"提取了 {len(images_info)} 个图片")
        
        return full_text
        
    except Exception as e:
        self.logger.error(f"PDF处理失败: {e}")
        # 降级到纯文本提取
        return self._extract_pdf_text_fallback(file_path)
```

## 性能优化建议

### 1. 内存管理
- 使用逐页处理避免内存溢出
- 及时释放不需要的对象
- 使用垃圾回收机制

### 2. OCR优化
- 只对较大的图片进行OCR识别
- 设置合适的图片质量阈值
- 使用合适的OCR语言设置

### 3. 错误处理
- 提供降级方案（纯文本提取）
- 记录详细的错误日志
- 避免因单个图片失败影响整体处理

## 注意事项

1. **内存使用**: OCR处理需要大量内存，建议在内存充足的环境中使用
2. **处理时间**: OCR识别较慢，大文件处理时间较长
3. **图片质量**: OCR识别效果取决于图片质量和清晰度
4. **语言支持**: 确保安装了相应的Tesseract语言包

## 错误排查

### 常见问题

1. **PyMuPDF导入失败**
   ```bash
   pip install PyMuPDF
   ```

2. **Tesseract未找到**
   ```bash
   sudo apt-get install tesseract-ocr
   ```

3. **中文OCR识别效果差**
   ```bash
   sudo apt-get install tesseract-ocr-chi-sim
   ```

4. **内存不足**
   - 减少同时处理的文件数量
   - 使用更轻量级的OCR设置
   - 增加系统内存或交换空间

## 示例代码

完整的使用示例请参考 `pdf_integration_example.py` 文件。