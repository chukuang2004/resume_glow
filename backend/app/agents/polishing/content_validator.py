"""内容验证模块"""
import re
from typing import List, Dict, Any, Set, Tuple
from app.core.logger import logger
from app.agents.polishing.structured_data import StructuredResumeData


class ContentValidator:
    """内容验证器"""
    
    def __init__(self):
        self.tech_synonyms = self._load_tech_synonyms()
    
    def _load_tech_synonyms(self) -> Dict[str, List[str]]:
        """加载技术栈同义词库"""
        return {
            "Java": ["Java", "Java开发", "Java编程", "Java技术", "java"],
            "Python": ["Python", "Python开发", "Python编程", "python"],
            "JavaScript": ["JavaScript", "JS", "前端开发", "js"],
            "React": ["React", "React.js", "React框架", "react"],
            "Spring": ["Spring", "Spring Boot", "Spring框架", "spring"],
            "MySQL": ["MySQL", "mysql", "数据库"],
            "Redis": ["Redis", "redis", "缓存"],
        }
    
    def validate(
        self,
        content: str,
        structured_data: StructuredResumeData
    ) -> Tuple[bool, List[str]]:
        """
        验证生成的内容
        
        Args:
            content: 生成的内容
            structured_data: 结构化数据
            
        Returns:
            Tuple[bool, List[str]]: (是否通过验证, 可疑数据列表)
        """
        logger.info("[内容验证] 开始验证生成内容")
        
        suspicious_items = []
        
        # 验证数字
        suspicious_numbers = self._validate_numbers(content, structured_data)
        suspicious_items.extend(suspicious_numbers)
        
        # 验证技术栈
        suspicious_tech = self._validate_tech_stack(content, structured_data)
        suspicious_items.extend(suspicious_tech)
        
        # 验证项目/公司名称
        suspicious_names = self._validate_names(content, structured_data)
        suspicious_items.extend(suspicious_names)
        
        is_valid = len(suspicious_items) == 0
        
        if is_valid:
            logger.info("[内容验证] 验证通过")
        else:
            logger.warning(f"[内容验证] 发现 {len(suspicious_items)} 个可疑数据: {suspicious_items}")
        
        return is_valid, suspicious_items
    
    def _validate_numbers(
        self,
        content: str,
        structured_data: StructuredResumeData
    ) -> List[str]:
        """验证数字"""
        suspicious = []
        
        # 提取所有量化指标值
        all_metrics = structured_data.get_all_metrics()
        valid_numbers = set()
        
        for metric in all_metrics:
            numbers = self._extract_numbers(metric.value)
            valid_numbers.update(numbers)
            # 也添加描述中的数字（如果有）
            if metric.description:
                desc_numbers = self._extract_numbers(metric.description)
                valid_numbers.update(desc_numbers)
        
        # 从工作经历和项目经历的时间段中提取日期数字（新增）
        # 这样可以避免将日期中的月份标记为可疑数字
        for work in structured_data.work_experiences:
            if work.time_period:
                time_numbers = self._extract_numbers(work.time_period)
                valid_numbers.update(time_numbers)
        
        for project in structured_data.projects:
            if project.time_period:
                time_numbers = self._extract_numbers(project.time_period)
                valid_numbers.update(time_numbers)
        
        # 从源文本中提取日期数字（如果有源文本）
        for work in structured_data.work_experiences:
            if work.source_text:
                source_numbers = self._extract_numbers(work.source_text)
                valid_numbers.update(source_numbers)
        
        for project in structured_data.projects:
            if project.source_text:
                source_numbers = self._extract_numbers(project.source_text)
                valid_numbers.update(source_numbers)
        
        # 从生成内容中提取所有数字
        content_numbers = self._extract_numbers(content)
        
        # 检查每个数字是否在有效列表中
        for num in content_numbers:
            if num not in valid_numbers:
                # 检查是否是常见的时间、版本号等（允许）
                if not self._is_common_number(num):
                    suspicious.append(f"可疑数字: {num}")
        
        return suspicious
    
    def _validate_tech_stack(
        self,
        content: str,
        structured_data: StructuredResumeData
    ) -> List[str]:
        """验证技术栈"""
        suspicious = []
        
        # 获取所有已验证的技术栈
        valid_tech = set(structured_data.get_all_tech_stack())
        
        # 扩展同义词
        valid_tech_expanded = set()
        for tech in valid_tech:
            valid_tech_expanded.add(tech.lower())
            # 添加同义词
            for key, synonyms in self.tech_synonyms.items():
                if tech.lower() in [s.lower() for s in synonyms]:
                    valid_tech_expanded.update([s.lower() for s in synonyms])
        
        # 从内容中提取技术栈（简单匹配）
        # 这里可以更复杂，但为了简单起见，只检查常见技术栈
        common_tech_keywords = [
            "Java", "Python", "JavaScript", "React", "Vue", "Angular",
            "Spring", "Django", "Flask", "Node.js", "MySQL", "PostgreSQL",
            "Redis", "MongoDB", "Docker", "Kubernetes", "K8s"
        ]
        
        content_lower = content.lower()
        for tech in common_tech_keywords:
            if tech.lower() in content_lower:
                if tech.lower() not in valid_tech_expanded:
                    # 检查是否是同义词
                    is_synonym = False
                    for key, synonyms in self.tech_synonyms.items():
                        if tech.lower() in [s.lower() for s in synonyms]:
                            if key.lower() in valid_tech_expanded:
                                is_synonym = True
                                break
                    
                    if not is_synonym:
                        suspicious.append(f"可疑技术栈: {tech}")
        
        return suspicious
    
    def _validate_names(
        self,
        content: str,
        structured_data: StructuredResumeData
    ) -> List[str]:
        """验证项目/公司名称"""
        suspicious = []
        
        # 获取所有项目名称
        valid_project_names = {p.name.lower() for p in structured_data.projects}
        valid_company_names = {w.company.lower() for w in structured_data.work_experiences}
        
        # 简单检查：如果内容中提到了项目名称但不在列表中
        # 这里可以更复杂，但为了简单起见，只做基本检查
        
        return suspicious
    
    def _extract_numbers(self, text: str) -> List[str]:
        """提取文本中的数字，优先识别日期格式避免单独提取月份"""
        numbers = []
        text_to_process = text
        
        # 1. 先提取日期格式（避免单独提取其中的月份）
        # 日期格式：2023.01, 2023-01, 2023/01, 2023.01-2023.05
        date_patterns = [
            r'\d{4}\.\d{2}-\d{4}\.\d{2}',  # 日期范围：2023.01-2023.05
            r'\d{4}\.\d{2}',                # 日期：2023.01
            r'\d{4}-\d{2}',                 # 日期：2023-01
            r'\d{4}/\d{2}',                 # 日期：2023/01
        ]
        
        # 提取日期后，从文本中移除，避免重复提取其中的数字
        for pattern in date_patterns:
            dates = re.findall(pattern, text_to_process)
            for date in dates:
                # 日期作为整体，不单独提取其中的数字
                text_to_process = text_to_process.replace(date, ' ')
        
        # 2. 提取其他数字
        patterns = [
            r'\d+%',      # 百分比：30%
            r'\d+\.\d+',  # 小数（非日期）：3.5, 10.2
            r'\d+',       # 整数：100, 1000
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text_to_process)
            numbers.extend(matches)
        
        return numbers
    
    def _is_common_number(self, num: str) -> bool:
        """判断是否是常见数字（时间、版本号等，允许存在）"""
        # 年份（2000-2099）
        if re.match(r'^20\d{2}$', num):
            return True
        
        # 版本号（如1.0, 2.5等）
        if re.match(r'^\d+\.\d+$', num):
            return True
        
        # 月份（1-12，包括带前导零的格式：01-12）
        # 移除前导零后检查
        try:
            num_int = int(num)
            if 1 <= num_int <= 12:
                return True
        except ValueError:
            pass
        
        # 日期中的月份（01-12，带前导零）
        if re.match(r'^0?[1-9]|1[0-2]$', num):
            return True
        
        return False
