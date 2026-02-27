"""策略引擎"""
from typing import Dict, List, Optional
from app.agents.interview.strategies.base import InterviewStrategy
from app.agents.interview.strategies.technical import TechnicalStrategy
from app.agents.interview.strategies.translation import TranslationStrategy
from app.agents.interview.strategies.sales import SalesStrategy
from app.agents.interview.strategies.marketing import MarketingStrategy
from app.agents.interview.strategies.default import DefaultStrategy
from app.models.state import ResumeTaskState
from app.core.config import settings
from app.core.logger import logger


class StrategyEngine:
    """策略引擎"""
    
    def __init__(self):
        """初始化策略引擎"""
        self.strategies: Dict[str, InterviewStrategy] = {}
        self._register_builtin_strategies()
    
    def _register_builtin_strategies(self):
        """注册内置策略"""
        builtin_strategies = [
            TechnicalStrategy(),
            TranslationStrategy(),
            SalesStrategy(),
            MarketingStrategy(),
            DefaultStrategy()  # 默认策略放在最后
        ]
        
        for strategy in builtin_strategies:
            self.register_strategy(strategy)
    
    def register_strategy(self, strategy: InterviewStrategy):
        """注册策略"""
        import os
        strategy_name = strategy.get_strategy_name()
        self.strategies[strategy_name] = strategy
        # 只在子进程中输出日志（避免 uvicorn reloader 主进程重复日志）
        # RUN_MAIN='true' 表示在子进程中，不存在表示非 reloader 模式
        run_main = os.environ.get('RUN_MAIN')
        if run_main != 'false':  # 非主进程或非 reloader 模式
            logger.info(f"策略已注册: {strategy_name}, 适用岗位: {strategy.get_target_categories()}")
    
    def select_strategy(self, job_category: Optional[str]) -> InterviewStrategy:
        """
        根据岗位类型选择策略
        
        Args:
            job_category: 岗位类型
            
        Returns:
            选中的策略
        """
        if not job_category:
            logger.warning("岗位类型未识别，使用默认策略")
            return self.strategies.get("default", DefaultStrategy())
        
        # 查找匹配的策略
        for strategy_name, strategy in self.strategies.items():
            if strategy_name == "default":
                continue
            if job_category in strategy.get_target_categories():
                logger.info(f"选择策略: {strategy_name}, 岗位类型: {job_category}")
                return strategy
        
        # 没有匹配的策略，使用默认策略
        logger.info(f"未找到匹配策略，使用默认策略, 岗位类型: {job_category}")
        return self.strategies.get("default", DefaultStrategy())
    
    def generate_question(
        self,
        state: ResumeTaskState,
        critical_gaps: List[Dict[str, str]],
        history_summary: str
    ) -> Dict[str, str]:
        """
        使用选中的策略生成问题
        
        Args:
            state: 当前状态
            critical_gaps: 关键缺口列表
            history_summary: 历史对话摘要
            
        Returns:
            {"question": str, "tips": str}
        """
        strategy = self.select_strategy(state.get("job_category"))
        user_profile = state.get("user_profile")
        return strategy.generate_question(state, critical_gaps, history_summary, user_profile)


# 全局策略引擎实例（延迟初始化，避免在模块导入时执行）
_strategy_engine_instance = None

def get_strategy_engine() -> StrategyEngine:
    """获取策略引擎实例（单例模式，延迟初始化）"""
    global _strategy_engine_instance
    if _strategy_engine_instance is None:
        _strategy_engine_instance = StrategyEngine()
    return _strategy_engine_instance

# 使用类来模拟属性访问，实现延迟初始化
class StrategyEngineProxy:
    """策略引擎代理类（延迟初始化）"""
    def __getattr__(self, name):
        return getattr(get_strategy_engine(), name)
    
    def __call__(self, *args, **kwargs):
        """支持函数调用"""
        engine = get_strategy_engine()
        return engine(*args, **kwargs)

# 为了向后兼容，保留 strategy_engine 变量（延迟初始化）
strategy_engine = StrategyEngineProxy()
