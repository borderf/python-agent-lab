# 09　LangGraph 审批、恢复与幂等

跟读 [08 W03 入门](../karovia-roadmap/08-AI-Agent-框架与源码/W03-LangGraph入门.md)、[W04 进阶](../karovia-roadmap/08-AI-Agent-框架与源码/W04-LangGraph进阶.md)、[W11 源码](../karovia-roadmap/08-AI-Agent-框架与源码/W11-LangGraph源码导读.md)。

## 先观察两份数据库

```powershell
python -m pip install -r requirements-agent.txt
python -m examples.approval_lab
```

打开 `examples/approval_lab.py`，从 `demo` 向上读。实验使用 LangGraph 1.2.20 和 SQLite 检查点包 3.1.3。第一次进入 review 返回待确认的 R1、vpn。关闭连接、重建图，并用同一个 `thread_id` 恢复。代码在同一进程内重建图，模拟重启时重新加载持久状态。换成仅驻内存的 saver 就不能靠重新构造实例找回旧检查点。

| 存储 | 保存什么 | 不能证明什么 |
| --- | --- | --- |
| graph.db | 流程进度、中断位置和状态 | 不能证明外部工单只创建一次 |
| business.db | R1 对应的工单类别与唯一回执 | 不能证明本次请求人有审批权限 |

第一轮拒绝，不应出现业务表写入。第二轮通过，程序额外重放一次写操作，回执总数仍是 1。两轮各自使用临时目录。实验结束文件自动清理。

## 为什么恢复时可能再次执行

`interrupt` 暂停流程。以 `Command(resume=...)` 重入时，节点从头执行，运行到相应中断位置才拿到恢复值。把写工单放在 interrupt 前，首次就可能越过确认，还可能在恢复时重复。把写入单独放在通过分支，并让写入本身可重放。参考 [LangGraph 中断规则](https://docs.langchain.com/oss/python/langgraph/interrupts) 和 [持久化机制](https://docs.langchain.com/oss/python/langgraph/persistence)。

设想业务表已经提交，进程恰好在图记录完成前退出。恢复后又进入 open_ticket。`INSERT ... ON CONFLICT DO NOTHING` 避免重复，接着核对已有类别，防止同号不同请求被静默当作成功。若调用第三方系统，应把相同的幂等键传过去，或者先查询外部结果。仅在本地写一条“已调用”标记仍有崩溃窗口。

## 把审批做成业务操作

本例只模拟 True 和 False。字符串 `"false"` 在 Python 条件判断里为真，示例用 `choice is True` 避免误批。真实服务必须核对审批人身份、组织、工单参数、草稿版本和有效期，拒绝过期或被修改的草稿。thread_id 是定位流程的键，不能作为访问凭证。

**过关**　读 `tests/test_engineering.py` 的 `test_restart_and_replay`，找到不同类别冲突断言。下一步将申请和恢复拆成两个命令，固定数据库路径，退出一次进程再恢复。写出“中断前、业务提交后、确认被拒绝”三个时点各自允许的回执数。
