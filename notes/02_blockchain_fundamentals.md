# 区块链基础

## 学习目标

理解区块结构、链式结构、Merkle Tree 和常见交易模型。

## 参考资料

- `Mastering Bitcoin` 官方源码压缩包：`references/archives/mastering_bitcoin_third_edition_source.zip`
- `Bitcoin: A Peer-to-Peer Electronic Cash System` PDF：`references/pdfs/bitcoin_whitepaper.pdf`
- 资料索引：`references/blockchain_fundamentals.md`

## 学习记录

### 2026-03-29

- 该模块由 12 周学习计划导入。
- 后续在这里记录基础概念、代码练习和阶段性理解。

### 2026-03-29 Day 1

- 实操任务：在 Python 中创建第一个 `Block` 类，包含 `index`、`timestamp`、`data`、`prev_hash` 和 `hash`。
- 已完成阅读：《Mastering Bitcoin》第 1-2 章。
- 已完成阅读：《Bitcoin: A Peer-to-Peer Electronic Cash System》。
- 今日实现关注点：
  - 理解为什么每个区块都需要保存 `prev_hash`。
  - 理解当前区块的 `hash` 为什么由区块内容决定。
  - 为后续真正构建链式结构做好最小区块模型准备。

### 后续安排

- 实现 `first_block.py` 的最小 `Block` 类。
- 打印示例区块实例，并确认 `hash` 能正常显示。

### 2026-03-30 Day 2

- 理论学习：Merkle Tree 原理，重点理解交易哈希与根哈希的构造过程。
- 实操任务：用 Python 实现一个支持任意交易数量的简单 Merkle Tree。
- 预期结果：
  - 能从交易数据构建确定性的 Merkle root。
  - 能为单笔交易生成 proof。
  - 能验证某笔交易是否属于当前树。
- 今日关键理解：
  - 每个叶子节点都是一笔交易的哈希。
  - 父节点由两个子节点的哈希拼接后再次哈希得到。
  - 如果某一层节点数为奇数，需要复制最后一个节点完成配对。
  - Merkle root 用一个哈希值概括整组交易数据。
- 实现文件：`exercises/blockchain_fundamentals/merkle_tree.py`
- 已验证结果：
  - 在 5 笔交易下成功生成根哈希。
  - 奇数交易数量时能正确触发“复制最后节点”规则。
  - 能成功生成并验证单笔交易的存在性证明。

### 后续安排

- 继续理解树每一层如何缩减，以及为什么 proof 大小通常是对数级增长。
- 将 Merkle root 与比特币区块头中的字段联系起来理解。

### 2026-03-30 Day 3

- 理论学习：交易模型，重点比较 UTXO 模型与账户模型。
- UTXO 模型：
  - 价值以“未花费输出”的形式存在。
  - 一笔交易会消费旧输出并创建新输出。
  - 余额需要通过汇总可花费输出计算得出。
- 账户模型：
  - 直接按账户地址或标识维护余额。
  - 一笔交易会直接更新发送方和接收方余额。
  - 更适合作为入门阶段的账本模拟练习。
- 实操任务：用 Python 设计一个简单账户模型，模拟交易并更新账户余额。
- 预期结果：
  - 打印每笔交易前后的账户余额变化。
  - 存储并输出交易记录。
  - 对余额不足等非法交易进行拦截。
- 实现文件：`exercises/blockchain_fundamentals/account_model.py`
- 已验证结果：
  - 能打印初始余额与最终余额。
  - 能逐笔打印发送方与接收方余额变化。
  - 能按执行顺序打印交易历史。
  - 账本逻辑中已加入基础校验，可拒绝非法交易。

### 后续安排

- 继续比较账户模型的直观性与 UTXO 模型的严格花费追踪差异。
- 后续可补一个最小 UTXO 练习做对照。

