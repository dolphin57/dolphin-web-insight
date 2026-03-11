"""
搜索引擎模块

提供搜索引擎的工厂方法和统一接口。
"""

from .base import BaseSearchEngine, SearchResult
from .tavily import TavilySearchEngine
from .firecrawl import FirecrawlSearchEngine


def create_search_engine(
    engine_type: str,
    api_key: str,
    max_results: int = 10,
    timeout: int = 30,
    **kwargs
) -> BaseSearchEngine:
    """
    创建搜索引擎实例

    Args:
        engine_type: 搜索引擎类型 ('tavily' 或 'firecrawl')
        api_key: API 密钥
        max_results: 最大结果数量
        timeout: 超时时间（秒）
        **kwargs: 额外参数

    Returns:
        搜索引擎实例

    Raises:
        ValueError: 不支持的搜索引擎类型
    """
    engine_type = engine_type.lower().strip()

    if engine_type == "tavily":
        return TavilySearchEngine(api_key, max_results, timeout, **kwargs)
    elif engine_type == "firecrawl":
        return FirecrawlSearchEngine(api_key, max_results, timeout, **kwargs)
    else:
        raise ValueError(
            f"不支持的搜索引擎类型: {engine_type}。"
            f"支持的类型: 'tavily', 'firecrawl'"
        )


__all__ = [
    "BaseSearchEngine",
    "SearchResult",
    "TavilySearchEngine",
    "FirecrawlSearchEngine",
    "create_search_engine",
]
