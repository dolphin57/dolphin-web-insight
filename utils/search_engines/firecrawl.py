"""
Firecrawl 搜索引擎实现

基于 Firecrawl API 的搜索引擎实现，擅长深度爬取和清理复杂网页内容。
"""

from typing import List, Optional
from .base import BaseSearchEngine, SearchResult


class FirecrawlSearchEngine(BaseSearchEngine):
    """Firecrawl 搜索引擎"""

    def __init__(
        self,
        api_key: str,
        max_results: int = 10,
        timeout: int = 30,
        scrape_options: Optional[dict] = None
    ):
        """
        初始化 Firecrawl 搜索引擎

        Args:
            api_key: Firecrawl API 密钥
            max_results: 最大结果数量
            timeout: 超时时间（秒）
            scrape_options: 抓取选项
                - formats: 返回格式 (markdown, html, etc.)
                - onlyMainContent: 是否只抓取主要内容
        """
        super().__init__(api_key, max_results, timeout)
        self.scrape_options = scrape_options or {
            "formats": ["markdown", "html"],
            "onlyMainContent": True
        }

        # 延迟导入，避免在未安装时报错
        try:
            from firecrawl import FirecrawlApp
            self.client = FirecrawlApp(api_key=api_key)
        except ImportError:
            raise ImportError(
                "请先安装 firecrawl-py: pip install firecrawl-py"
            )

    def search(self, query: str, **kwargs) -> List[SearchResult]:
        """
        执行 Firecrawl 搜索

        Args:
            query: 搜索查询
            **kwargs: 额外参数
                - pageOptions: 页面选项
                - searchOptions: 搜索选项

        Returns:
            搜索结果列表
        """
        try:
            self.logger.info(f"开始 Firecrawl 搜索: {query}")

            # 准备搜索参数
            search_params = {
                "query": query,
                "pageOptions": {
                    **self.scrape_options,
                    **kwargs.get("pageOptions", {})
                }
            }

            # 执行搜索
            import time
            start_time = time.time()

            response = self.client.search(**search_params)

            elapsed_time = time.time() - start_time
            self.logger.info(f"Firecrawl 搜索完成，耗时: {elapsed_time:.2f}秒")

            # 解析结果
            results = []
            for item in response.get("data", [])[:self.max_results]:
                # Firecrawl 返回的格式可能有所不同
                metadata = item.get("metadata", {})

                result = SearchResult(
                    url=item.get("url", ""),
                    title=metadata.get("title", item.get("url", "")),
                    content=item.get("markdown", item.get("content", "")),
                    full_html=item.get("html"),
                    publish_date=metadata.get("publishedDate"),
                    metadata={
                        "engine": "firecrawl",
                        "source": "firecrawl",
                        **metadata
                    }
                )
                results.append(result)

            self.logger.info(f"获取 {len(results)} 条搜索结果")
            return results

        except Exception as e:
            self.logger.error(f"Firecrawl 搜索失败: {str(e)}")
            raise

    def get_engine_name(self) -> str:
        """获取搜索引擎名称"""
        return "Firecrawl"
