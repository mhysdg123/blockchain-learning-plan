# 共识机制概览练习

Day 7 聚焦 Raft 共识的动手实现。这里放的是“单机模拟 3 节点”的最小化演示，不依赖真实网络或多进程，目的是帮助理解：

- Leader 选举
- 心跳与选举超时
- 日志复制
- Leader 故障后的重新选举
- 旧 Leader 恢复后的追日志

## 文件说明

- `raft_single_process_demo.py`
  - Python 版本，已在当前环境运行验证。
- `raft_rust_demo/`
  - Rust 版本，结构与 Python 版本尽量保持一致。
  - 当前环境缺少 `rustc`/`cargo`，所以本次未执行验证。

## 运行方式

### Python

```powershell
python exercises/consensus_overview/raft_single_process_demo.py
```

### Rust

```powershell
cd exercises/consensus_overview/raft_rust_demo
cargo run
```

## 演示场景

脚本会自动完成以下过程：

1. 启动 3 个节点，等待 Leader 选举。
2. 由 Leader 依次复制两条命令到多数节点。
3. 主动停掉当前 Leader，观察新 Leader 被选出。
4. 新 Leader 再追加一条命令。
5. 恢复旧 Leader，观察它追上当前日志。
6. 打印所有节点的最终状态与日志摘要。
