"""
Tavily 搜索引擎实现

基于 Tavily API 的搜索引擎实现，提供快速的网络搜索能力。
"""

from typing import List, Optional
from .base import BaseSearchEngine, SearchResult


class TavilySearchEngine(BaseSearchEngine):
    """Tavily 搜索引擎"""

    def __init__(
        self,
        api_key: str,
        max_results: int = 10,
        timeout: int = 30,
        include_domains: Optional[List[str]] = None
    ):
        """
        初始化 Tavily 搜索引擎

        Args:
            api_key: Tavily API 密钥
            max_results: 最大结果数量（Tavily 默认最多10）
            timeout: 超时时间（秒）
            include_domains: 限制在指定域名内搜索
        """
        super().__init__(api_key, max_results, timeout)
        self.include_domains = include_domains or []

        # 延迟导入，避免在未安装时报错
        try:
            from tavily import TavilyClient
            self.client = TavilyClient(api_key=api_key)
        except ImportError:
            raise ImportError(
                "请先安装 tavily-python: pip install tavily-python"
            )

    def search(self, query: str, **kwargs) -> List[SearchResult]:
        """
        执行 Tavily 搜索

        Args:
            query: 搜索查询
            **kwargs: 额外参数
                - search_depth: 搜索深度 (basic/advanced)
                - include_answer_content: 是否包含答案内容
                - include_raw_content: 是否包含原始内容

        Returns:
            搜索结果列表
        """
        try:
            self.logger.info(f"开始 Tavily 搜索: {query}")

            # 准备搜索参数
            search_params = {
                "query": query,
                "max_results": min(self.max_results, 10),  # Tavily 最多 10 个结果
                "search_depth": kwargs.get("search_depth", "advanced"),
                "include_answer_content": kwargs.get("include_answer_content", True),
                "include_raw_content": kwargs.get("include_raw_content", True),
            }

            # 添加域名限制
            if self.include_domains:
                search_params["include_domains"] = self.include_domains

            # 执行搜索
            import time
            start_time = time.time()

            response = self.client.search(**search_params)

            elapsed_time = time.time() - start_time
            self.logger.info(f"Tavily 搜索完成，耗时: {elapsed_time:.2f}秒")

            # 解析结果
            results = []
            for item in response.get("results", []):
                result = SearchResult(
                    url=item.get("url", ""),
                    title=item.get("title", ""),
                    content=item.get("content", ""),
                    publish_date=item.get("publishedDate"),
                    metadata={
                        "score": item.get("score", 0),
                        "engine": "tavily"
                    }
                )
                results.append(result)

            self.logger.info(f"获取 {len(results)} 条搜索结果")
            return results

        except Exception as e:
            self.logger.error(f"Tavily 搜索失败: {str(e)}")
            raise

    def get_engine_name(self) -> str:
        """获取搜索引擎名称"""
        return "Tavily"
