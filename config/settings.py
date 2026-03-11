"""
FinInsight 配置管理模块

使用 pydantic-settings 管理应用配置，支持从环境变量和 .env 文件加载。
"""

from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class SearchEngineConfig(BaseSettings):
    """搜索引擎配置"""

    type: str = Field(
        default="tavily",
        description="搜索引擎类型：tavily 或 firecrawl"
    )
    api_key: str = Field(
        default="",
        description="搜索引擎 API Key"
    )
    max_results: int = Field(
        default=10,
        description="最大搜索结果数量"
    )
    timeout: int = Field(
        default=30,
        description="搜索超时时间（秒）"
    )

    class Config:
        env_prefix = "SEARCH_"


class VectorDBConfig(BaseSettings):
    """向量数据库配置（Zilliz Cloud）"""

    endpoint: str = Field(
        default="",
        description="Zilliz Cloud API 地址"
    )
    api_key: str = Field(
        default="",
        description="Zilliz Cloud API Key"
    )
    collection_name: str = Field(
        default="fininsight_docs",
        description="集合名称"
    )
    dimension: int = Field(
        default=768,
        description="向量维度（sentence-transformers 默认768）"
    )

    class Config:
        env_prefix = "ZILLIZ_"


class LLMConfig(BaseSettings):
    """大语言模型配置（DashScope）"""

    api_key: str = Field(
        default="",
        description="DashScope API Key"
    )
    model_name: str = Field(
        default="qwen3-large",
        description="模型名称"
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="温度参数"
    )
    max_tokens: int = Field(
        default=2000,
        description="最大生成 token 数"
    )
    timeout: int = Field(
        default=60,
        description="调用超时时间（秒）"
    )
    max_retries: int = Field(
        default=3,
        description="最大重试次数"
    )

    class Config:
        env_prefix = "DASHSCOPE_"


class AppConfig(BaseSettings):
    """应用配置"""

    max_analysis_depth: int = Field(
        default=3,
        description="最大分析深度"
    )
    similarity_threshold: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="向量检索相似度阈值"
    )
    log_level: str = Field(
        default="INFO",
        description="日志级别"
    )
    log_file: str = Field(
        default="logs/fininsight.log",
        description="日志文件路径"
    )
    reports_dir: str = Field(
        default="reports",
        description="报告输出目录"
    )

    class Config:
        env_prefix = "APP_"


class Settings(BaseSettings):
    """全局配置"""

    search: SearchEngineConfig = Field(default_factory=SearchEngineConfig)
    vectordb: VectorDBConfig = Field(default_factory=VectorDBConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    app: AppConfig = Field(default_factory=AppConfig)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


# 全局配置实例
settings = Settings()


def validate_config() -> bool:
    """
    验证配置是否完整

    Returns:
        配置是否有效
    """
    errors = []

    # 检查必需的 API Key
    if not settings.search.api_key:
        errors.append("未配置搜索引擎 API Key (SEARCH_API_KEY)")

    if not settings.vectordb.api_key:
        errors.append("未配置向量数据库 API Key (ZILLIZ_API_KEY)")

    if not settings.llm.api_key:
        errors.append("未配置大模型 API Key (DASHSCOPE_API_KEY)")

    if errors:
        print("配置验证失败：")
        for error in errors:
            print(f"  - {error}")
        return False

    return True
