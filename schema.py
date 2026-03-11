"""
FinInsight 状态定义模块

定义 LangGraph 工作流中使用的 GraphState，包含所有节点共享的状态数据。
"""

from typing import TypedDict, List, Dict, Optional, Annotated
from operator import add


class ComplianceRequirement(TypedDict):
    """监管合规要求"""
    requirement_id: str  # 要求编号
    source_url: str  # 来源 URL
    publish_date: str  # 发布日期
    category: str  # 分类（如：风险管理、反洗钱等）
    content: str  # 核心内容
    full_text: str  # 完整原文
    is_mandatory: bool  # 是否为强制性要求


class InternalDocument(TypedDict):
    """内部风险控制文档"""
    doc_id: str  # 文档ID
    doc_name: str  # 文档名称
    doc_type: str  # 文档类型（PDF/Word）
    chunk_id: str  # 文本块ID
    chunk_content: str  # 文本块内容
    similarity: float  # 相似度评分
    metadata: Dict  # 元数据


class GapAnalysisItem(TypedDict):
    """差异分析项"""
    requirement_id: str  # 关联的监管要求ID
    alignment_status: str  # 对齐状态：完全合规/部分缺失/严重违规/监管空白
    risk_level: str  # 风险等级：高/中/低
    comparison_note: str  # 对比说明
    compliance_gap: List[str]  # 合规差距列表
    recommendation: str  # 整改建议
    related_docs: List[str]  # 相关内控文档ID列表


class GraphState(TypedDict):
    """
    LangGraph 工作流状态

    所有节点共享这个状态，通过 Annotated 机制实现状态的累积更新。
    """

    # 输入参数
    query: str  # 用户输入的查询（监管关键词或URL）

    # 中间状态
    research_results: Annotated[List[ComplianceRequirement], add]  # 搜索到的监管条款
    internal_docs: Annotated[List[InternalDocument], add]  # 从向量库检索的内控制度
    gap_analysis: Annotated[List[GapAnalysisItem], add]  # 差异分析结果

    # 最终输出
    final_report: Optional[str]  # 最终的 Markdown 格式合规报告

    # 控制参数
    analysis_depth: int  # 分析深度计数器，用于控制循环次数
    max_depth: int  # 最大分析深度（默认3次）
    feedback_message: Optional[str]  # 分析节点的反馈信息，用于触发回溯

    # 元数据
    timestamp: str  # 分析开始时间
    execution_time: float  # 总执行时间（秒）
    search_keywords: List[str]  # 使用过的搜索关键词
    error_messages: List[str]  # 错误信息列表


def create_initial_state(
    query: str,
    max_depth: int = 3
) -> GraphState:
    """
    创建初始状态

    Args:
        query: 用户输入的查询
        max_depth: 最大分析深度

    Returns:
        初始的 GraphState
    """
    from datetime import datetime

    return {
        "query": query,
        "research_results": [],
        "internal_docs": [],
        "gap_analysis": [],
        "final_report": None,
        "analysis_depth": 0,
        "max_depth": max_depth,
        "feedback_message": None,
        "timestamp": datetime.now().isoformat(),
        "execution_time": 0.0,
        "search_keywords": [],
        "error_messages": [],
    }
