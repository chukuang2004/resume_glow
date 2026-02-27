"""润色Agent（严格模式 - 防止编造数据）"""
import json
from typing import Dict, Any, Optional
from app.models.state import ResumeTaskState
from app.services.llm_service import llm_service
from app.agents.prompts import POLISHING_SYSTEM_PROMPT, POLISHING_USER_PROMPT_TEMPLATE
from app.core.config import settings
from app.core.logger import logger
from app.agents.polishing.data_extractor import DataExtractor
from app.agents.polishing.data_validator import DataValidator
from app.agents.polishing.content_validator import ContentValidator


class PolishingAgent:
    """润色Agent - 生成最终优化简历（严格模式）"""
    
    def __init__(self):
        self.data_extractor = DataExtractor()
        self.data_validator = DataValidator()
        self.content_validator = ContentValidator()
    
    def run(self, state: ResumeTaskState) -> ResumeTaskState:
        """
        执行润色（三阶段流程）
        
        Args:
            state: 当前状态
            
        Returns:
            更新后的状态
        """
        thread_id = state.get("thread_id", "unknown")
        logger.info(f"[润色Agent] 开始润色: {thread_id}")
        
        # 检查是否启用严格模式
        if not settings.POLISHING_ENABLE_STRICT_MODE:
            logger.warning("[润色Agent] 严格模式未启用，使用旧版逻辑")
            return self._run_legacy(state)
        
        try:
            # 阶段1：数据提取与验证
            logger.info("[润色Agent] 阶段1: 数据提取与验证")
            structured_data = self.data_extractor.extract(
                resume_text=state["resume_raw"],
                interview_history=state.get("interview_history", []),
                jd_content=state["jd_content"]
            )
            
            # 阶段2：数据验证
            logger.info("[润色Agent] 阶段2: 数据验证")
            structured_data = self.data_validator.validate(
                structured_data=structured_data,
                resume_text=state["resume_raw"],
                interview_history=state.get("interview_history", [])
            )
            
            # 阶段3：受限内容生成
            logger.info("[润色Agent] 阶段3: 受限内容生成")
            user_profile = state.get("user_profile")
            optimized_content, data_sources, edit_summary = self._generate_content(
                structured_data=structured_data,
                jd_content=state["jd_content"],
                user_profile=user_profile
            )
            
            # 记录生成内容的格式信息
            logger.info(f"[润色Agent] 生成内容长度: {len(optimized_content)} 字符")
            logger.info(f"[润色Agent] 生成内容前500字符预览:\n{optimized_content[:500]}")
            
            # 检测内容格式
            has_markdown_headers = bool(__import__('re').search(r'^#{1,6}\s+', optimized_content, __import__('re').MULTILINE))
            has_markdown_lists = bool(__import__('re').search(r'^\s*[-*]\s+', optimized_content, __import__('re').MULTILINE))
            has_markdown_bold = '**' in optimized_content
            newline_count = optimized_content.count('\n')
            
            logger.info(f"[润色Agent] 内容格式检测:")
            logger.info(f"  - Markdown标题 (###): {has_markdown_headers}")
            logger.info(f"  - Markdown列表 (-): {has_markdown_lists}")
            logger.info(f"  - Markdown加粗 (**): {has_markdown_bold}")
            logger.info(f"  - 换行符数量: {newline_count}")
            logger.info(f"  - 是否纯文本(无换行): {newline_count < 5}")
            
            # 阶段4：内容验证
            logger.info("[润色Agent] 阶段4: 内容验证")
            is_valid, suspicious_items = self.content_validator.validate(
                content=optimized_content,
                structured_data=structured_data
            )
            
            if not is_valid and suspicious_items:
                logger.warning(f"[润色Agent] 内容验证失败，发现可疑数据: {suspicious_items}")
                
                # 即使验证失败，也保留生成的简历内容，让用户可以看到
                # 但在摘要中明确说明验证失败的情况
                state["optimized_content"] = optimized_content
                
                if settings.POLISHING_FALLBACK_ON_VALIDATION_FAIL:
                    # 虽然保留生成内容，但在摘要中说明验证失败
                    state["edit_summary"] = f"⚠️ 内容验证失败，发现可疑数据: {', '.join(suspicious_items)}。生成的简历内容已展示，但请仔细核实可疑数据。建议补充更多信息后重试。"
                else:
                    # 仍然使用生成的内容，但添加警告
                    state["edit_summary"] = f"{edit_summary}\n\n⚠️ 注意：发现以下可疑数据，请核实: {', '.join(suspicious_items)}"
            else:
                # 验证通过
                state["optimized_content"] = optimized_content
                state["edit_summary"] = edit_summary
            
            state["status"] = "COMPLETED"
            logger.info(f"[润色Agent] 润色完成: {thread_id}")
            
        except Exception as e:
            logger.error(f"[润色Agent] 润色失败: {str(e)}", exc_info=True)
            # 设置默认值
            if settings.POLISHING_FALLBACK_ON_VALIDATION_FAIL:
                state["optimized_content"] = state["resume_raw"]  # 回退到原始内容
                state["edit_summary"] = f"润色过程中出现错误: {str(e)}。已回退到原始简历。"
            else:
                state["optimized_content"] = state["resume_raw"]
                state["edit_summary"] = "润色过程中出现错误，请重试。"
            state["status"] = "COMPLETED"
        
        return state
    
    def _generate_content(
        self,
        structured_data,
        jd_content: str,
        user_profile: Optional[Dict[str, Any]] = None
    ) -> tuple[str, dict, str]:
        """
        生成优化内容
        
        Args:
            structured_data: 结构化数据
            jd_content: 目标岗位JD
            user_profile: 用户画像（可选）
        
        Returns:
            tuple: (optimized_content, data_sources, edit_summary)
        """
        
        # 将结构化数据转换为JSON字符串
        structured_data_dict = structured_data.to_dict()
        structured_data_json = json.dumps(structured_data_dict, ensure_ascii=False, indent=2)
        
        # 构建缺失数据列表文本
        missing_data_text = "\n".join([
            f"- {md.category}: {md.description} (建议: {md.suggested_placeholder})"
            for md in structured_data.missing_data
        ]) if structured_data.missing_data else "无缺失数据"
        
        # 构建用户画像摘要
        user_profile_summary = self._build_user_profile_summary(user_profile)
        
        # 构建用户提示词
        user_prompt = POLISHING_USER_PROMPT_TEMPLATE.format(
            structured_data=structured_data_json,
            jd_content=jd_content,
            missing_data=missing_data_text,
            user_profile_summary=user_profile_summary
        )
        
        # 调用LLM生成内容
        response = llm_service.call_llm_json(
            system_prompt=POLISHING_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.3,  # 润色需要稳定输出
            seed=settings.LLM_SEED  # 使用全局配置的seed
        )
        
        optimized_content = response.get("optimized_content", "")
        data_sources = response.get("data_sources", {})
        edit_summary = response.get("edit_summary", "")
        
        return optimized_content, data_sources, edit_summary
    
    def _build_user_profile_summary(self, user_profile: Optional[Dict[str, Any]]) -> str:
        """
        构建用户画像摘要
        
        Args:
            user_profile: 用户画像字典
            
        Returns:
            str: 用户画像摘要文本
        """
        if not user_profile:
            return "无用户画像信息"
        
        reasoning = user_profile.get("reasoning", {})
        
        return f"""- 经验水平：{user_profile.get('experience_level', 'unknown')} - {reasoning.get('experience_level', '无分析理由')}
- 简历质量：{user_profile.get('resume_quality', 'unknown')} - {reasoning.get('resume_quality', '无分析理由')}
- 数据积累：{user_profile.get('data_richness', 'unknown')} - {reasoning.get('data_richness', '无分析理由')}
- 项目经验：{user_profile.get('project_experience', 'unknown')} - {reasoning.get('project_experience', '无分析理由')}"""
    
    def _run_legacy(self, state: ResumeTaskState) -> ResumeTaskState:
        """旧版润色逻辑（非严格模式）"""
        logger.info(f"使用旧版润色逻辑: {state['thread_id']}")
        
        # 构建用户提示词
        user_answers_text = "\n".join([
            f"回答 {i+1}: {answer}" 
            for i, answer in enumerate(state.get("user_answers", []))
        ]) if state.get("user_answers") else "无补充回答"
        
        # 使用旧的Prompt模板（需要从prompts.py导入旧版本，这里简化处理）
        from app.agents.prompts import POLISHING_SYSTEM_PROMPT
        
        user_prompt = f"""[Original Resume]: {state["resume_raw"]}
[Interview Answers]: {user_answers_text}
[Target JD]: {state["jd_content"]}

请综合以上信息，为该用户生成高度匹配该岗位的项目经历/工作描述。"""
        
        try:
            response = llm_service.call_llm_json(
                system_prompt=POLISHING_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.3,
                seed=settings.LLM_SEED
            )
            
            state["optimized_content"] = response.get("optimized_content", "")
            state["edit_summary"] = response.get("edit_summary", "")
            state["status"] = "COMPLETED"
            
        except Exception as e:
            logger.error(f"旧版润色失败: {str(e)}")
            state["optimized_content"] = state["resume_raw"]
            state["edit_summary"] = "润色过程中出现错误，请重试。"
            state["status"] = "COMPLETED"
        
        return state
