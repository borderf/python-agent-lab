# 后端　从 FastAPI 到可重试的工单事务

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 动手 · 建议 70 分钟 · 先修：[05　SQL、B+ 树索引、事务隔离与 MVCC](../foundations/05-sql-index-mvcc.md) · [06　缓存、限流与分布式原语](../foundations/06-cache-rate-limit-distributed.md) · [11　工具调用协议、权限与幂等副作用](../foundations/11-tool-calling-auth-idempotency.md) · [企业 IT 服务台实验](index.md)

**核心原理（先懂再写）**
- FastAPI 的 Pydantic 模型是**边界契约**：`extra='forbid'` 拒绝多余字段（防止前端/调用方塞 `tenant_id` 越权），长度与空白约束在入口拦截脏输入，越权检查在服务端用 principal 完成。
- 工单写入必须处理三类失败：重复提交（幂等键 + 参数指纹 + 唯一约束返回首次回执）、并发修改（乐观锁版本号 CAS 冲突返回 409）、下游/模型失败（区分可重试与不可重试错误，事务内不调慢模型）。
- 涉及人工审批的写操作要拆成“草稿/待确认 → 用户确认绑定内容指纹与身份 → 提交并幂等落库”，任何一步崩溃或重复投递都不能产生两张工单或绕过审批。

**最小动手验收**
- 运行 `python -m uvicorn examples.helpdesk:app --host 127.0.0.1 --port 8000` 并打开 `/docs`，用 `tests/test_helpdesk.py` 验证参数校验与错误分类。
- 实现 `POST /tickets`：principal 注入、`Idempotency-Key` 唯一约束、重复提交只落一条并返回相同回执；写并发重复提交测试。

**主线下一步**：[原课 05 W03](../karovia-roadmap/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W03-%E8%AE%A4%E8%AF%81%E6%8E%88%E6%9D%83.md) · [11　工具调用协议、权限与幂等副作用](../foundations/11-tool-calling-auth-idempotency.md) —— 对照原课认证授权与测试章节，补齐数据库迁移与集成测试
:::

跟读 [认证授权](../karovia-roadmap/05-后端开发-FastAPI-Node/W03-认证授权.md)、[索引事务锁](../karovia-roadmap/06-数据库与工程化/W02-索引事务锁.md)、[Redis](../karovia-roadmap/06-数据库与工程化/W03-Redis全集.md)。先运行 [服务台](./index.md)。真实的 `/ask` 只查公开资料，下面设计的是毕业项目写入端。

## 追踪一次请求

在 `/docs` 发送 `{"question":"VPN","tenant":"org-b"}`。Pydantic 的 `extra="forbid"` 使这个请求得到 422。删除额外字段后从公开资料返回 F2。**422 只证明输入契约生效**。要接入私有文档，还需后端验证登录态、解析租户和角色，再将过滤条件交给检索层。不能让客户端传入的部门覆盖它。

Java 项目可让 Spring 服务持有用户身份和事务，Python 只编排检索与模型。为跨服务调用设剩余时间预算，把同一个 trace ID 传给下游。Python 同步路由适合当前阻塞式客户端，改成异步后也要切换 I/O 实现并复用连接池。

## 重放一次超时

PostgreSQL 练习。在测试库建表，两个会话对同一个键各执行一次插入。让 A 暂缓提交，观察 B 等待。分别测试 A 提交和回滚。

```sql
CREATE TABLE ticket (
  tenant text NOT NULL, actor text NOT NULL, request_id text NOT NULL,
  category text NOT NULL, ticket_id bigint GENERATED ALWAYS AS IDENTITY,
  PRIMARY KEY (tenant, actor, request_id), UNIQUE (ticket_id)
);
BEGIN;
INSERT INTO ticket (tenant, actor, request_id, category)
VALUES ('alpha','u1','r1','vpn')
ON CONFLICT (tenant, actor, request_id) DO NOTHING
RETURNING ticket_id;
COMMIT;
```

B 得到零行并不意味着失败。在默认读已提交隔离下，用新语句按相同租户、用户和请求号查回已有记录。类别与原参数一致就返回同一单号，内容冲突返回 409。若 A 回滚，B 可以插入。序列出现空号是正常现象，不能按最大编号统计工单量。

## 本地事务之外

工单创建后还要发通知。若提交后立刻崩溃，单子已经存在，消息却没发出去。让事务同时写入 outbox 事件，后台消费者按事件 ID 去重。Redis 可以缓存状态，键应包含租户和可见范围。数据库唯一约束负责最终去重，缓存过期不能让同一请求变出第二张单。

**过关**　画出客户端超时、数据库已提交、服务端重启、再次提交四个时刻。用 [审批实验](../ai/09-graph.md) 复现重复投递，再将重复请求参数改成另一个工单类别并解释拒绝原因。
