# 第 06 章 · 第 03 周 · Redis 全集

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W03-Redis%E5%85%A8%E9%9B%86.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

## 原理主线（先读这里）

本章 6 个原理深挖按 3 个阶段递进：先看 Redis 的执行模型与数据结构，再追踪数据的生命周期（过期、持久化），最后处理原子性与分布式协调。

| 阶段 | 回答的问题 | 深挖（建议阅读顺序） |
| --- | --- | --- |
| 1 模型与类型 | 单线程为什么快，一种类型怎样有多种编码？ | [单线程事件循环：Redis 为什么仍然快](#原理深挖-1--单线程事件循环redis-为什么仍然快) → [一种类型多种编码：ZSET 如何撑起排行榜](#原理深挖-2--一种类型多种编码zset-如何撑起排行榜) |
| 2 数据生命周期 | 过期真的准时吗，崩溃会丢多少？ | [过期不是闹钟：惰性删除 + 定期抽样的概率语义](#原理深挖-3--过期不是闹钟惰性删除--定期抽样的概率语义) → [RDB 与 AOF：快照和日志两条路线的丢失窗口](#原理深挖-4--rdb-与-aof快照和日志两条路线的丢失窗口) |
| 3 原子与协调 | 命令原子够用吗，分布式锁怎样才安全？ | [命令原子 ≠ 事务隔离：WATCH 与 Lua 各解决什么](#原理深挖-5--命令原子--事务隔离watch-与-lua-各解决什么) → [分布式锁与击穿防护：互斥、令牌与安全释放](#原理深挖-6--分布式锁与击穿防护互斥令牌与安全释放) |

深挖 1 的单线程模型决定后文一切"为什么不会乱"的边界：单条命令原子，但多条命令之间可被插入。过期与持久化都是在回答"数据能活多久"；深挖 5–6 把原子性从单命令扩展到多命令与多进程。

---

## 一、Redis 的位置

**类比**：PostgreSQL 是仓库，又大又结构化但拿东西要走过去；Redis 是你桌上的便利贴，**速度极快但容量小**。99% 的高并发场景缺的不是数据库，是**缓存层**。

Redis 还能干别的：分布式锁、限流、排行榜、消息队列、地理位置、签到、计数器…… 是后端工程师的瑞士军刀。

---

<!-- course-supplement: 一、Redis 的位置 -->
### 原理深挖 1 · 单线程事件循环：Redis 为什么仍然快

**问题**：类比说 Redis"速度极快"，可它执行命令是单线程的——"单线程"不是常意味着"用不上多核、慢"吗？为什么它反而能扛住每秒几十万次请求？瓶颈到底在哪？

**机制推导**：先算时间账。一条 GET 的真正工作是在内存哈希表里查一次键，耗时几百纳秒；而通过网络收请求、发响应要花几十微秒以上。**瓶颈在 IO 等待，不在 CPU 计算**。若为每条连接开一个线程，多数线程只是在等包，线程切换和每线程内存开销反成大头；连接上万时这个模型先垮。

Redis 的答案是 **IO 多路复用**：一个线程把上万个 socket 交给操作系统内核统一监听（Linux 上是 epoll，macOS 上是 kqueue），内核只通知"哪些连接可读可写"。**事件循环**依次处理这些就绪事件：读出一条完整命令 → 执行 → 写回响应，再处理下一个。工作量只与活跃事件数成正比，与连接总数无关——空闲连接几乎零成本。

单线程执行是这个模型的自然结果：命令一条条串行，读-改-写一口气完成，**不需要锁、没有竞态、没有上下文切换**，这就是"命令原子性"的来源。注意区分承诺与实现："命令串行执行、结果等价于某个串行顺序"是语义承诺；"一个线程干所有事"是实现选择——Redis 6.0 起引入 IO 线程并行处理网络读写与协议解析，但命令执行仍串行，承诺不变。

**对照实验**：用就绪队列模拟内核的就绪通知，观察事件循环的工作量（这是机制模拟，Redis 实际行为以官方文档为准）。

```python
from collections import deque

# 机制模拟：注册表模拟 epoll 监听的全部连接，就绪队列模拟内核返回的可读事件
registered = [f"conn{i}" for i in range(10000)]  # 1 万条连接，绝大多数空闲
ready = deque()
for i in range(300):
    for c in ("conn7", "conn42", "conn9999"):    # 只有 3 条连接陆续有命令到达
        ready.append((c, "INCR counter"))

store = {}
steps = 0
while ready:                     # 事件循环：只处理就绪事件，不轮询空闲连接
    conn, cmd = ready.popleft()
    key = cmd.split()[1]
    store[key] = store.get(key, 0) + 1  # 每条命令一口气执行完，中途不会被打断
    steps += 1

print("注册连接数:", len(registered))
print("循环处理步数:", steps)
print("counter =", store["counter"])
assert steps == 900 and store["counter"] == 900
```

```text
注册连接数: 10000
循环处理步数: 900
counter = 900
```

一万条连接只有 3 条活跃，循环只走 900 步；三条连接的 INCR 交错到达，计数却一个不差——串行本身就是互斥。

**边界与常见误解**：单线程的代价是**队头阻塞**：一条慢命令（KEYS *、对百万元素集合 SMEMBERS、长 Lua 脚本）会让所有客户端一起等，所以生产环境禁止 O(N) 全量扫描。"单线程"仅指命令执行线程，异步删除的后台线程、RDB 的 fork 子进程都不在其列（见原理深挖 4）。也不要倒因为果说"Redis 快是因为单线程"——快来自内存 + 高效结构 + IO 多路复用，单线程是在 CPU 不是瓶颈的前提下换来的无锁简化。

**对应基础知识**：本节开头的"缓存层"定位正是建立在这个速度模型上；命令原子性在跨命令时为何失效见原理深挖 5；过期键的定期抽样也跑在这个事件循环里，见原理深挖 3；可与 Python 篇 W07 并发与异步中的 GIL、asyncio 事件循环对照理解。

<!-- /course-supplement -->

## 二、安装

```bash
docker run -d --name redis -p 6379:6379 \
  -v redisdata:/data \
  redis:7-alpine redis-server --appendonly yes
```

```bash
docker exec -it redis redis-cli
127.0.0.1:6379> PING
PONG
```

带密码起：`redis-server --requirepass devpass`，连：`redis-cli -a devpass`。

---

## 三、5 种基本数据类型

### 1. String（万能选手）

```bash
SET name "alice"
GET name
SET counter 0
INCR counter           # 原子 +1
INCRBY counter 5
SETEX session 60 "tk"  # 60 秒过期
SET key val NX EX 30   # 不存在才设置 + 30s 过期（分布式锁基础）
```

**用途**：缓存对象（JSON 序列化存）、计数器、分布式锁、限流。

### 2. List（双端链表）

```bash
LPUSH q "task1" "task2"   # 左推
RPUSH q "task3"            # 右推
LRANGE q 0 -1             # 查看全部
RPOP q                     # 右弹
BLPOP q 5                  # 阻塞弹（5 秒）
LLEN q
```

**用途**：消息队列（粗糙版）、最近 N 条记录（LPUSH + LTRIM）、时间线。

### 3. Hash（对象）

```bash
HSET user:1 name alice age 30 city beijing
HGET user:1 name
HGETALL user:1
HINCRBY user:1 age 1
```

**用途**：用对象式缓存代替"整个 JSON 反复序列化"。

### 4. Set（无序集合）

```bash
SADD tags "go" "rust" "python"
SISMEMBER tags "go"
SMEMBERS tags
SINTER tags1 tags2     # 交集（共同好友）
SUNION  tags1 tags2     # 并集
SDIFF   tags1 tags2     # 差集
```

**用途**：标签、共同好友、去重。

### 5. Sorted Set / ZSET（排行榜杀器）

```bash
ZADD lb 100 alice 90 bob 95 carol
ZREVRANGE lb 0 9 WITHSCORES   # Top 10
ZRANK   lb alice               # 名次（升序）
ZREVRANK lb alice              # 名次（降序）
ZINCRBY lb 5 alice
ZRANGEBYSCORE lb 80 100
```

**用途**：排行榜、延迟队列（用时间戳作 score）、按时间窗的最近 N 条。

---

<!-- course-supplement: 三、5 种基本数据类型 -->
### 原理深挖 2 · 一种类型多种编码：ZSET 如何撑起排行榜

**问题**：ZSET 命令很"矛盾"：ZRANK 按成员查名次、ZRANGEBYSCORE 按分数段筛选、ZREVRANGE 取前 N——一个结构支持三向查询。每次加分都重排？十万人排行榜怎么实时更新？

**机制推导**：先分清**类型与编码**。类型是对外承诺的命令语义；编码是内部存数据的结构，随规模切换：元素少且小用 **listpack**（紧凑连续内存，省内存且缓存友好），变多变大转成高效结构——Hash/Set 转哈希表，ZSet 转**跳表 + 字典**。类型语义不变，变的是性能。

ZSet 两套结构各管一向：字典存"成员 → 分数"，ZSCORE 定位 O(1)；跳表按 (分数, 成员) 维护顺序，支撑范围与名次查询。**跳表**是多层索引的有序链表：底层是完整链表，上层是下层的"快车道"，节点以约 1/4 概率晋升。查找从顶层向右走、会超过目标就降一层，期望 O(log N) 步定位——接近二分，但插入删除只改局部指针，不用整体搬移或旋转。

由此推导命令：ZRANGEBYSCORE 定位第一个 ≥ 下限的节点，沿底层向右走到超过上限；ZRANK 累加查找路径每层跨过的"跨度"（跨越的底层节点数），走到成员即得名次；同分按成员字典序。两套结构共享成员对象，内存只付一次。

**对照实验**：用字典 + 有序表模拟"字典 + 跳表"语义（机制模拟，Redis 实际行为以官方文档为准；有序表插入 O(N)，跳表期望 O(log N)，结果一致）。

```python
import bisect

# 机制模拟：dict 负责"成员→分数"，有序表负责"按分数排序"
# 真实 Redis 大数据量时用 dict + 跳表；这里用有序表复刻语义，插入复杂度不同
class ZSetSim:
    def __init__(self):
        self.scores = {}   # member -> score，对应 Redis 内部的 dict
        self.order = []    # [(score, member)] 升序，对应跳表维护的顺序

    def zadd(self, member, score):
        if member in self.scores:
            self.order.remove((self.scores[member], member))  # 更新分数=先删旧位置
        self.scores[member] = score
        bisect.insort(self.order, (score, member))  # 同分按成员字典序，保证确定性

    def zrangebyscore(self, lo, hi):
        return [m for s, m in self.order if lo <= s <= hi]

    def zrevrange(self, n):
        return [m for s, m in reversed(self.order)][:n]

    def zrevrank(self, member):
        idx = self.order.index((self.scores[member], member))
        return len(self.order) - 1 - idx

lb = ZSetSim()
for m, s in [("alice", 100), ("bob", 90), ("carol", 95), ("dave", 95)]:
    lb.zadd(m, s)
print("Top2:", lb.zrevrange(2))
print("分数90~95:", lb.zrangebyscore(90, 95))
print("carol 降序名次:", lb.zrevrank("carol"))
lb.zadd("bob", 120)
print("bob 升到 120 后 Top2:", lb.zrevrange(2))
assert lb.zrevrange(2) == ["bob", "alice"]
assert lb.zrangebyscore(90, 95) == ["carol", "dave"]
```

```text
Top2: ['alice', 'dave']
分数90~95: ['bob', 'carol', 'dave']
carol 降序名次: 2
bob 升到 120 后 Top2: ['bob', 'alice']
```

dave 与 carol 同 95 分：升序范围 carol 在前（字典序），降序 Top dave 在前——同分排序是确定规则，非插入先后。bob 加分后只移动其位置，不必全量重排。

**边界与常见误解**：编码切换阈值（zset-max-listpack-entries 默认 128、value 长 64）是可配置实现细节，不属类型承诺；转换**单向**——长成跳表后删回几个元素也不退回 listpack。别把 ZSet 当"每次写入都重排的数组"，也别以为 ZRANK 是 O(1)，它是 O(log N) 查找。7.0 用 listpack 取代 ziplist 消除连锁更新，语义不变。

**对应基础知识**：本节 Sorted Set 的 ZADD/ZREVRANGE/ZRANGEBYSCORE 示例与实验对应；第十一节延迟队列用时间戳作 score，复用"按分数段定位"，见原理深挖 6；Hash"字段级读写代替整个 JSON 序列化"也是编码与访问模式的匹配。

<!-- /course-supplement -->

## 四、高级类型

| 类型 | 命令前缀 | 典型场景 |
|---|---|---|
| **Stream** | XADD/XREAD/XGROUP | Kafka 风格消息流，支持消费组 |
| **HyperLogLog** | PFADD/PFCOUNT | 海量 UV 估算（误差 0.81%，内存 12KB） |
| **Bitmap** | SETBIT/GETBIT | 签到、活跃用户位图（1 亿用户只 12MB） |
| **Geo** | GEOADD/GEORADIUS | "附近的人"、外卖派单 |
| **Bitfield** | BITFIELD | 多个紧凑整数共用 string |

```bash
# 签到 bitmap
SETBIT signin:202606:alice 18 1     # 6/19 签到
GETBIT signin:202606:alice 18
BITCOUNT signin:202606:alice         # 当月签到天数

# Geo
GEOADD bj 116.4 39.9 "tiananmen"
GEORADIUS bj 116.4 39.9 5 km WITHCOORD WITHDIST
```

---

## 五、过期与淘汰

```bash
EXPIRE key 60
TTL key
PERSIST key
```

**淘汰策略**（内存满时怎么挑出去）：

| 策略 | 说明 |
|---|---|
| `noeviction` | 内存满直接报错（默认） |
| `allkeys-lru` | 所有 key 中 LRU |
| `allkeys-lfu` | 访问频率低的优先逐出（推荐） |
| `volatile-lru/lfu` | 仅设了过期的 key |
| `volatile-ttl` | 快过期的 key 优先 |
| `allkeys-random` / `volatile-random` | 随机 |

`maxmemory 2gb` + `maxmemory-policy allkeys-lfu` 是常用缓存配置。

---

<!-- course-supplement: 五、过期与淘汰 -->
### 原理深挖 3 · 过期不是闹钟：惰性删除 + 定期抽样的概率语义

**问题**：EXPIRE key 60 后，Redis 会在第 60 秒准时删键吗？给百万个键各挂一个定时器，定时器堆会不会先爆？为什么文档说 LRU 淘汰"近似"？

**机制推导**：设置过期只做一件事：在 expires 字典记下"键 → 绝对到期时间戳"，**并不注册闹钟**。删除交给两条互补路径。**惰性删除**：任何命令访问该键先查是否到期，到期就删并返回"不存在"。这保证语义承诺——**永远读不到过期值**；代价是不再被访问的键一直占内存。

**定期删除**补内存侧：事件循环的周期任务（serverCron，默认每秒 10 次）每轮从 expires 字典**随机抽 20 个键**，删掉已过期的；若样本过期占比超 25%，立刻再抽一轮，直到占比降下或触及时间预算。这是**概率算法**：不承诺"每个键准时删"，只承诺"过期键占比收敛到低位"——用少量内存冗余换不阻塞主线程的确定性。抽样而非全量是关键：全量 O(N) 会卡住所有请求。

**淘汰**是另一套机制：内存达 maxmemory 触发，与键是否过期无关。allkeys-lru/lfu 同样**近似**——随机抽 maxmemory-samples（默认 5）个键，淘汰其中"最该走"的，而非维护全局严格 LRU 链表。LFU 用随时间衰减的饱和计数器记访问频率，避免陈旧热点永远占位。

**对照实验**：推进手动时钟，观察惰性删除与定期抽样的分工（机制模拟，Redis 实际行为以官方文档为准）。

```python
import random

# 机制模拟：手动时钟 + 惰性删除 + 定期抽样删除（真实 Redis 还有时间预算上限）
class RedisSim:
    def __init__(self):
        self.now = 0
        self.data = {}      # key -> value
        self.expires = {}   # key -> 到期时间戳，只记录设了 TTL 的键

    def set(self, key, value, ttl):
        self.data[key] = value
        self.expires[key] = self.now + ttl

    def get(self, key):
        if key in self.expires and self.expires[key] <= self.now:
            del self.data[key]       # 惰性删除：访问时才发现已过期
            del self.expires[key]
            return None
        return self.data.get(key)

    def active_cycle(self, rng):
        keys = list(self.expires)
        sample = rng.sample(keys, min(20, len(keys)))  # 每轮随机抽 20 个带 TTL 的键
        expired = [k for k in sample if self.expires[k] <= self.now]
        for k in expired:
            del self.data[k]
            del self.expires[k]
        return len(expired), len(sample)

r = RedisSim()
for i in range(100):
    r.set(f"k{i}", i, ttl=10 if i < 20 else 1000)  # 20 个键 t=10 到期，80 个远未到期
r.now = 10
print("到期瞬间内存中的键数:", len(r.data))
print("GET k0:", r.get("k0"))                      # 触发惰性删除
rng = random.Random(42)                            # 固定种子，结果可复现
rounds = 0
while rounds < 10:
    expired, sampled = r.active_cycle(rng)         # 定期抽样：每轮抽 20 个
    rounds += 1
    if sampled == 0 or expired * 4 <= sampled:     # 过期占比 <=25% 就收手
        break
print(f"定期抽样共 {rounds} 轮")
left = sum(1 for t in r.expires.values() if t <= r.now)
print("仍滞留内存的过期键:", left)
leftover = next((k for k, t in r.expires.items() if t <= r.now), None)
if leftover is not None:
    print(f"GET {leftover} (过期但还滞留):", r.get(leftover))  # 漏网键靠惰性删除兜底
```

```text
到期瞬间内存中的键数: 100
GET k0: None
定期抽样共 2 轮
仍滞留内存的过期键: 10
GET k2 (过期但还滞留): None
```

到期瞬间 100 个键全都还在内存里；GET 触发惰性删除；两轮抽样清掉大部分过期键，但仍有 10 个滞留——直到被访问或被后续抽样命中。80 个未到期键始终不会被误删。

**边界与常见误解**："没准时删"不等于"能读到过期值"——读路径永远先检查，这是承诺；删除时机才是实现细节。从节点不会自行删除过期键，而是等主节点传来 DEL，以保证主从一致。过期存的是绝对时间戳，系统时钟跳变会直接影响它。别把 allkeys-lru 当严格 LRU：抽样之下冷键可能偶尔幸存；volatile-* 只淘汰设了 TTL 的键，若一个都没设，行为等同 noeviction 直接报错。

**对应基础知识**：本节 EXPIRE/TTL/PERSIST 命令与淘汰策略表；抽样循环跑在原理深挖 1 的事件循环里；过期时间戳会随 RDB/AOF 持久化，重启后过期键仍按同一套规则处理，见原理深挖 4；原理深挖 6 的锁超时兜底复用的正是这套过期语义。

<!-- /course-supplement -->

## 六、持久化

| 方式 | 原理 | 优点 | 缺点 |
|---|---|---|---|
| **RDB** | 周期性快照 dump.rdb | 文件小、恢复快 | 丢数据可能多 |
| **AOF** | 追加每条写命令到日志 | 几乎不丢 | 文件大、恢复慢 |
| **混合**（推荐） | RDB + 增量 AOF | 兼顾两者 | 7.0+ 默认 |

`appendonly yes` + `appendfsync everysec`：每秒 fsync，最多丢 1 秒数据。

---

<!-- course-supplement: 六、持久化 -->
### 原理深挖 4 · RDB 与 AOF：快照和日志两条路线的丢失窗口

**问题**：表里说 RDB"丢数据可能多"、AOF"几乎不丢"，差在哪？appendfsync everysec 为什么"最多丢 1 秒"而非零？"混合持久化"混的是什么？

**机制推导**：落盘两条路线：**快照**——某时刻整个数据集序列化存下（给白板拍照）；**日志**——追加每条写命令、恢复时重放（记下每笔笔画）。RDB 前者、AOF 后者。窗口由此推出：快照只代表拍照那一刻，两次快照间的写入崩溃即丢；日志丢失取决于"多少条命令还没真正落盘"。

"落盘"拆三步：命令追加进 AOF 缓冲 → write() 写入**操作系统页缓存** → fsync() 真正刷到磁盘。write 成功只说明数据进内核内存，断电仍丢；**fsync 才是落盘承诺**。always 每条都 fsync，最安全但每次写等磁盘；no 交给操作系统择机刷盘；everysec 后台线程每秒 fsync 一次，主线程基本不等——窗口约 1 秒，是**配置取舍**而非天然保证。

RDB 的 bgsave 用 **fork + 写时复制**：子进程共享父进程内存页写快照，父进程继续服务；父进程改某页时才复制该页，主线程不被写盘阻塞。代价：fork 复制页表，内存越大停顿越明显；写入越猛复制页越多。AOF 相反：日志膨胀需**重写**——同样 fork 按当前状态生成最小命令集。混合 4.0 已出现（AOF 头部放 RDB 前言），7.0 演进为多文件 MP-AOF：base 快照 + 增量 AOF，恢复 = 快照 + 重放增量，兼得恢复快与窗口小。

**对照实验**：模拟同一崩溃时刻三条恢复路线各捞回什么（机制模拟，Redis 实际行为以官方文档为准）。

```python
# 机制模拟：RDB 快照 vs AOF 追加日志，观察同一"崩溃"时刻各自的丢失窗口
rdb_snapshot = None   # 最近一次快照（真实实现由 fork 子进程 + 写时复制完成）
aof_disk = []         # 已 fsync 到磁盘的写命令
aof_buffer = []       # 已写入 OS 缓冲、尚未 fsync 的命令
live = {}             # 崩溃前的内存状态（仅用于对照）

def write(key, value):
    live[key] = value
    aof_buffer.append((key, value))  # AOF 先追加进缓冲

def fsync():                         # everysec：后台线程每秒把缓冲刷到磁盘
    aof_disk.extend(aof_buffer)
    aof_buffer.clear()

def bgsave():                        # RDB：给当前内存状态拍快照
    global rdb_snapshot
    rdb_snapshot = dict(live)

write("a", 1)
write("b", 2)
fsync()          # 第 1 秒末：a、b 落盘
bgsave()         # 快照只包含 a、b
write("c", 3)
fsync()          # 第 2 秒末：c 也落盘
write("d", 4)    # d 写入后还没到 fsync 时机
# —— 此刻崩溃：live 与 aof_buffer 全部丢失，只剩磁盘上的两份文件 ——

rdb_recovered = dict(rdb_snapshot)   # RDB 恢复：直接加载快照
aof_recovered = {}
for k, v in aof_disk:                # AOF 恢复：逐条重放已落盘命令
    aof_recovered[k] = v
hybrid_recovered = dict(rdb_snapshot)  # 混合恢复：快照 + 快照之后的增量命令
for k, v in aof_disk[2:]:
    hybrid_recovered[k] = v

print("崩溃前状态:", live)
print("RDB 恢复:", rdb_recovered)
print("AOF 恢复:", aof_recovered)
print("混合恢复:", hybrid_recovered)
print("RDB 丢失:", sorted(set(live) - set(rdb_recovered)))
print("AOF 丢失:", sorted(set(live) - set(aof_recovered)))
assert rdb_recovered == {"a": 1, "b": 2}
assert aof_recovered == {"a": 1, "b": 2, "c": 3}
assert hybrid_recovered == aof_recovered
```

```text
崩溃前状态: {'a': 1, 'b': 2, 'c': 3, 'd': 4}
RDB 恢复: {'a': 1, 'b': 2}
AOF 恢复: {'a': 1, 'b': 2, 'c': 3}
混合恢复: {'a': 1, 'b': 2, 'c': 3}
RDB 丢失: ['c', 'd']
AOF 丢失: ['d']
```

RDB 丢快照后的两次写入；AOF 只丢还在缓冲、没来得及 fsync 的那条；混合与 AOF 窗口相同，但恢复先加载快照、只重放少量增量，更快。

**边界与常见误解**："最多丢 1 秒"是 everysec 下的承诺，换 no 窗口大得多；开 AOF 不等于不丢。崩溃可能让 AOF 尾部留半条命令，redis-check-aof 可截断修复。别把快照当备份：dump.rdb 仍在同机磁盘，整机损坏需异地副本。fork/写时复制是实现细节，"窗口由 fsync 策略决定"才是要带走的判断。

**对应基础知识**：本节 RDB/AOF/混合对照表与 appendfsync everysec 配置与推导对应；过期时间戳也随持久化保存，见原理深挖 3；fork 子进程是"并非单线程"的时刻，呼应原理深挖 1。

<!-- /course-supplement -->

## 七、高可用

- **主从复制**：`REPLICAOF master_ip 6379`，从可读不可写
- **Sentinel**（哨兵）：监控 + 自动故障切换，3 个哨兵起步
- **Cluster**：原生分片，16384 个 slot 分到 N 个节点，支持横向扩展

小项目主从够，中型加哨兵，大型上 Cluster。

---

## 八、事务、乐观锁、Lua

### MULTI / EXEC

```bash
MULTI
INCR counter
INCR counter
EXEC
```

注意：Redis 事务**不是 ACID**！EXEC 期间命令打包发送但**不能回滚**，不能中途看结果再决定。

### WATCH 乐观锁

```bash
WATCH balance
GET balance        # 假设是 100
MULTI
DECRBY balance 50
EXEC               # 如果中间 balance 被别人改了，EXEC 返回 nil
```

### Lua（原子执行，工程首选）

```lua
-- decr_if_enough.lua
local cur = tonumber(redis.call('GET', KEYS[1]))
if cur and cur >= tonumber(ARGV[1]) then
  redis.call('DECRBY', KEYS[1], ARGV[1])
  return 1
end
return 0
```

```bash
redis-cli --eval decr_if_enough.lua balance , 50
```

**原子保证**：脚本期间 Redis 单线程不会插其他命令。

---

<!-- course-supplement: 八、事务、乐观锁、Lua -->
### 原理深挖 5 · 命令原子 ≠ 事务隔离：WATCH 与 Lua 各解决什么

**问题**：INCR 是原子的，为什么"GET 查余额再 DECRBY 扣款"还是会透支？MULTI/EXEC 打包执行，为什么不能"根据上一条结果决定下一条"？工程上为何首选 Lua？

**机制推导**：单命令原子性来自串行执行（原理深挖 1）：INCR 的读-改-写一口气完成。但**原子性不跨命令组合**：GET 和 DECRBY 之间，别的客户端命令可合法插进来——两个客户端都读到 60、都判断"够扣"，扣成 -40。坏掉的不是任何命令，而是"我读到之后世界不变"这个假设。

MULTI/EXEC 提供**隔离的批量执行**：命令先入队，EXEC 时整批串行、中途不被插入。但入队阶段命令不真正执行，拿不到中间结果，无法据此分支——"读-判断-写"表达不出。且**不保证全有或全无**：某条命令运行时出错（如对字符串自增），已执行的不回滚。要区分两种"原子"：执行不可分割（有）与结果全有或全无（没有），这才是"不是 ACID"的确切含义。

WATCH 走**乐观锁（CAS，比较并交换）**路线：入队前标记监视的键，EXEC 时校验没被改过——改过就放弃事务返回 nil，客户端重读重试。不阻塞别人，适合低冲突。Lua 走另一条路：脚本作为整体执行、中途不插入，**且内部能读中间结果再分支**，一次拿到隔离性与条件逻辑——这就是"够余额才扣款"必须写 Lua 的原因。代价是脚本占用主线程，须短小。

**对照实验**：把三种做法放进同一交错场景对比（机制模拟，Redis 实际行为以官方文档为准）。

```python
# 机制模拟：单线程命令队列——"插队"发生在两条命令之间，而不是命令内部
class RedisSim:
    def __init__(self):
        self.store = {"balance": 60}

    def get(self, k):
        return self.store[k]

    def decrby(self, k, n):
        self.store[k] -= n

# 方式一：客户端 GET 判断后再 DECRBY，两条命令之间被 B 插入
r = RedisSim()
a_read = r.get("balance")      # A 读到 60，判断"够扣"
b_read = r.get("balance")      # B 的命令插进来，也读到 60
if b_read >= 50:
    r.decrby("balance", 50)    # B 扣款 → 10
if a_read >= 50:
    r.decrby("balance", 50)    # A 基于过期读数扣款 → -40，透支
print("GET+DECRBY 交错:", r.store["balance"])

# 方式二：WATCH 乐观锁——EXEC 前校验被监视的键是否改过
r2 = RedisSim()
version = 0
watched = version              # WATCH balance：记下当前版本
read = r2.get("balance")
r2.decrby("balance", 50)       # 别人改了 balance
version += 1
exec_ok = (watched == version) # EXEC 时发现版本变了 → 整个事务放弃
print("WATCH 后被他改, EXEC 放弃:", not exec_ok)

# 方式三：Lua 脚本作为一个整体执行，中途不可能插入其他命令
r3 = RedisSim()
def decr_if_enough(redis, key, amount):
    cur = redis.get(key)       # 脚本内部可以读中间结果再分支
    if cur >= amount:
        redis.decrby(key, amount)
        return 1
    return 0
res_a = decr_if_enough(r3, "balance", 50)
res_b = decr_if_enough(r3, "balance", 50)
print("Lua 原子脚本:", r3.store["balance"], "两次返回:", res_a, res_b)
assert r.store["balance"] == -40
assert r3.store["balance"] == 10 and (res_a, res_b) == (1, 0)
```

```text
GET+DECRBY 交错: -40
WATCH 后被他改, EXEC 放弃: True
Lua 原子脚本: 10 两次返回: 1 0
```

朴素做法透支到 -40；WATCH 发现被改、放弃执行，客户端拿新值重试；Lua 第二次调用直接返回 0，无需重试。

**边界与常见误解**：入队时语法错误让 EXEC 拒绝整个事务，但运行时错误不回滚——两种失败处理不同。Lua 原子性不等于持久性：脚本成功不代表已落盘（见原理深挖 4）。长脚本阻塞所有客户端；lua-time-limit 超时后其他命令只收到 BUSY 报错，脚本不被杀死，SCRIPT KILL 仅在脚本尚未写入时有效。高冲突下 WATCH 重试风暴，应改用 Lua 或分布式锁（原理深挖 6）。

**对应基础知识**：本节 MULTI/EXEC、WATCH balance 与 decr_if_enough.lua 三段示例与实验三方式对应；串行模型见原理深挖 1；第十一节释放锁 Lua 的"比较 token 再删除"是同一 check-then-act 模式，见原理深挖 6。

<!-- /course-supplement -->

## 九、Pub/Sub vs Stream

- **Pub/Sub**：广播，订阅者掉线消息丢，无持久化
- **Stream**：消息持久化、消费组、ACK，类似 Kafka 简化版

新代码优先用 Stream。

---

## 十、客户端

**Python (redis-py)**：

```python
import redis.asyncio as redis

r = redis.Redis(host="localhost", port=6379, decode_responses=True)
await r.set("k", "v", ex=60)
v = await r.get("k")
```

**Node (ioredis)**：

```ts
import Redis from "ioredis";
const r = new Redis();
await r.set("k", "v", "EX", 60);
const v = await r.get("k");
```

---

## 十一、应用模式（重点）

### 1. 分布式锁（SETNX + 过期 + Lua 释放）

```python
import uuid

LOCK_KEY = "lock:order:1001"

async def acquire(timeout=10):
    token = str(uuid.uuid4())
    ok = await r.set(LOCK_KEY, token, nx=True, ex=timeout)
    return token if ok else None

RELEASE = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
else
  return 0
end
"""

async def release(token):
    await r.eval(RELEASE, 1, LOCK_KEY, token)
```

**为什么 Lua**：避免"我以为还是我的锁，但 GET 后 DEL 之前别人拿了"。

**生产建议**：直接用 **Redlock** 库或 [redis-py-lock]，别从零造。

### 2. 限流（令牌桶 / 滑动窗口 Lua）

```lua
-- KEYS[1] = key, ARGV[1] = capacity, ARGV[2] = rate(per sec), ARGV[3] = now
local data = redis.call('HMGET', KEYS[1], 'tokens', 'ts')
local tokens = tonumber(data[1]) or tonumber(ARGV[1])
local last = tonumber(data[2]) or tonumber(ARGV[3])
local delta = (tonumber(ARGV[3]) - last) * tonumber(ARGV[2])
tokens = math.min(tonumber(ARGV[1]), tokens + delta)
if tokens >= 1 then
  tokens = tokens - 1
  redis.call('HMSET', KEYS[1], 'tokens', tokens, 'ts', ARGV[3])
  redis.call('EXPIRE', KEYS[1], 60)
  return 1
else
  return 0
end
```

### 3. 排行榜

```python
await r.zincrby("lb:202606", 1, "alice")     # 加分
top10 = await r.zrevrange("lb:202606", 0, 9, withscores=True)
my_rank = await r.zrevrank("lb:202606", "alice")
```

### 4. 延迟队列

```python
# 投递：score = 执行时间戳
await r.zadd("delayq", {payload: time.time() + 60})

# 消费 worker（轮询）
while True:
    now = time.time()
    items = await r.zrangebyscore("delayq", 0, now, start=0, num=10)
    for it in items:
        # 用 ZREM 抢占（多 worker 防重）
        if await r.zrem("delayq", it):
            await handle(it)
    await asyncio.sleep(1)
```

### 5. 短链

```python
import hashlib, base64

def shorten(url):
    h = hashlib.md5(url.encode()).digest()[:6]
    code = base64.urlsafe_b64encode(h).decode().rstrip("=")
    await r.set(f"short:{code}", url)
    return code
```

---

<!-- course-supplement: 十一、应用模式（重点） -->
### 原理深挖 6 · 分布式锁与击穿防护：互斥、令牌与安全释放

**问题**：分布式锁有三个"多余"设计：随机 token、过期、释放用 Lua。SETNX 已保证互斥，为何不够？热点键失效瞬间，一把锁怎挡住上万请求砸库？

**机制推导**：推导锁需求。只用 SETNX：持有者崩溃锁永不释放——**死锁**，故加 EX 兜底。但过期引入新漏洞：A 业务没做完锁到期，B 拿锁；A 做完 DEL，**删的是 B 的锁**，C 又能拿锁，互斥失效。故锁值须是**标识持有者的随机 token**，释放先验证"还是不是我的锁"——即 GET-比较-再-DEL。

GET 与 DEL 是两条命令，之间锁可能到期易主——check-then-act 必须原子（原理深挖 5 同一课），故释放放 Lua。但这只防"误删别人的锁"，防不了"两持有者并发"。缓解靠**看门狗续期**（到期前自动续，如 Redisson）或 fencing token（递增令牌让下游拒绝旧持有者）；Redis 主从复制异步、切换可能丢锁——故 Redis 锁是**效率优化**而非正确性承诺，严格互斥交给 etcd/ZooKeeper 等 CP 组件。

同样"只放一个进去"的思路用在缓存即**击穿防护**：热点键失效瞬间并发请求全未命中、同时打库。互斥重建让只抢到锁的请求查库回写，其余稍候重读缓存，把 N 次查库压成 1 次。区分三兄弟：**穿透**（数据不存在，空值缓存或布隆过滤器）、**击穿**（单热点键失效）、**雪崩**（大批键同时失效，TTL 加抖动）。

**对照实验**：模拟"锁到期误删""互斥重建""空值防穿透"三场景（机制模拟，Redis 实际行为以官方文档为准）。

```python
# 机制模拟：SET NX EX 锁 + token 安全释放 + 互斥重建缓存 + 空值缓存
class RedisSim:
    def __init__(self):
        self.store = {}   # key -> (value, 到期时间戳)
        self.now = 0

    def _lazy(self, key):
        if key in self.store and self.store[key][1] <= self.now:
            del self.store[key]

    def set_nx_ex(self, key, token, ttl):   # 对应 SET key token NX EX ttl
        self._lazy(key)
        if key in self.store:
            return False
        self.store[key] = (token, self.now + ttl)
        return True

    def set(self, key, value):
        self.store[key] = (value, float("inf"))

    def get(self, key):
        self._lazy(key)
        return self.store[key][0] if key in self.store else None

    def release(self, key, token):          # 对应释放 Lua：比较并删除合为一步
        self._lazy(key)
        if key in self.store and self.store[key][0] == token:
            del self.store[key]
            return 1
        return 0

# 场景 1：A 的锁超时，B 合法持有；A 迟到的释放不能删掉 B 的锁
r = RedisSim()
assert r.set_nx_ex("lock:job", "token-A", 10)
r.now = 11                                   # A 业务没做完，锁已到期
assert r.set_nx_ex("lock:job", "token-B", 10)
print("A 迟到释放返回:", r.release("lock:job", "token-A"))
print("B 的锁仍在:", r.get("lock:job") == "token-B")

db_hits = 0
def query_db():
    global db_hits
    db_hits += 1
    return "hot_data"

# 场景 2：热点键失效，5 个请求并发未命中（都在回写前读了缓存）
cache = RedisSim()
pending = [cache.get("hot_key") for _ in range(5)]   # 全是 None
holders = []
for i in range(5):
    token = f"req{i}"
    if cache.set_nx_ex("lock:hot", token, 5):        # 只有 req0 抢到重建锁
        holders.append(token)
        val = query_db()
        cache.set("hot_key", val)
    # 未抢到者：真实实现会短暂等待后重读缓存；这里重建已同步完成
    assert cache.get("hot_key") == "hot_data"
for token in holders:
    cache.release("lock:hot", token)
print("互斥重建 DB 命中:", db_hits)

# 对照：不加锁，同样的并发未命中
cache2 = RedisSim()
pending2 = [cache2.get("hot_key") for _ in range(5)]
db_hits = 0
for i in range(5):
    if pending2[i] is None:
        val = query_db()
        cache2.set("hot_key", val)
print("无锁 DB 命中:", db_hits)

# 场景 3：穿透——查不存在的用户，空值缓存挡住重复打库
def query_user(uid):
    global db_hits
    db_hits += 1
    return None                              # 数据库里根本没有这条数据
cache3 = RedisSim()
db_hits = 0
for _ in range(5):
    val = cache3.get("user:999")
    if val is None:
        query_user("user:999")
        cache3.set("user:999", "<NULL>")     # 缓存空值标记，真实实现配短 TTL
print("空值缓存 DB 命中:", db_hits)
assert db_hits == 1
```

```text
A 迟到释放返回: 0
B 的锁仍在: True
互斥重建 DB 命中: 1
无锁 DB 命中: 5
空值缓存 DB 命中: 1
```

A 释放返回 0——token 不符，B 的锁无损；5 个并发请求互斥后只 1 次查库，不加锁则 5 次；空值缓存把"查不存在数据"的重复打库压成 1 次。

**边界与常见误解**：SETNX 与 EXPIRE 拆两条命令是错的——中间崩溃留下永不过期的锁，须 SET key token NX EX 一条完成。续期不能根治"业务超锁寿命"，关键操作要幂等或配 fencing。空值缓存配短 TTL，否则真实数据随后写入却读不到。本周实战"100 并发只 1 个拿锁"单测即其真实 Redis 版。

**对应基础知识**：本节 acquire/release 代码与"为什么 Lua"段落同推导对应；check-then-act 原子性见原理深挖 5；锁过期与惰性删除见原理深挖 3；延迟队列 ZREM 抢占也是"只有一个成功"的互斥，复用原理深挖 2 有序结构。

<!-- /course-supplement -->

## 十二、本周实战

写一个 `redis-toolbox` 项目，包含 4 个子模块：

1. **限流器**：FastAPI 中间件，令牌桶 Lua，QPS 限 10
2. **分布式锁**：上面那段，写单测验证 100 并发只有 1 个拿到
3. **排行榜**：CLI 程序，加分 + 查询 Top10 + 查我名次
4. **延迟队列**：`enqueue(payload, delay_sec)` + worker，验证 60 秒后消费到

加 README，附性能测试结果（locust 跑限流接口）。

---

## 十三、Checklist

- [ ] 5 种基本类型每种说出 2 个真实业务用法
- [ ] 写得出"加锁、释放锁"完整 Lua
- [ ] 知道 Pub/Sub 和 Stream 何时选哪个
- [ ] RDB / AOF / 混合 区别清晰
- [ ] 哨兵和 Cluster 区别讲得清
- [ ] 限流、排行榜、延迟队列三个 demo 跑通

下一周回到关系型数据库，但用 **ORM** 让代码层不再写裸 SQL。
