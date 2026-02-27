"""数据验证模块"""
import re
from typing import List, Dict, Any, Set
from app.core.logger import logger
from app.agents.polishing.structured_data import (
    StructuredResumeData,
    MetricData,
    SkillData,
    ProjectData,
    WorkExperienceData,
    ConfidenceLevel
)


class DataValidator:
    """数据验证器"""
    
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
            "Docker": ["Docker", "docker", "容器"],
            "Kubernetes": ["Kubernetes", "K8s", "k8s"],
        }
    
    def validate(
        self,
        structured_data: StructuredResumeData,
        resume_text: str,
        interview_history: List[Dict[str, Any]]
    ) -> StructuredResumeData:
        """
        验证结构化数据
        
        Args:
            structured_data: 待验证的结构化数据
            resume_text: 原始简历文本
            interview_history: 历史对话记录
            
        Returns:
            StructuredResumeData: 验证后的数据（可能降低置信度或移除无效数据）
        """
        logger.info("[数据验证] 开始验证数据")
        
        # 构建源文本集合
        source_texts = {
            "resume": resume_text.lower(),
            **{
                f"answer_{i+1}": entry.get("answer", "").lower()
                for i, entry in enumerate(interview_history)
                if entry.get("answer")
            }
        }
        
        # 验证量化指标
        self._validate_metrics(structured_data, source_texts)
        
        # 验证技术栈
        self._validate_tech_stack(structured_data, source_texts)
        
        # 验证项目/经历名称
        self._validate_names(structured_data, source_texts)
        
        logger.info("[数据验证] 验证完成")
        return structured_data
    
    def _validate_metrics(
        self,
        structured_data: StructuredResumeData,
        source_texts: Dict[str, str]
    ):
        """验证量化指标"""
        all_metrics = structured_data.get_all_metrics()
        
        for metric in all_metrics:
            source = metric.source
            source_text = source_texts.get(source, "")
            
            if not source_text:
                logger.warning(f"[数据验证] 指标来源不存在: {metric.value}, source={source}")
                metric.confidence = ConfidenceLevel.LOW
                continue
            
            # 提取数字
            numbers = self._extract_numbers(metric.value)
            
            # 验证数字是否在源文本中存在
            found = False
            for num in numbers:
                if num in source_text:
                    found = True
                    break
            
            if not found:
                # 检查是否有相关上下文（如"提升"、"优化"等）
                context_keywords = ["提升", "优化", "降低", "增加", "减少", "达到", "实现"]
                has_context = any(keyword in source_text for keyword in context_keywords)
                
                if not has_context:
                    logger.warning(f"[数据验证] 指标值未在源文本中找到: {metric.value}")
                    metric.confidence = ConfidenceLevel.LOW
                else:
                    # 有相关上下文但数字不匹配，降低置信度
                    metric.confidence = ConfidenceLevel.MEDIUM
    
    def _validate_tech_stack(
        self,
        structured_data: StructuredResumeData,
        source_texts: Dict[str, str]
    ):
        """验证技术栈"""
        all_tech = structured_data.get_all_tech_stack()
        
        for tech in all_tech:
            # 检查技术栈是否在源文本中
            found = False
            tech_lower = tech.lower()
            
            # 检查同义词
            synonyms = []
            for key, values in self.tech_synonyms.items():
                if tech_lower in [v.lower() for v in values]:
                    synonyms = [v.lower() for v in values]
                    break
            
            if not synonyms:
                synonyms = [tech_lower]
            
            # 在所有源文本中查找
            for source_text in source_texts.values():
                for synonym in synonyms:
                    if synonym in source_text:
                        found = True
                        break
                if found:
                    break
            
            if not found:
                logger.warning(f"[数据验证] 技术栈未在源文本中找到: {tech}")
                # 从相关项目中移除
                self._remove_tech_from_projects(structured_data, tech)
                self._remove_tech_from_work_experiences(structured_data, tech)
    
    def _validate_names(
        self,
        structured_data: StructuredResumeData,
        source_texts: Dict[str, str]
    ):
        """验证项目/经历名称"""
        # 验证项目名称
        for project in structured_data.projects:
            source = project.source
            source_text = source_texts.get(source, "").lower()
            
            if source_text and project.name.lower() not in source_text:
                # 尝试模糊匹配（部分匹配）
                name_words = project.name.split()
                if not any(word.lower() in source_text for word in name_words if len(word) > 2):
                    logger.warning(f"[数据验证] 项目名称未在源文本中找到: {project.name}")
                    project.confidence = ConfidenceLevel.LOW
        
        # 验证工作经历公司名称
        for work in structured_data.work_experiences:
            source = work.source
            source_text = source_texts.get(source, "").lower()
            
            if source_text and work.company.lower() not in source_text:
                logger.warning(f"[数据验证] 公司名称未在源文本中找到: {work.company}")
                work.confidence = ConfidenceLevel.LOW
    
    def _extract_numbers(self, text: str) -> List[str]:
        """提取文本中的数字"""
        # 匹配数字（包括百分比、小数等）
        patterns = [
            r'\d+%',  # 百分比
            r'\d+\.\d+',  # 小数
            r'\d+',  # 整数
        ]
        
        numbers = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            numbers.extend(matches)
        
        return numbers
    
    def _remove_tech_from_projects(self, structured_data: StructuredResumeData, tech: str):
        """从项目中移除未验证的技术栈"""
        for project in structured_data.projects:
            if tech in project.tech_stack:
                project.tech_stack.remove(tech)
                logger.debug(f"[数据验证] 从项目 {project.name} 中移除未验证技术: {tech}")
    
    def _remove_tech_from_work_experiences(self, structured_data: StructuredResumeData, tech: str):
        """从工作经历中移除未验证的技术栈"""
        for work in structured_data.work_experiences:
            if tech in work.tech_stack:
                work.tech_stack.remove(tech)
                logger.debug(f"[数据验证] 从工作经历 {work.company} 中移除未验证技术: {tech}")
