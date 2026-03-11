# FinInsight 金融合规分析流水线设计文档

**创建日期**: 2026-03-05
**项目名称**: FinInsight - 自动化监管合规分析流水线

## 1. 项目概述

构建基于 LangGraph 的自动化监管合规分析流水线：实时抓取监管官网条款 → 检索内部风险控制文档 → 执行深度对比分析 → 输出专业合规报告。

## 2. 技术栈

- **编排框架**: LangGraph (StateGraph 管理调研状态)
- **深度搜索**: Tavily / Firecrawl (灵活切换)
- **向量数据库**: Zilliz Cloud (托管服务)
- **大模型**: DashScope 阿里云通义千问 API (Qwen3)
- **编程语言**: Python 3.10+

## 3. 整体架构

### 三层架构设计
1. **编排层**: LangGraph StateGraph 管理工作流，包含条件判断和循环机制
2. **智能体层**: 三个核心 Agent（Researcher、Auditor、Analyst）
3. **基础设施层**: 搜索引擎、向量数据库、大模型

### 数据流向
监管关键词 → ResearchNode 深度搜索 → 提取合规要求 → AuditNode 检索内控制度 → AnalysisNode 差异分析 → ReportNode 生成报告 → （如分析不充分）回溯重新搜索

## 4. 核心组件

### 4.1 Schema (schema.py)
使用 TypedDict 定义 GraphState：
- `research_results`: List[Dict] - 存储检索到的监管条款
- `internal_docs`: List[Dict] - 从向量库检索的内控制度片段
- `gap_analysis`: List[Dict] - 差异分析结果
- `final_report`: str - 最终的 Markdown 格式合规报告
- `analysis_depth`: int - 分析深度计数器
- `feedback_message`: str - 分析节点的反馈信息

### 4.2 Researcher Agent
- 支持搜索引擎切换（配置选择 Tavily 或 Firecrawl）
- 递归搜索策略
- 内容清理和结构化输出

### 4.3 Auditor Agent
- 连接 Zilliz Cloud
- 查询生成和结果过滤
- 上下文组装

### 4.4 Analyst Agent
- 逐条对齐算法
- 风险等级评估（高/中/低）
- 对齐状态分类（完全合规/部分缺失/严重违规/监管空白）
- 反馈机制

### 4.5 Reporter Agent
- 生成专业合规报告
- 原文引用和整改建议
- Markdown 格式输出

### 4.6 Graph Builder
- StateGraph 定义节点：research → audit → analyze → report
- 条件边：检查 feedback_message，有反馈则回溯
- 循环控制：analysis_depth > 3 时强制进入 report

## 5. 错误处理

- 搜索引擎错误：自动切换备用引擎
- 向量数据库错误：返回空结果，不影响流程
- 大模型调用：指数退避重试（最多3次）
- 状态验证：每个节点验证必需字段

## 6. 配置管理

环境变量配置：
- 搜索引擎：SEARCH_ENGINE_TYPE、SEARCH_API_KEY
- 向量数据库：ZILLIZ_ENDPOINT、ZILLIZ_API_KEY、COLLECTION_NAME
- 大模型：DASHSCOPE_API_KEY、MODEL_NAME
- 系统配置：MAX_ANALYSIS_DEPTH、SIMILARITY_THRESHOLD

## 7. 日志和监控

结构化日志：
- DEBUG：详细搜索过程
- INFO：主要流程节点
- WARNING：缺失数据提示
- ERROR：严重故障

关键指标：搜索耗时、检索文档数量、分析深度、风险分布

## 8. 项目结构

```
FinInsight/
├── agents/                    # 智能体模块
│   ├── __init__.py
│   ├── researcher.py         # 深度调研智能体
│   ├── auditor.py            # 审计智能体
│   ├── analyst.py            # 分析智能体
│   └── reporter.py           # 报告生成智能体
├── config/                   # 配置模块
│   ├── __init__.py
│   └── settings.py           # 配置管理
├── utils/                    # 工具模块
│   ├── __init__.py
│   ├── search_engines/       # 搜索引擎
│   │   ├── __init__.py
│   │   ├── base.py           # 基础接口
│   │   ├── tavily.py         # Tavily 实现
│   │   └── firecrawl.py      # Firecrawl 实现
│   └── rag/                  # RAG 工具
│       ├── __init__.py
│       └── milvus_client.py  # Milvus 客户端
├── tests/                    # 测试模块
│   ├── __init__.py
│   ├── test_researcher.py
│   ├── test_auditor.py
│   └── test_analyst.py
├── docs/                     # 文档
│   └── plans/                # 设计文档
├── logs/                     # 日志目录
├── reports/                  # 报告输出目录
├── schema.py                 # 状态定义
├── graph_builder.py          # 工作流构建
├── main.py                   # 项目入口
├── requirements.txt          # 依赖清单
├── .env.example              # 环境变量示例
├── .gitignore
└── README.md
```

## 9. 实施计划

### 阶段1: 基础设施搭建
1. 创建项目目录结构
2. 生成 requirements.txt
3. 配置环境变量管理

### 阶段2: 核心组件开发
4. 实现 schema.py
5. 实现配置管理（config/settings.py）
6. 实现搜索引擎抽象层

### 阶段3: 智能体开发
7. 实现 Researcher Agent
8. 实现 Auditor Agent
9. 实现 Analyst Agent
10. 实现 Reporter Agent

### 阶段4: 工作流集成
11. 实现 graph_builder.py
12. 实现 main.py 入口程序

### 阶段5: 测试和优化
13. 编写单元测试
14. 集成测试
15. 性能优化
