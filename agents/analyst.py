"""
Analyst Agent - 分析智能体

负责执行逐条对齐分析，识别合规差距，评估风险等级。
"""

import logging
from typing import List, Dict
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.llms import Tongyi

from schema import GapAnalysisItem, GraphState


class AnalystAgent:
    """分析智能体"""

    def __init__(
        self,
        llm_api_key: str,
        llm_model: str = "qwen3-large"
    ):
        """
        初始化 Analyst Agent

        Args:
            llm_api_key: 大模型 API Key (DashScope)
            llm_model: 模型名称
        """
        self.logger = logging.getLogger(__name__)

        # 初始化大模型
        self.llm = Tongyi(
            dashscope_api_key=llm_api_key,
            model_name=llm_model,
            temperature=0.4  # 中等温度，平衡创造性和准确性
        )

        # 创建分析提示模板
        self.analysis_prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一位专业的金融合规分析师。你的任务是对监管合规要求与内部风险控制制度进行逐条对齐分析。

请根据以下标准进行分析：

**对齐状态分类：**
1. 完全合规：内部制度完全覆盖监管要求，无差异
2. 部分缺失：内部制度存在但未能完全满足监管要求，需要补充
3. 严重违规：内部制度与监管要求相悖或完全缺失对应制度
4. 监管空白：监管要求不明确或内部制度超出监管要求

**风险等级评估：**
- 高风险：完全缺失对应制度，且属于强制性监管要求
- 中风险：部分覆盖，关键条款缺失或执行细节不完善
- 低风险：制度存在但需要优化或补充说明

**输出格式为 JSON，包含以下字段：**
- requirement_id: 监管要求ID
- alignment_status: 对齐状态（完全合规/部分缺失/严重违规/监管空白）
- risk_level: 风险等级（高/中/低）
- comparison_note: 对比说明（详细描述对比结果）
- compliance_gap: 合规差距列表（如果存在）
- recommendation: 整改建议（具体的可执行措施）
- related_docs: 相关内控文档ID列表（如果存在相关制度）"""),
            ("user", """监管合规要求:
要求ID: {requirement_id}
分类: {category}
核心内容: {content}
是否强制性: {is_mandatory}

相关内控制度:
{internal_docs_info}

请进行逐条对齐分析。""")
        ])

        self.logger.info("Analyst Agent 初始化完成")

    def analyze(self, state: GraphState) -> GraphState:
        """
        执行差异分析

        Args:
            state: 当前图状态

        Returns:
            更新后的图状态
        """
        research_results = state["research_results"]
        internal_docs = state["internal_docs"]

        if not research_results:
            self.logger.warning("没有监管合规要求可供分析")
            return state

        self.logger.info(f"开始差异分析，共 {len(research_results)} 条合规要求")

        try:
            # 为每条合规要求进行分析
            gap_analysis = []
            for requirement in research_results:
                analysis_item = self._analyze_requirement(requirement, internal_docs)
                gap_analysis.append(analysis_item)

            # 添加到结果列表
            state["gap_analysis"] = gap_analysis

            self.logger.info(f"分析完成，共 {len(gap_analysis)} 条分析结果")

            # 统计风险分布
            self._log_risk_distribution(gap_analysis)

            # 判断是否需要进一步调研
            if self._need_further_research(gap_analysis):
                feedback = (
                    "分析发现存在重要的合规盲区，"
                    "建议进一步搜索相关监管细则或行业实践。"
                )
                state["feedback_message"] = feedback
                self.logger.info("检测到合规盲区，建议进一步调研")
            else:
                state["feedback_message"] = None

            return state

        except Exception as e:
            self.logger.error(f"差异分析失败: {str(e)}")
            state["error_messages"].append(f"Analyst 错误: {str(e)}")
            return state

    def _analyze_requirement(
        self,
        requirement: Dict,
        internal_docs: List[Dict]
    ) -> GapAnalysisItem:
        """
        分析单条合规要求

        Args:
            requirement: 合规要求
            internal_docs: 内部文档列表

        Returns:
            差异分析项
        """
        try:
            # 筛选出与该要求相关的文档
            related_docs = self._filter_related_docs(requirement, internal_docs)

            # 格式化相关文档信息
            internal_docs_info = self._format_internal_docs(related_docs)

            # 使用大模型进行分析
            messages = self.analysis_prompt.format_messages(
                requirement_id=requirement["requirement_id"],
                category=requirement["category"],
                content=requirement["content"],
                is_mandatory="是" if requirement["is_mandatory"] else "否",
                internal_docs_info=internal_docs_info
            )

            response = self.llm.invoke(messages)

            import json
            analysis_data = json.loads(response.content)

            # 添加相关文档ID
            analysis_data["related_docs"] = [
                doc["doc_id"] for doc in related_docs
            ]

            return GapAnalysisItem(analysis_data)

        except Exception as e:
            self.logger.error(
                f"分析要求 {requirement['requirement_id']} 失败: {str(e)}"
            )
            # 返回默认分析结果
            return GapAnalysisItem({
                "requirement_id": requirement["requirement_id"],
                "alignment_status": "未知",
                "risk_level": "中",
                "comparison_note": f"分析失败: {str(e)}",
                "compliance_gap": [],
                "recommendation": "请手动审查此要求",
                "related_docs": []
            })

    def _filter_related_docs(
        self,
        requirement: Dict,
        internal_docs: List[Dict]
    ) -> List[Dict]:
        """
        筛选与要求相关的文档

        Args:
            requirement: 合规要求
            internal_docs: 内部文档列表

        Returns:
            相关文档列表
        """
        # 简单策略：使用相似度筛选
        # 这里可以根据需要实现更复杂的关联逻辑

        related = []
        for doc in internal_docs:
            # 使用相似度阈值筛选
            if doc["similarity"] >= 0.6:  # 略低于全局阈值，包含更多潜在相关文档
                related.append(doc)

        return related

    def _format_internal_docs(self, docs: List[Dict]) -> str:
        """
        格式化内部文档信息

        Args:
            docs: 文档列表

        Returns:
            格式化后的字符串
        """
        if not docs:
            return "未找到相关内控制度"

        formatted = []
        for doc in docs:
            info = (
                f"文档名称: {doc['doc_name']}\n"
                f"文档类型: {doc['doc_type']}\n"
                f"相似度: {doc['similarity']:.2f}\n"
                f"内容片段: {doc['chunk_content'][:300]}...\n"
            )
            formatted.append(info)

        return "\n\n".join(formatted)

    def _need_further_research(self, gap_analysis: List[Dict]) -> bool:
        """
        判断是否需要进一步调研

        Args:
            gap_analysis: 差异分析列表

        Returns:
            是否需要进一步调研
        """
        # 如果存在高风险或严重违规的项目，建议进一步调研
        for item in gap_analysis:
            if (item["risk_level"] == "高" or
                item["alignment_status"] == "严重违规" or
                item["alignment_status"] == "监管空白"):
                return True

        return False

    def _log_risk_distribution(self, gap_analysis: List[Dict]):
        """
        记录风险分布统计

        Args:
            gap_analysis: 差异分析列表
        """
        if not gap_analysis:
            return

        # 统计风险等级
        risk_counts = {"高": 0, "中": 0, "低": 0}
        for item in gap_analysis:
            risk_level = item["risk_level"]
            if risk_level in risk_counts:
                risk_counts[risk_level] += 1

        # 统计对齐状态
        status_counts = {
            "完全合规": 0,
            "部分缺失": 0,
            "严重违规": 0,
            "监管空白": 0
        }
        for item in gap_analysis:
            status = item["alignment_status"]
            if status in status_counts:
                status_counts[status] += 1

        self.logger.info("风险等级分布:")
        for level, count in risk_counts.items():
            self.logger.info(f"  {level}: {count}")

        self.logger.info("对齐状态分布:")
        for status, count in status_counts.items():
            self.logger.info(f"  {status}: {count}")
