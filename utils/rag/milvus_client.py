"""
Milvus 向量数据库客户端

封装与 Zilliz Cloud/Milvus 的交互，提供 RAG 检索功能。
"""

from typing import List, Dict, Optional, Tuple
from pymilvus import MilvusClient
from pymilvus.model.dense import SentenceTransformerEmbeddingFunction
import logging


class MilvusDBClient:
    """Milvus 向量数据库客户端"""

    def __init__(
        self,
        endpoint: str,
        token: str,
        collection_name: str = "fininsight_docs",
        dimension: int = 768,
        embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    ):
        """
        初始化 Milvus 客户端

        Args:
            endpoint: Milvus/Zilliz Cloud API 地址
            token: API Token
            collection_name: 集合名称
            dimension: 向量维度
            embedding_model: 嵌入模型名称
        """
        self.endpoint = endpoint
        self.token = token
        self.collection_name = collection_name
        self.dimension = dimension

        self.logger = logging.getLogger(self.__name__)

        # 初始化 Milvus 客户端
        self.client = MilvusClient(endpoint=endpoint, token=token)

        # 初始化嵌入模型
        self.embedding_fn = SentenceTransformerEmbeddingFunction(
            model_name=embedding_model,
            device="cpu"  # 根据需要改成 "cuda"
        )

        # 检查集合是否存在，不存在则创建
        self._ensure_collection()

    def _ensure_collection(self):
        """确保集合存在，不存在则创建"""
        if not self.client.has_collection(self.collection_name):
            self.logger.info(f"创建新集合: {self.collection_name}")
            self.client.create_collection(
                collection_name=self.collection_name,
                dimension=self.dimension,
                metric_type="IP"  # 内积，L2 为欧氏距离
            )
        else:
            self.logger.info(f"集合已存在: {self.collection_name}")

    def insert_document(
        self,
        chunks: List[Dict[str, str]],
        doc_id: Optional[str] = None
    ) -> int:
        """
        插入文档向量

        Args:
            chunks: 文本块列表，每个包含 'content' 和 'metadata'
            doc_id: 文档ID（可选）

        Returns:
            插入的记录数
        """
        try:
            # 提取文本内容
            texts = [chunk["content"] for chunk in chunks]

            # 生成嵌入向量
            embeddings = self.embedding_fn(texts)

            # 准备数据
            data = []
            for i, (text, embedding) in enumerate(zip(texts, embeddings)):
                data.append({
                    "id": f"{doc_id}_{i}" if doc_id else f"doc_{i}",
                    "vector": embedding.tolist(),  # 转换为列表
                    "content": text,
                    "metadata": chunk.get("metadata", {})
                })

            # 插入数据
            self.client.insert(
                collection_name=self.collection_name,
                data=data
            )

            self.logger.info(f"成功插入 {len(data)} 条记录")
            return len(data)

        except Exception as e:
            self.logger.error(f"插入文档失败: {str(e)}")
            raise

    def search(
        self,
        query: str,
        top_k: int = 5,
        filter_expr: Optional[str] = None,
        output_fields: Optional[List[str]] = None
    ) -> List[Dict]:
        """
        向量检索

        Args:
            query: 查询文本
            top_k: 返回前 k 个结果
            filter_expr: 过滤表达式（可选）
            output_fields: 输出字段列表（可选）

        Returns:
            检索结果列表，每个结果包含 id, distance, entity
        """
        try:
            self.logger.info(f"执行向量检索: {query}, top_k={top_k}")

            # 生成查询向量
            query_embedding = self.embedding_fn([query])[0].tolist()

            # 执行检索
            results = self.client.search(
                collection_name=self.collection_name,
                data=[query_embedding],
                limit=top_k,
                filter=filter_expr,
                output_fields=output_fields or ["content", "metadata"]
            )

            # 解析结果
            formatted_results = []
            for result in results[0]:  # 第一个查询的结果
                formatted_results.append({
                    "id": result["id"],
                    "distance": result["distance"],
                    "similarity": 1 - result["distance"],  # 转换为相似度（IP 距离越小越相似）
                    "content": result["entity"].get("content", ""),
                    "metadata": result["entity"].get("metadata", {})
                })

            self.logger.info(f"检索到 {len(formatted_results)} 条结果")
            return formatted_results

        except Exception as e:
            self.logger.error(f"向量检索失败: {str(e)}")
            # 返回空列表而不是抛出异常，保证流程继续
            return []

    def get_collection_stats(self) -> Dict:
        """
        获取集合统计信息

        Returns:
            集合统计信息
        """
        try:
            stats = self.client.get_collection_stats(self.collection_name)
            return stats
        except Exception as e:
            self.logger.error(f"获取集合统计信息失败: {str(e)}")
            return {}

    def delete_collection(self):
        """删除集合"""
        try:
            if self.client.has_collection(self.collection_name):
                self.client.drop_collection(self.collection_name)
                self.logger.info(f"已删除集合: {self.collection_name}")
        except Exception as e:
            self.logger.error(f"删除集合失败: {str(e)}")
            raise
