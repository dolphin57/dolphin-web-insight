"""
Researcher Agent - 深度调研智能体

负责搜索监管官网、提取合规要求，并支持递归搜索以获取完整信息。
"""

import logging
from typing import List, Dict
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.llms import Tongyi

from schema import ComplianceRequirement, GraphState
from utils.search_engines import create_search_engine


class ResearcherAgent:
    """深度调研智能体"""

    def __init__(
        self,
        search_engine_type: str,
        search_api_key: str,
        llm_api_key: str,
        llm_model: str = "qwen3-large"
    ):
        """
        初始化 Researcher Agent

        Args:
            search_engine_type: 搜索引擎类型（tavily/firecrawl）
            search_api_key: 搜索引擎 API Key
            llm_api_key: 大模型 API Key (DashScope)
            llm_model: 模型名称
        """
        self.logger = logging.getLogger(__name__)

        # 初始化搜索引擎
        self.search_engine = create_search_engine(
            engine_type=search_engine_type,
            api_key=search_api_key,
            max_results=10
        )

        # 初始化大模型
        self.llm = Tongyi(
            dashscope_api_key=llm_api_key,
            model_name=llm_model,
            temperature=0.7
        )

        # 创建提取提示模板
        self.extraction_prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一位专业的金融合规分析师。你的任务是从给定的搜索结果中提取出监管合规要求。

请按照以下格式提取信息：
1. 识别核心合规要求
2. 提取要求的详细信息
3. 分类要求类型（如：风险管理、反洗钱、数据保护等）
4. 判断是否为强制性要求
5. 提取发布日期（如果存在）

输出格式为 JSON，包含以下字段：
- requirement_id: 要求编号（自动生成）
- source_url: 来源 URL
- publish_date: 发布日期（格式：YYYY-MM-DD，如无法确定则使用"未知"）
- category: 分类
- content: 核心内容（简洁描述）
- full_text: 完整原文（保留关键细节）
- is_mandatory: 是否强制性（true/false）

如果搜索结果不包含监管信息，则返回空列表。"""),
            ("user", """搜索查询: {query}

搜索结果:
{search_results}

请提取出其中包含的所有监管合规要求。""")
        ])

        self.logger.info("Researcher Agent 初始化完成")

    def research(self, state: GraphState) -> GraphState:
        """
        执行深度调研

        Args:
            state: 当前图状态

        Returns:
            更新后的图状态
        """
        query = state["query"]
        analysis_depth = state["analysis_depth"]

        self.logger.info(f"开始第 {analysis_depth + 1} 轮深度调研")
        self.logger.info(f"搜索查询: {query}")

        try:
            # 步骤1: 执行搜索
            search_results = self._perform_search(query)
            state["search_keywords"].append(query)

            # 步骤2: 提取合规要求
            compliance_requirements = self._extract_requirements(query, search_results)

            # 步骤3: 添加到结果列表
            # state["research_results"] 会自动累积（因为带有 Annotated[List, add]）
            state["research_results"] = compliance_requirements

            self.logger.info(f"本轮调研完成，提取到 {len(compliance_requirements)} 条合规要求")
            self.logger.info(f"累计已提取 {len(state['research_results'])} 条合规要求")

            # 步骤4: 判断是否需要进一步搜索
            if analysis_depth < state["max_depth"] and self._need_further_search(state):
                feedback = self._generate_feedback(state)
                state["feedback_message"] = feedback
                self.logger.info("检测到信息不完整，建议进一步搜索")
            else:
                state["feedback_message"] = None
                self.logger.info("信息已充分，结束搜索")

            # 更新分析深度
            state["analysis_depth"] += 1

            return state

        except Exception as e:
            self.logger.error(f"深度调研失败: {str(e)}")
            state["error_messages"].append(f"Researcher 错误: {str(e)}")
            return state

    def _perform_search(self, query: str) -> List[Dict]:
        """
        执行搜索

        Args:
            query: 搜索查询

        Returns:
            搜索结果列表
        """
        try:
            results = self.search_engine.search(query)
            return [
                {
                    "url": r.url,
                    "title": r.title,
                    "content": r.content,
                    "publish_date": r.publish_date
                }
                for r in results
            ]
        except Exception as e:
            self.logger.error(f"搜索执行失败: {str(e)}")
            return []

    def _extract_requirements(
        self,
        query: str,
        search_results: List[Dict]
    ) -> List[ComplianceRequirement]:
        """
        从搜索结果中提取合规要求

        Args:
            query: 搜索查询
            search_results: 搜索结果

        Returns:
            合规要求列表
        """
        if not search_results:
            self.logger.warning("搜索结果为空")
            return []

        try:
            # 格式化搜索结果
            formatted_results = "\n\n".join([
                f"来源 {i+1}:\n标题: {r['title']}\nURL: {r['url']}\n"
                f"内容: {r['content'][:1000]}..."  # 限制长度避免 token 过多
                for i, r in enumerate(search_results)
            ])

            # 调用大模型提取
            messages = self.extraction_prompt.format_messages(
                query=query,
                search_results=formatted_results
            )

            response = self.llm.invoke(messages)
            import json

            # 解析 JSON 响应
            try:
                requirements_data = json.loads(response.content)

                # 转换为 ComplianceRequirement 类型
                requirements = []
                for i, req in enumerate(requirements_data):
                    req["requirement_id"] = f"REQ_{i+1}"
                    requirements.append(ComplianceRequirement(req))

                return requirements

            except json.JSONDecodeError as e:
                self.logger.error(f"解析 LLM 响应失败: {str(e)}")
                self.logger.debug(f"原始响应: {response.content}")
                return []

        except Exception as e:
            self.logger.error(f"提取合规要求失败: {str(e)}")
            return []

    def _need_further_search(self, state: GraphState) -> bool:
        """
        判断是否需要进一步搜索

        Args:
            state: 当前图状态

        Returns:
            是否需要进一步搜索
        """
        # 简单策略：如果合规要求少于3条或者没有不同类型的要求，则进一步搜索
        if len(state["research_results"]) < 3:
            return True

        # 检查是否有不同类型的要求
        categories = set(req["category"] for req in state["research_results"])
        if len(categories) < 2:
            return True

        return False

    def _generate_feedback(self, state: GraphState) -> str:
        """
        生成反馈，指导进一步的搜索

        Args:
            state: 当前图状态

        Returns:
            反馈消息
        """
        requirements = state["research_results"]

        # 生成反馈
        if len(requirements) == 0:
            return "未找到任何合规要求，请尝试更精确的关键词。"

        # 统计当前发现的要求类型
        categories = [req["category"] for req in requirements]
        from collections import Counter
        category_counts = Counter(categories)

        # 生成建议
        suggestions = []
        for category, count in category_counts.items():
            suggestions.append(f"{category}: {count}条")

        feedback = f"已发现合规要求: {', '.join(suggestions)}。"
        feedback += "建议补充搜索相关联的监管领域。"

        return feedback
