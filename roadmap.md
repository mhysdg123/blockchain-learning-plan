# 区块链学习路线图

这是当前仓库的主路线图。新的学习模块统一追加到下表中。

| 日期 | 模块名称 | 学习目标 | 状态 | 笔记文件 |
| --- | --- | --- | --- | --- |
| 待定 | 环境搭建 | 完成 Linux/WSL2、Go、Rust、C++、Python、Docker、Git 与 GitHub 的开发环境准备。 | 计划中 | `notes/01_environment_setup.md` |
| 待定 | 区块链基础 | 理解区块结构、链式结构、Merkle Tree，以及 UTXO 和账户模型等交易模型。 | 进行中 | `notes/02_blockchain_fundamentals.md` |
| 待定 | 共识机制概览 | 比较 PoW、PoS、DPoS、PBFT、Raft，并理解它们各自适用的场景。 | 计划中 | `notes/03_consensus_overview.md` |
| 待定 | 密码学基础 | 学习哈希、数字签名和密钥管理，并理解它们在钱包与交易中的作用。 | 计划中 | `notes/04_cryptography_basics.md` |
| 待定 | 分布式系统基础 | 理解 CAP、状态机复制和 Gossip 等区块链相关的分布式系统基础。 | 计划中 | `notes/05_distributed_systems_basics.md` |
| 待定 | 节点架构 | 阅读 Geth 和 Substrate 架构，理解区块链节点的核心模块与数据流。 | 计划中 | `notes/06_node_architecture.md` |
| 待定 | P2P 网络 | 学习节点发现、消息传播和链上同步等网络机制。 | 计划中 | `notes/07_p2p_networking.md` |
| 待定 | 共识机制实践 | 实现一个最小化的 PoW 或 PoS 流程，把共识机制落到代码上。 | 计划中 | `notes/08_consensus_practice.md` |
| 待定 | 存储与状态管理 | 探索区块存储、交易池以及内存与持久化状态管理方式。 | 计划中 | `notes/09_storage_and_state_management.md` |
| 待定 | RPC 与 API 接口 | 构建或分析简化版 JSON-RPC、REST 接口，例如 `getBlock` 与 `sendTx`。 | 计划中 | `notes/10_rpc_and_api_interfaces.md` |
| 待定 | 节点优化 | 学习并发、线程安全与内存调优，理解高吞吐组件的优化方向。 | 计划中 | `notes/11_node_optimization.md` |
| 待定 | 验证优化 | 学习批量签名验证与 Merkle proof 校验等性能相关技术。 | 计划中 | `notes/12_verification_optimization.md` |
| 待定 | 存储优化 | 探索 LevelDB 或 RocksDB 在区块链状态与区块存储中的使用方式。 | 计划中 | `notes/13_storage_optimization.md` |
| 待定 | Substrate Runtime 开发 | 构建最小化的 Substrate pallet 或模块，理解运行时可定制能力。 | 计划中 | `notes/14_substrate_runtime_development.md` |
| 待定 | Docker 化节点部署 | 用 Docker Compose 跑多节点网络，观察延迟、分叉和网络行为。 | 计划中 | `notes/15_dockerized_node_deployment.md` |
| 待定 | Layer 2 基础 | 学习状态通道与 Rollup，并实现一个最小化示例。 | 计划中 | `notes/16_layer2_basics.md` |
| 待定 | 跨链与桥接 | 通过简化模拟理解 IBC 与跨链消息流转。 | 计划中 | `notes/17_cross_chain_and_bridging.md` |
| 待定 | 安全与审计 | 学习重入、整数溢出、Gas 问题以及智能合约防御模式。 | 计划中 | `notes/18_security_and_auditing.md` |
| 待定 | 项目整合与演示 | 将关键学习成果整理成完整的 GitHub 项目与演示内容。 | 计划中 | `notes/19_project_integration_and_demo.md` |

