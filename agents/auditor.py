"""
Auditor Agent - 审计智能体

负责从向量数据库中检索内部风险控制文档，为差异分析提供基础数据。
"""

import logging
from typing import List, Dict
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.llms import Tongyi

from schema import InternalDocument, GraphState
from utils.rag import MilvusDBClient


class AuditorAgent:
    """审计智能体"""

    def __init__(
        self,
        milvus_endpoint: str,
        milvus_token: str,
        collection_name: str = "fininsight_docs",
        llm_api_key: str,
        llm_model: str = "qwen3-large",
        similarity_threshold: float = 0.7
    ):
        """
        初始化 Auditor Agent

        Args:
            milvus_endpoint: Milvus/Zilliz Cloud API 地址
            milvus_token: API Token
            collection_name: 集合名称
            llm_api_key: 大模型 API Key (DashScope)
            llm_model: 模型名称
            similarity_threshold: 相似度阈值
        """
        self.logger = logging.getLogger(__name__)
        self.similarity_threshold = similarity_threshold

        # 初始化 Milvus 客户端
        self.milvus_client = MilvusDBClient(
            endpoint=milvus_endpoint,
            token=milvus_token,
            collection_name=collection_name
        )

        # 初始化大模型
        self.llm = Tongyi(
            dashscope_api_key=llm_api_key,
            model_name=llm_model,
            temperature=0.3  # 较低的温度，生成更精确的查询
        )

        # 创建查询生成提示模板
        self.query_prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一位专业的金融审计专家。你的任务将给定的监管合规要求转化为适合向量数据库检索的查询语句。

请分析合规要求，生成 3-5 个不同角度的查询语句，这些查询应该能够检索到相关的内控制度文档。

输出格式为 JSON 数组，每个元素为字符串类型的查询语句。"""),
            ("user", """监管合规要求:
要求ID: {requirement_id}
分类: {category}
核心内容: {content}

请生成适合检索相关内控制度的查询语句。""")
        ])

        self.logger.info("Auditor Agent 初始化完成")

    def audit(self, state: GraphState) -> GraphState:
        """
        执行审计检索

        Args:
            state: 当前图状态

        Returns:
            更新后的图状态
        """
        research_results = state["research_results"]

        if not research_results:
            self.logger.warning("没有监管合规要求可供审计")
            return state

        self.logger.info(f"开始审计，共 {len(research_results)} 条合规要求")

        try:
            # 为每条合规要求检索相关文档
            all_internal_docs = []
            for requirement in research_results:
                internal_docs = self._retrieve_for_requirement(requirement)
                all_internal_docs.extend(internal_docs)

            # 添加到结果列表
            state["internal_docs"] = all_internal_docs

            self.logger.info(f"审计完成，检索到 {len(all_internal_docs)} 条内控制度片段")

            # 检查检索质量，如果质量不佳则生成反馈
            if self._is_retrieval_quality_poor(all_internal_docs, research_results):
                feedback = (
                    "内部制度文档检索质量不佳，"
                    "可能需要更新向量数据库或调整搜索策略。"
                )
                state["feedback_message"] = feedback
                self.logger.warning("检索质量不佳")

            return state

        except Exception as e:
            self.logger.error(f"审计失败: {str(e)}")
            state["error_messages"].append(f"Auditor 错误: {str(e)}")
            return state

    def _retrieve_for_requirement(self, requirement: Dict) -> List[InternalDocument]:
        """
        为单条合规要求检索相关文档

        Args:
            requirement: 合规要求

        Returns:
            内部文档列表
        """
        try:
            # 生成查询语句
            queries = self._generate_queries(requirement)

            # 执行检索
            internal_docs = []
            for query in queries:
                results = self.milvus_client.search(query, top_k=3)

                # 过滤相似度过低的结果
                for result in results:
                    if result["similarity"] >= self.similarity_threshold:
                        doc = InternalDocument({
                            "doc_id": result["metadata"].get("doc_id", "unknown"),
                            "doc_name": result["metadata"].get("doc_name", "unknown"),
                            "doc_type": result["metadata"].get("doc_type", "unknown"),
                            "chunk_id": result["id"],
                            "chunk_content": result["content"],
                            "similarity": result["similarity"],
                            "metadata": result["metadata"]
                        })
                        internal_docs.append(doc)

            return internal_docs

        except Exception as e:
            self.logger.error(f"为要求 {requirement['requirement_id']} 检索文档失败: {str(e)}")
            return []

    def _generate_queries(self, requirement: Dict) -> List[str]:
        """
        生成查询语句

        Args:
            requirement: 合规要求

        Returns:
            查询语句列表
        """
        try:
            # 使用大模型生成查询
            messages = self.query_prompt.format_messages(
                requirement_id=requirement["requirement_id"],
                category=requirement["category"],
                content=requirement["content"]
            )

            response = self.llm.invoke(messages)

            import json
            queries = json.loads(response.content)

            return queries

        except Exception as e:
            self.logger.error(f"生成查询失败: {str(e)}")

            # 回退到简单的关键词提取
            category = requirement["category"]
            content = requirement["content"]

            # 简单的关键词提取
            keywords = content.split()[:5]  # 取前5个词
            simple_query = f"{category} {' '.join(keywords)}"

            return [simple_query]

    def _is_retrieval_quality_poor(
        self,
        internal_docs: List[InternalDocument],
        research_results: List[Dict]
    ) -> bool:
        """
        判断检索质量是否不佳

        Args:
            internal_docs: 内部文档列表
            research_results: 监管要求列表

        Returns:
            检索质量是否不佳
        """
        # 如果没有检索到任何文档，质量不佳
        if not internal_docs:
            return True

        # 计算平均相似度
        avg_similarity = sum(doc["similarity"] for doc in internal_docs) / len(internal_docs)

        # 如果平均相似度低于阈值，质量不佳
        if avg_similarity < self.similarity_threshold:
            return True

        # 如果每条要求都没有检索到足够的相关文档，质量不佳
        if len(internal_docs) < len(research_results):
            return True

        return False
