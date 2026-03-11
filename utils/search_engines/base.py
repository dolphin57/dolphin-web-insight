"""
搜索引擎抽象基类

定义搜索引擎的统一接口，支持灵活切换不同的搜索引擎实现。
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class SearchResult:
    """搜索结果"""
    url: str  # 原文链接
    title: str  # 标题
    content: str  # 清理后的文本内容
    full_html: Optional[str] = None  # 完整 HTML（可选）
    publish_date: Optional[str] = None  # 发布日期（可选）
    metadata: Dict = None  # 扩展元数据

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class BaseSearchEngine(ABC):
    """
    搜索引擎抽象基类

    所有搜索引擎实现必须继承此类并实现 search 方法。
    """

    def __init__(self, api_key: str, max_results: int = 10, timeout: int = 30):
        """
        初始化搜索引擎

        Args:
            api_key: API 密钥
            max_results: 最大结果数量
            timeout: 超时时间（秒）
        """
        self.api_key = api_key
        self.max_results = max_results
        self.timeout = timeout
        self.logger = self._setup_logger()

    def _setup_logger(self):
        """设置日志"""
        import logging
        logger = logging.getLogger(self.__class__.__name__)
        logger.setLevel(logging.DEBUG)
        return logger

    @abstractmethod
    def search(self, query: str, **kwargs) -> List[SearchResult]:
        """
        执行搜索

        Args:
            query: 搜索查询
            **kwargs: 额外参数

        Returns:
            搜索结果列表

        Raises:
            Exception: 搜索失败时抛出异常
        """
        pass

    @abstractmethod
    def get_engine_name(self) -> str:
        """
        获取搜索引擎名称

        Returns:
            搜索引擎名称
        """
        pass

    def clean_content(self, html_content: str) -> str:
        """
        清理 HTML 内容，提取纯文本

        Args:
            html_content: HTML 内容

        Returns:
            清理后的文本内容
        """
        try:
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(html_content, 'html.parser')

            # 移除脚本和样式
            for script in soup(["script", "style"]):
                script.decompose()

            # 提取文本
            text = soup.get_text()

            # 清理空白字符
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)

            return text
        except Exception as e:
            self.logger.error(f"清理 HTML 内容失败: {str(e)}")
            return html_content
