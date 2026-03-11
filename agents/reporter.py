"""
Reporter Agent - 报告生成智能体

负责生成专业的金融合规报告，包含原文引用和整改建议。
"""

import logging
from datetime import datetime
from typing import List, Dict
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.llms import Tongyi

from schema import GraphState


class ReporterAgent:
    """报告生成智能体"""

    def __init__(
        self,
        llm_api_key: str,
        llm_model: str = "qwen3-large"
    ):
        """
        初始化 Reporter Agent

        Args:
            llm_api_key: 大模型 API Key (DashScope)
            llm_model: 模型名称
        """
        self.logger = logging.getLogger(__name__)

        # 初始化大模型
        self.llm = Tongyi(
            dashscope_api_key=llm_api_key,
            model_name=llm_model,
            temperature=0.5  # 中等偏低，确保报告专业性和准确性
        )

        self.logger.info("Reporter Agent 初始化完成")

    def generate_report(self, state: GraphState) -> GraphState:
        """
        生成合规报告

        Args:
            state: 当前图状态

        Returns:
            更新后的图状态
        """
        query = state["query"]
        research_results = state["research_results"]
        gap_analysis = state["gap_analysis"]

        self.logger.info("开始生成合规报告")

        try:
            # 生成报告
            report = self._generate_full_report(query, research_results, gap_analysis, state)

            state["final_report"] = report

            self.logger.info("合规报告生成完成")

            return state

        except Exception as e:
            self.logger.error(f"生成报告失败: {str(e)}")
            state["error_messages"].append(f"Reporter 错误: {str(e)}")
            return state

    def _generate_full_report(
        self,
        query: str,
        research_results: List[Dict],
        gap_analysis: List[Dict],
        state: GraphState
    ) -> str:
        """
        生成完整报告

        Args:
            query: 查询内容
            research_results: 监管要求列表
            gap_analysis: 差异分析列表
            state: 图状态

        Returns:
            Markdown 格式的报告
        """
        # 生成报告的各个部分
        header = self._generate_header(query, state)
        executive_summary = self._generate_executive_summary(research_results, gap_analysis)
        detailed_analysis = self._generate_detailed_analysis(research_results, gap_analysis)
        risk_assessment = self._generate_risk_assessment(gap_analysis)
        recommendations = self._generate_recommendations(gap_analysis)
        appendix = self._generate_appendix(research_results)

        # 组装完整报告
        report = f"{header}\n\n{executive_summary}\n\n{detailed_analysis}\n\n{risk_assessment}\n\n{recommendations}\n\n{appendix}"

        return report

    def _generate_header(self, query: str, state: GraphState) -> str:
        """生成报告头部"""
        date = datetime.now().strftime("%Y年%m月%d日")
        return f"""# 金融合规分析报告

**报告主题**: {query}

**生成时间**: {date}

**分析深度**: {state["analysis_depth"]} 轮

**搜索关键词**: {", ".join(state["search_keywords"][:5])}{"..." if len(state["search_keywords"]) > 5 else ""}

---

"""

    def _generate_executive_summary(
        self,
        research_results: List[Dict],
        gap_analysis: List[Dict]
    ) -> str:
        """生成执行摘要"""
        # 统计信息
        total_requirements = len(research_results)
        fully_compliant = sum(1 for item in gap_analysis if item["alignment_status"] == "完全合规")
        high_risk = sum(1 for item in gap_analysis if item["risk_level"] == "高")

        return f"""## 执行摘要

本报告基于 **{total_requirements}** 条监管合规要求进行深度分析，涵盖多个监管领域。

### 关键发现

- **监管要求总数**: {total_requirements} 条
- **完全合规**: {fully_compliant} 条 ({(fully_compliant/total_requirements*100):.1f}%)
- **高风险项目**: {high_risk} 条
- **需关注项目**: {total_requirements - fully_compliant} 条

### 总体评估

{"✅ 合规状况良好，大部分监管要求已得到有效覆盖。" if high_risk == 0 else f"⚠️  发现 {high_risk} 个高风险合规问题，需立即采取措施。"}
"""

    def _generate_detailed_analysis(
        self,
        research_results: List[Dict],
        gap_analysis: List[Dict]
    ) -> str:
        """生成详细分析部分"""
        category_groups = self._group_by_category(research_results, gap_analysis)

        content = "## 详细差异分析\n\n"

        for category, items in category_groups.items():
            content += f"### {category}\n\n"

            for requirement_id, data in items:
                requirement = data["requirement"]
                analysis = data["analysis"]

                status_emoji = {
                    "完全合规": "✅",
                    "部分缺失": "⚠️",
                    "严重违规": "❌",
                    "监管空白": "ℹ️"
                }.get(analysis["alignment_status"], "❓")

                risk_emoji = {
                    "高": "🔴",
                    "中": "🟡",
                    "低": "🟢"
                }.get(analysis["risk_level"], "⚪")

                content += f"""#### {requirement_id} - {status_emoji} {analysis['alignment_status']} {risk_emoji} {analysis['risk_level']}风险

**来源**: [{requirement['source_url']}]({requirement['source_url']})
**发布日期**: {requirement['publish_date']}

#### 监管要求
> {requirement['content']}

#### 对比分析
{analysis['comparison_note']}

**合规差距**: {", ".join(analysis['compliance_gap']) if analysis['compliance_gap'] else "无"}

**整改建议**: {analysis['recommendation']}

**相关制度**: {", ".join(analysis['related_docs']) if analysis['related_docs'] else "未找到相关制度"}

---

"""

        return content

    def _generate_risk_assessment(self, gap_analysis: List[Dict]) -> str:
        """生成风险评估部分"""
        high_risk_items = [item for item in gap_analysis if item["risk_level"] == "高"]
        medium_risk_items = [item for item in gap_analysis if item["risk_level"] == "中"]

        content = "## 风险评估\n\n"

        if high_risk_items:
            content += "### 高风险项（需立即处理）\n\n"
            for item in high_risk_items:
                content += f"- **{item['requirement_id']}**: {item['comparison_note'][:100]}...\n"
            content += "\n"

        if medium_risk_items:
            content += "### 中风险项（需在3个月内处理）\n\n"
            for item in medium_risk_items:
                content += f"- **{item['requirement_id']}**: {item['comparison_note'][:100]}...\n"
            content += "\n"

        return content

    def _generate_recommendations(self, gap_analysis: List[Dict]) -> str:
        """生成整改建议部分"""
        # 提取所有独特的建议
        recommendations = {}
        for item in gap_analysis:
            rec = item['recommendation']
            if rec not in recommendations:
                recommendations[rec] = []
            recommendations[rec].append(item['requirement_id'])

        content = "## 整改建议\n\n"

        for recommendation, req_ids in sorted(recommendations.items(), key=lambda x: len(x[1]), reverse=True):
            content += f"**涉及要求**: {', '.join(req_ids)}\n\n"
            content += f"{recommendation}\n\n---\n\n"

        return content

    def _generate_appendix(self, research_results: List[Dict]) -> str:
        """生成附录"""
        content = "## 附录：监管要求详情\n\n"

        for req in research_results:
            content += f"""### {req['requirement_id']}

**分类**: {req['category']}
**来源**: {req['source_url']}
**发布日期**: {req['publish_date']}
**是否强制性**: {'是' if req['is_mandatory'] else '否'}

#### 完整要求内容
{req['full_text']}

---

"""

        return content

    def _group_by_category(
        self,
        research_results: List[Dict],
        gap_analysis: List[Dict]
    ) -> Dict[str, List]:
        """按分类分组分析结果"""
        # 创建映射
        req_map = {req['requirement_id']: req for req in research_results}
        analysis_map = {item['requirement_id']: item for item in gap_analysis}

        # 分组
        groups = {}
        for req_id, req in req_map.items():
            category = req['category']
            if category not in groups:
                groups[category] = []

            groups[category].append({
                "requirement": req,
                "analysis": analysis_map.get(req_id, {})
            })

        return groups
