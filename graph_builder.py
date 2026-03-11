"""
LangGraph 工作流构建器

负责构建和管理 LangGraph StateGraph 工作流，实现合规分析的自动化流程。
"""

import logging
import time
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, END

from schema import GraphState
from agents import ResearcherAgent, AuditorAgent, AnalystAgent, ReporterAgent
from config import settings


def build_graph() -> StateGraph:
    """
    构建 LangGraph 工作流

    工作流程：
    1. research - 深度调研：搜索监管要求
    2. audit - 内部审计：检索相关内控制度
    3. analyze - 差异分析：逐条对齐分析
    4. report - 报告生成：生成合规报告

    条件判断：
    - 如果分析深度 < 最大深度 且有反馈消息 → 回溯到 research
    - 否则 → 进入 report

    Returns:
        配置好的 StateGraph 实例
    """
    logger = logging.getLogger(__name__)

    # 初始化智能体
    researcher = ResearcherAgent(
        search_engine_type=settings.search.type,
        search_api_key=settings.search.api_key,
        llm_api_key=settings.llm.api_key,
        llm_model=settings.llm.model_name
    )

    auditor = AuditorAgent(
        milvus_endpoint=settings.vectordb.endpoint,
        milvus_token=settings.vectordb.api_key,
        collection_name=settings.vectordb.collection_name,
        llm_api_key=settings.llm.api_key,
        llm_model=settings.llm.model_name,
        similarity_threshold=settings.app.similarity_threshold
    )

    analyst = AnalystAgent(
        llm_api_key=settings.llm.api_key,
        llm_model=settings.llm.model_name
    )

    reporter = ReporterAgent(
        llm_api_key=settings.llm.api_key,
        llm_model=settings.llm.model_name
    )

    # 创建图
    workflow = StateGraph(GraphState)

    # 添加节点
    workflow.add_node("research", research_node_wrapper(researcher.research))
    workflow.add_node("audit", audit_node_wrapper(auditor.audit))
    workflow.add_node("analyze", analyze_node_wrapper(analyst.analyze))
    workflow.add_node("report", report_node_wrapper(reporter.generate_report))

    # 设置入口
    workflow.set_entry_point("research")

    # 添加边
    # research → audit
    workflow.add_edge("research", "audit")

    # audit → analyze
    workflow.add_edge("audit", "analyze")

    # analyze → 条件判断
    workflow.add_conditional_edges(
        "analyze",
        should_continue_research,
        {
            "continue": "research",  # 继续调研
            "report": "report"       # 生成报告
        }
    )

    # report → END
    workflow.add_edge("report", END)

    logger.info("LangGraph 工作流构建完成")
    return workflow


def research_node_wrapper(research_func):
    """
    Research 节点包装器

    Args:
        research_func: Researcher Agent 的 research 方法

    Returns:
        包装后的节点函数
    """
    def wrapper(state: GraphState) -> GraphState:
        logger = logging.getLogger(__name__)
        logger.info("=" * 60)
        logger.info("进入 Research 节点")

        start_time = time.time()
        result = research_func(state)
        elapsed_time = time.time() - start_time

        logger.info(f"Research 节点完成，耗时: {elapsed_time:.2f}秒")
        logger.info("=" * 60)

        return result

    return wrapper


def audit_node_wrapper(audit_func):
    """
    Audit 节点包装器

    Args:
        audit_func: Auditor Agent 的 audit 方法

    Returns:
        包装后的节点函数
    """
    def wrapper(state: GraphState) -> GraphState:
        logger = logging.getLogger(__name__)
        logger.info("=" * 60)
        logger.info("进入 Audit 节点")

        start_time = time.time()
        result = audit_func(state)
        elapsed_time = time.time() - start_time

        logger.info(f"Audit 节点完成，耗时: {elapsed_time:.2f}秒")
        logger.info("=" * 60)

        return result

    return wrapper


def analyze_node_wrapper(analyze_func):
    """
    Analyze 节点包装器

    Args:
        analyze_func: Analyst Agent 的 analyze 方法

    Returns:
        包装后的节点函数
    """
    def wrapper(state: GraphState) -> GraphState:
        logger = logging.getLogger(__name__)
        logger.info("=" * 60)
        logger.info("进入 Analyze 节点")

        start_time = time.time()
        result = analyze_func(state)
        elapsed_time = time.time() - start_time

        logger.info(f"Analyze 节点完成，耗时: {elapsed_time:.2f}秒")
        logger.info("=" * 60)

        return result

    return wrapper


def report_node_wrapper(report_func):
    """
    Report 节点包装器

    Args:
        report_func: Reporter Agent 的 generate_report 方法

    Returns:
        包装后的节点函数
    """
    def wrapper(state: GraphState) -> GraphState:
        logger = logging.getLogger(__name__)
        logger.info("=" * 60)
        logger.info("进入 Report 节点")

        start_time = time.time()
        result = report_func(state)
        elapsed_time = time.time() - start_time

        logger.info(f"Report 节点完成，耗时: {elapsed_time:.2f}秒")
        logger.info("=" * 60)

        return result

    return wrapper


def should_continue_research(
    state: GraphState
) -> Literal["continue", "report"]:
    """
    判断是否继续调研

    Args:
        state: 当前图状态

    Returns:
        "continue" 或 "report"
    """
    logger = logging.getLogger(__name__)

    analysis_depth = state["analysis_depth"]
    max_depth = state["max_depth"]
    feedback_message = state.get("feedback_message")

    # 如果已达到最大深度，强制生成报告
    if analysis_depth >= max_depth:
        logger.info(f"已达到最大分析深度 ({max_depth})，停止调研")
        return "report"

    # 如果有反馈消息，说明需要进一步调研
    if feedback_message:
        logger.info(f"检测到反馈: {feedback_message}")
        logger.info(f"当前分析深度: {analysis_depth}，继续调研")
        return "continue"

    # 否则生成报告
    logger.info("分析充分，生成报告")
    return "report"


def compile_workflow() ->:
    """
    编译工作流为可执行对象

    Returns:
        可执行的工作流对象
    """
    workflow = build_graph()
    app = workflow.compile()

    logging.getLogger(__name__).info("工作流编译完成")
    return app


def run_workflow(query: str) -> GraphState:
    """
    运行工作流

    Args:
        query: 查询内容

    Returns:
        最终的图状态
    """
    import logging
    logger = logging.getLogger(__name__)
    logger.info("=" * 60)
    logger.info(f"开始运行合规分析工作流")
    logger.info(f"查询内容: {query}")
    logger.info("=" * 60)

    start_time = time.time()

    # 编译工作流
    app = compile_workflow()

    # 创建初始状态
    from schema import create_initial_state
    initial_state = create_initial_state(query, max_depth=settings.app.max_analysis_depth)

    # 执行工作流
    try:
        logger.info("开始执行工作流...")
        final_state = app.invoke(initial_state)

        # 计算总执行时间
        total_time = time.time() - start_time
        final_state["execution_time"] = total_time

        logger.info("=" * 60)
        logger.info(f"工作流执行完成，总耗时: {total_time:.2f}秒")
        logger.info(f"分析深度: {final_state['analysis_depth']}")
        logger.info(f"合规要求数量: {len(final_state['research_results'])}")
        logger.info(f"差异分析数量: {len(final_state['gap_analysis'])}")
        logger.info("=" * 60)

        return final_state

    except Exception as e:
        logger.error(f"工作流执行失败: {str(e)}")
        raise
