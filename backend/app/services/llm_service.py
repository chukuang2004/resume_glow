"""LLM服务封装"""
import json
import time
from typing import Optional
from openai import OpenAI
from openai import APITimeoutError, APIError, AuthenticationError, RateLimitError, APIConnectionError
from anthropic import Anthropic
from anthropic import APIError as AnthropicAPIError, APITimeoutError as AnthropicAPITimeoutError
from app.core.config import settings
from app.utils.exceptions import LLMError
from app.core.logger import logger


class LLMService:
    """LLM服务"""
    
    def __init__(self):
        """初始化LLM客户端"""
        self.provider = settings.LLM_PROVIDER.lower()
        self.model = settings.LLM_MODEL
        self.temperature = settings.LLM_TEMPERATURE
        
        if self.provider == "openai":
            if not settings.OPENAI_API_KEY:
                raise LLMError("OPENAI_API_KEY未配置")
            # OpenAI SDK的timeout参数应该是float类型（秒）
            self.client = OpenAI(
                api_key=settings.OPENAI_API_KEY,
                timeout=float(settings.LLM_TIMEOUT)
            )
        elif self.provider == "anthropic":
            if not settings.ANTHROPIC_API_KEY:
                raise LLMError("ANTHROPIC_API_KEY未配置")
            # Anthropic SDK的timeout参数
            self.client = Anthropic(
                api_key=settings.ANTHROPIC_API_KEY,
                timeout=float(settings.LLM_TIMEOUT)
            )
        elif self.provider == "siliconflow":
            if not settings.SILICONFLOW_API_KEY:
                raise LLMError("SILICONFLOW_API_KEY未配置")
            # SILICONFLOW兼容OpenAI API格式
            self.client = OpenAI(
                api_key=settings.SILICONFLOW_API_KEY,
                base_url=settings.SILICONFLOW_BASE_URL,
                timeout=float(settings.LLM_TIMEOUT)
            )
        else:
            raise LLMError(f"不支持的LLM提供商: {self.provider}，支持: openai, anthropic, siliconflow")
    
    def call_llm(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        seed: Optional[int] = None,
        max_retries: int = 3
    ) -> str:
        """
        调用LLM
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            temperature: 温度参数
            max_retries: 最大重试次数
            
        Returns:
            LLM响应文本
            
        Raises:
            LLMError: LLM调用失败
        """
        temp = temperature or self.temperature
        # 使用传入的seed或配置中的seed
        use_seed = seed if seed is not None else settings.LLM_SEED
        
        for attempt in range(max_retries):
            try:
                call_start = time.time()
                if attempt > 0:
                    # 指数退避：等待时间 = 2^(attempt-1) 秒
                    wait_time = 2 ** (attempt - 1)
                    logger.info(f"[LLM] 重试调用 (尝试 {attempt + 1}/{max_retries}): 等待{wait_time}秒后重试")
                    time.sleep(wait_time)
                
                if self.provider in ["openai", "siliconflow"]:
                    # OpenAI SDK的create方法不接受timeout参数，超时在客户端初始化时已设置
                    create_params = {
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        "temperature": temp
                    }
                    # 如果设置了seed，添加到参数中（OpenAI API支持seed参数）
                    if use_seed is not None:
                        create_params["seed"] = use_seed
                    
                    response = self.client.chat.completions.create(**create_params)
                    elapsed = time.time() - call_start
                    content = response.choices[0].message.content
                    logger.info(f"[LLM] 调用成功: 耗时={elapsed:.2f}秒, 响应长度={len(content)}字符")
                    return content
                
                elif self.provider == "anthropic":
                    # Anthropic SDK的create方法也不接受timeout参数
                    create_params = {
                        "model": self.model,
                        "max_tokens": 4096,
                        "system": system_prompt,
                        "messages": [
                            {"role": "user", "content": user_prompt}
                        ],
                        "temperature": temp
                    }
                    # Anthropic API也支持seed参数（Claude 3.5+）
                    if use_seed is not None:
                        create_params["random_seed"] = use_seed
                    
                    response = self.client.messages.create(**create_params)
                    elapsed = time.time() - call_start
                    content = response.content[0].text
                    logger.info(f"[LLM] 调用成功: 耗时={elapsed:.2f}秒, 响应长度={len(content)}字符")
                    return content
                    
            except (APITimeoutError, AnthropicAPITimeoutError) as e:
                # 超时错误
                elapsed = time.time() - call_start
                logger.warning(f"[LLM] 调用超时 (尝试 {attempt + 1}/{max_retries}): 耗时={elapsed:.2f}秒")
                if attempt == max_retries - 1:
                    raise LLMError(f"LLM调用超时: 超过 {settings.LLM_TIMEOUT} 秒")
                # 超时可以重试
                continue
                
            except (AuthenticationError,) as e:
                # 认证错误不应该重试
                elapsed = time.time() - call_start
                logger.error(f"[LLM] 认证失败: {str(e)}, 耗时={elapsed:.2f}秒")
                raise LLMError(f"API密钥认证失败: {str(e)}")
                
            except (RateLimitError,) as e:
                # 速率限制错误，等待更长时间后重试
                elapsed = time.time() - call_start
                logger.warning(f"[LLM] 速率限制 (尝试 {attempt + 1}/{max_retries}): {str(e)}, 耗时={elapsed:.2f}秒")
                if attempt == max_retries - 1:
                    raise LLMError(f"LLM调用失败: 达到速率限制，请稍后重试")
                # 速率限制时等待更长时间
                wait_time = 5 * (attempt + 1)
                logger.info(f"[LLM] 等待{wait_time}秒后重试...")
                time.sleep(wait_time)
                continue
                
            except (APIConnectionError,) as e:
                # 连接错误可以重试
                elapsed = time.time() - call_start
                logger.warning(f"[LLM] 连接失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}, 耗时={elapsed:.2f}秒")
                if attempt == max_retries - 1:
                    raise LLMError(f"LLM调用失败: 无法连接到API服务 - {str(e)}")
                continue
                
            except (APIError, AnthropicAPIError) as e:
                # 其他API错误，根据状态码决定是否重试
                elapsed = time.time() - call_start
                status_code = getattr(e, 'status_code', None)
                
                # 4xx错误（客户端错误）通常不应该重试
                if status_code and 400 <= status_code < 500:
                    logger.error(f"[LLM] 客户端错误: {str(e)}, 状态码={status_code}, 耗时={elapsed:.2f}秒")
                    raise LLMError(f"LLM调用失败: {str(e)}")
                
                # 5xx错误（服务器错误）可以重试
                logger.warning(f"[LLM] API错误 (尝试 {attempt + 1}/{max_retries}): {str(e)}, 状态码={status_code}, 耗时={elapsed:.2f}秒")
                if attempt == max_retries - 1:
                    raise LLMError(f"LLM调用失败: {str(e)}")
                continue
                
            except Exception as e:
                # 未知错误
                elapsed = time.time() - call_start
                logger.warning(f"[LLM] 未知错误 (尝试 {attempt + 1}/{max_retries}): {str(e)}, 耗时={elapsed:.2f}秒", exc_info=True)
                if attempt == max_retries - 1:
                    raise LLMError(f"LLM调用失败: {str(e)}")
                continue
        
        raise LLMError("LLM调用失败: 达到最大重试次数")
    
    def call_llm_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        seed: Optional[int] = None
    ) -> dict:
        """
        调用LLM并解析JSON响应
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词（应要求返回JSON格式）
            temperature: 温度参数
            
        Returns:
            解析后的JSON字典
            
        Raises:
            LLMError: LLM调用失败或JSON解析失败
        """
        response_text = self.call_llm(system_prompt, user_prompt, temperature, seed)
        
        # 尝试提取JSON（可能包含markdown代码块）
        try:
            # 移除可能的markdown代码块标记
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            return json.loads(response_text)
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {response_text[:200]}")
            raise LLMError(f"LLM返回的JSON格式无效: {str(e)}")


# 全局LLM服务实例
llm_service = LLMService()
