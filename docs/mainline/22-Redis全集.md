# 22 Redis全集

> 后端、数据库与部署　·　主课　·　本课焦点：定义缓存的有效范围　·　含验收约 2.5 小时

## 引子 · 员工刚调岗，旧制度还能在缓存里待十分钟。

如果命中就直接返回，撤权何时才生效？把缓存有效期设成一分钟，只是把这段暴露时间缩短了。

**学到什么程度**　能判断原子操作覆盖哪些步骤，以及数据库和缓存之间可能出现的旧读。集群内部选举可延后。

## 第 1 步 · 先做一个会返回旧结果的缓存

把缓存看成字典。服务端第一次算出答案后留下副本，第二次查同一个键时可以跳过计算。若键只有问题文本，换了提问者会命中哪一份？
先做一次纸面命中。在同一行写 `VPN → 甲组入口`，让乙组也查 VPN。如果系统此时直接按左边找右边，它连提问者换了都不知道。下面只需先看字符串的存取，其他结构留到需要时对照。

### Redis 的位置

**类比**：PostgreSQL 是仓库，又大又结构化但拿东西要走过去；Redis 是你桌上的便利贴，**速度极快但容量小**。99% 的高并发场景缺的不是数据库，是**缓存层**。

Redis 还能干别的：分布式锁、限流、排行榜、消息队列、地理位置、签到、计数器…… 是后端工程师的瑞士军刀。

### 5 种基本数据类型

#### String（万能选手）

`INCR` 在 Redis 服务端一步完成读改写，多客户端并发加计数也不会丢更新。`SETEX` 把写入和过期合成一条原子命令，避免 SET 后进程崩掉留下永不过期的 session。`SET key val NX EX 30` 是原子抢锁：`NX` 保证键不存在才写，`EX` 同时挂过期；注意普通 `SET` 覆盖已有键会抹掉旧 TTL（想保留需加 `KEEPTTL`）。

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

#### List（双端链表）

`LPUSH q "task1" "task2"` 依次从左端塞，列表变成 `[task2, task1]`；左边进、右边 `RPOP` 出，弹出顺序仍是 task1 先、task2 后（FIFO）。`BLPOP q 5` 在队列空时最多等 5 秒。最大隐患是 `RPOP` 弹出即删：worker 拿到任务还没处理完就崩溃，这条消息就永久丢了；要求可靠投递改用 Redis Stream 的待确认机制。

```bash
LPUSH q "task1" "task2"   # 左推
RPUSH q "task3"            # 右推
LRANGE q 0 -1             # 查看全部
RPOP q                     # 右弹
BLPOP q 5                  # 阻塞弹（5 秒）
LLEN q
```

**用途**：消息队列（粗糙版）、最近 N 条记录（LPUSH + LTRIM）、时间线。

#### Hash（对象）

Hash 是一个 key 里存多个字段，`HINCRBY user:1 age 1` 只原子修改 `age` 字段，不用像 String 存 JSON 那样整段读出、反序列化、再写回——既省流量，也避免两个客户端同时改不同字段时互相覆盖。注意两个边界：TTL 传统上只能设在 `user:1` 整个键上，Redis 7.4+ 才新增 `HEXPIRE` 等命令支持给单个字段设过期；`HGETALL` 返回字段顺序不要当固定顺序依赖。

```bash
HSET user:1 name alice age 30 city beijing
HGET user:1 name
HGETALL user:1
HINCRBY user:1 age 1
```

**用途**：用对象式缓存代替"整个 JSON 反复序列化"。

#### Set（无序集合）

Set 底层哈希表自动去重，`SISMEMBER` 以 O(1) 判断“是否已领券”，重复 `SADD` 直接忽略。交并差在服务端算完返回，重点看 `SDIFF tags1 tags2` 是“在 tags1 但不在 tags2”，参数左右颠倒结果完全不同。`SMEMBERS` 一次取全量，集合到几十万成员以上会阻塞服务，改用 `SSCAN` 游标分批遍历。

```bash
SADD tags "go" "rust" "python"
SISMEMBER tags "go"
SMEMBERS tags
SINTER tags1 tags2     # 交集（共同好友）
SUNION  tags1 tags2     # 并集
SDIFF   tags1 tags2     # 差集
```

**用途**：标签、共同好友、去重。

#### Sorted Set / ZSET（排行榜杀器）

```bash
ZADD lb 100 alice 90 bob 95 carol
ZREVRANGE lb 0 9 WITHSCORES   # Top 10
ZRANK   lb alice               # 名次（升序）
ZREVRANK lb alice              # 名次（降序）
ZINCRBY lb 5 alice
ZRANGEBYSCORE lb 80 100
```

**用途**：排行榜、延迟队列（用时间戳作 score）、按时间窗的最近 N 条。

<details>
<summary>按需展开 · 安装</summary>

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

</details>

<details>
<summary>按需展开 · 高级类型</summary>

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

</details>

<details>
<summary>按需展开 · Pub/Sub vs Stream</summary>

- **Pub/Sub**：广播，订阅者掉线消息丢，无持久化
- **Stream**：消息持久化、消费组、ACK，类似 Kafka 简化版

新代码优先用 Stream。

</details>

<details>
<summary>按需展开 · 客户端</summary>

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

</details>

## 第 2 步 · 十分钟后自动删除，能保证现在安全吗

### 案例推演 · 先预测结果，再看演示

先按最新权限确定能访问的资料集合，再去对应范围取结果。制度修订改变内容版本，调岗改变可见范围，两者要分开处理。让缓存里的旧值继续存在，再看已撤权用户能否取到它。

用四张卡片代表甲乙两组各自的 v1 和 v2。先固定组别换版本，再固定版本换组别。若有两张不该共享结果的卡片用了同一个键，把缺少的条件补上。

### 过期与淘汰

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

## 第 3 步 · 删除正确的键，旧内容又从哪里回来

### 事务、乐观锁、Lua

#### MULTI / EXEC

`MULTI` 开启后，后面的 `INCR` 只放进队列不执行，敲 `EXEC` 才一口气按顺序跑完，跑的过程中其他客户端的命令插不进来（有隔离性）。正文提醒“不是 ACID”主要指**没有回滚**：比如某条 INCR 因为值是文字失败，前面已执行成功的命令不会撤销，你拿到的是逐条结果的数组（失败项是错误对象）。排队阶段如果有命令名拼错等语法错误，EXEC 会整批拒绝一条不跑。另外只想减少网络往返不要事务语义时，用客户端 pipeline 更合适。

```bash
MULTI
INCR counter
INCR counter
EXEC
```

MULTI 之后的命令先排队，EXEC 触发后按顺序执行，其他客户端不会插入中间。排队阶段若命令格式本身出错，整个事务可能无法开始。执行阶段若某条命令因键类型不符而失败，其他命令仍可成功，已经完成的写入不会回滚。需要根据读取结果决定是否写入时，可用 WATCH 检测并发修改或用脚本在服务端先校验再写入。参见 [Redis 事务错误处理](https://redis.io/docs/latest/develop/using-commands/transactions/)。

#### WATCH 乐观锁

`WATCH` 是乐观锁：执行 `WATCH balance` 后，紧跟着在 `MULTI` 之前 `GET` 读到余额 100 算好结果；如果在你 `EXEC` 之前，任何别的客户端动过 `balance`（哪怕改了又改回来），`EXEC` 会整批放弃执行并返回 nil，队列里的 `DECRBY` 一条都没跑。所以客户端必须写重试循环：收到 nil 就重新 `WATCH`、重读最新余额、重算再提交（设最大重试次数）；中途不想执行了用 `UNWATCH` 解除监视。

```bash
WATCH balance
GET balance        # 假设是 100
MULTI
DECRBY balance 50
EXEC               # 如果中间 balance 被别人改了，EXEC 返回 nil
```

#### Lua（原子执行，工程首选）

Lua 脚本在 Redis 主线程里作为一条命令原子执行完，“读余额-判断-扣减”中间不会插入别的客户端命令。注意 Lua 里 `GET` 拿到的是字符串（键不存在是 `false`），必须 `tonumber(...)` 转数字后才能比大小；脚本 `return 1/0` 比返回布尔值省心（Lua 的 false 映射到 Redis 会变 nil）。命令行的逗号分隔符左边归 `KEYS`、右边归 `ARGV`，写错位置会报键数不匹配。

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

脚本执行期间其他客户端的命令不会插入。先校验扣减量是正整数并验证余额，再执行写入。脚本若在某次写入之后报错，先前修改也不会自动回滚。

### 原理推演 · 删过缓存，旧值是怎么回来的？

A 未命中缓存，从数据库读出 v1 后暂停。B 提交 v2 并删除缓存。A 恢复执行，把手里的 v1 填回原键。每条 Redis 命令都能原子完成，跨系统的先后关系仍然出了问题。若读取方从可信位置获得当前版本，并按版本取键，A 回填的 v1 就不会覆盖 v2。还要检查“当前版本”本身何时更新。

让慢请求在写回前再次核对版本，或写回旧版本专用的键。重演相同的交错顺序，确认新读取者不会访问它。

## 第 4 步 · 如果大家同时读不到缓存

**缓存三兄弟别混名，练习不强制起 Redis**：缓存穿透是查“根本不存在的数据”，每次都绕过缓存打库（用空值短 TTL 或布隆过滤器挡）；缓存击穿是**单个热点 key** 恰好过期、所有请求同时回源（用单飞互斥锁或逻辑过期重建）；缓存雪崩是**大量 key 同时过期**（给 TTL 加随机抖动、分批预热）。本仓库未安装 redis 包，下面的键设计与撤权练习先用 Python 字典模拟缓存即可，重点是想清楚键里必须带租户与权限/语料版本。

### 应用模式

#### 分布式锁（SETNX + 过期 + Lua 释放）

锁的 value 存随机 `token` 当主人标识，释放用 Lua 先 `GET` 比对再 `DEL`：如果任务跑超时、锁已过期被别人抢走，直接 `DEL` 就会误删别人的新锁；Lua 保证比对与删除之间不被插队。另外锁提前过期导致两段业务重叠执行时，扣款这类关键操作还得有幂等键兜底；多节点生产锁优先用 Redlock 库而非手写。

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

假设 A 的租约到期后 B 拿到锁。上述 Lua 能避免 A 释放 B 的锁，却无法阻止恢复运行的 A 继续写入旧数据。涉及工单唯一性时，仍要在真正存储工单的数据库里校验请求号和业务版本。

#### 限流（令牌桶 / 滑动窗口 Lua）

令牌桶按“距上次更新秒数 × 速率”惰性补币，并用 `min(capacity, ...)` 封顶——`capacity` 同时决定了允许的最大突发请求量。够 1 个令牌就扣减写回并顺手 `EXPIRE` 清理闲置键，不够返回 0。Lua 保证多实例并发扣减不竞态；脚本里时间由参数传入便于测试，但各应用服务器时钟若有偏差要统一时间源。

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

#### 排行榜

ZSet 按 score 自动排序，`zincrby` 原子加分，key 名带年月（下月换新 key）即可按月重置榜单；`zrevrange(..., 0, 9)` 取下标 0 到 9 共 10 人。坑在 `zrevrank`：返回从 0 开始的名次下标，第 1 名是 0（展示要 `+1`），且没上榜返回 `None`，直接 `None + 1` 会报 TypeError，必须先判空。分数相同时按成员字符串字典序排。

```python
await r.zincrby("lb:202606", 1, "alice")     # 加分
top10 = await r.zrevrange("lb:202606", 0, 9, withscores=True)
my_rank = await r.zrevrank("lb:202606", "alice")
```

#### 延迟队列

延迟队列把执行时间戳存进 ZSet 的 score，靠 `zrangebyscore(key, 0, now, ...)` 捞出已到期任务。多 worker 同时抢到同一批任务时，靠 `if await r.zrem(...)` 原子删除抢占：只有返回 1 的那个 worker 真正执行 `handle`，其余自动跳过。注意 `zadd` 成员相同只会更新分数，所以任务内容要带唯一 ID；且 `handle` 中途崩溃不会重试，高可靠场景需配数据库状态机。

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

#### 短链

短链函数必须是 `async def shorten(url):`——内部 `await r.set` 是异步调用，写成普通 `def` 会直接 SyntaxError，调用处也要 `await shorten(url)`。原理是取 md5 原始字节前 6 字节（48 位）转 URL 安全 base64 得到约 8 位短码。生产上两点别漏：48 位仍可能碰撞，写入用 `SET NX` 或先查冲突防不同网址撞码；不设 `ex` 过期活动短链会永久占内存。

```python
import hashlib, base64

async def shorten(url):
    h = hashlib.md5(url.encode()).digest()[:6]
    code = base64.urlsafe_b64encode(h).decode().rstrip("=")
    await r.set(f"short:{code}", url)
    return code
```

测两种负载，千人问同一个热门问题、千人各问一个不存在的问题。观察实际打到数据库的次数，解释合并同键请求在哪个实验里才有帮助。

### 持久化

| 方式 | 原理 | 优点 | 缺点 |
|---|---|---|---|
| **RDB** | 周期性快照 dump.rdb | 文件小、恢复快 | 丢数据可能多 |
| **AOF** | 追加每条写命令到日志 | 几乎不丢 | 文件大、恢复慢 |
| **混合**（推荐） | RDB + 增量 AOF | 兼顾两者 | 7.0+ 默认 |

`appendonly yes` + `appendfsync everysec`：每秒 fsync，最多丢 1 秒数据。

### 高可用

- **主从复制**：`REPLICAOF master_ip 6379`，从可读不可写
- **Sentinel**（哨兵）：监控 + 自动故障切换，3 个哨兵起步
- **Cluster**：原生分片，16384 个 slot 分到 N 个节点，支持横向扩展

小项目主从够，中型加哨兵，大型上 Cluster。

### 本课实战

写一个 `redis-toolbox` 项目，包含 4 个子模块：

1. **限流器**：FastAPI 中间件，令牌桶 Lua，QPS 限 10
2. **分布式锁**：上面那段，写单测验证 100 并发只有 1 个拿到
3. **排行榜**：CLI 程序，加分 + 查询 Top10 + 查我名次
4. **延迟队列**：`enqueue(payload, delay_sec)` + worker，验证 60 秒后消费到

加 README，附性能测试结果（locust 跑限流接口）。

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · Redis 命令执行是单线程，为什么还快**

为什么 Lua 脚本能保证原子性，而多条命令拼起来不行？

**自测 2 · 穿透、击穿、雪崩的区别**

给三种场景各配一个最直接的对策，并说明理由。

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. Redis 命令执行是单线程，为什么还快**

- 直觉：纯内存操作 + IO 多路复用 + 避免锁和线程切换；命令执行单线程让单条命令和 Lua 脚本天然原子。
- 卡点：一个慢命令（遍历大 key、删除大集合）会阻塞所有请求；CPU 密集计算不该放 Redis。

**2. 穿透、击穿、雪崩的区别**

- 直觉：穿透是查根本不存在的数据；击穿是单个热点 key 过期瞬间大量请求打到数据库；雪崩是大量 key 同时过期。
- 卡点：三种问题对策不同：空值缓存或布隆过滤器、互斥重建或逻辑过期、随机 TTL 或多级缓存。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- Redis 是单线程执行命令的内存数据库（6+ 网络 I/O 多线程，命令执行仍单线程）：单条命令原子，但**多条命令组合不是原子**；复杂读改写用 Lua 脚本或 `MULTI/EXEC`，并避免 `KEYS *`/大 key 阻塞。
- 过期与淘汰：`EXPIRE` 到点删除（惰性+定期），`maxmemory-policy` 决定内存满时淘汰策略（`allkeys-lru`/`volatile-ttl` 等）；缓存击穿用互斥锁或逻辑过期，雪崩加随机 TTL。
- 分布式锁：`SET key token NX PX ttl` 加锁 + Lua 比对 token 后删除；但 GC 停顿/租约过期后旧持有者仍可能继续写，所以关键资源需要**fencing token（单调递增版本号）**由存储层拒绝旧版本写入；Redlock 在时钟漂移下有争议，强一致场景优先数据库唯一约束/事务。
- Redis 不保证持久化不丢数据（RDB/AOF 有窗口），不能当唯一真相源；数据库是事实源，缓存只是加速层。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**Checklist**

- [ ] 5 种基本类型每种说出 2 个真实业务用法
- [ ] 写得出"加锁、释放锁"完整 Lua
- [ ] 知道 Pub/Sub 和 Stream 何时选哪个
- [ ] RDB / AOF / 混合 区别清晰
- [ ] 哨兵和 Cluster 区别讲得清
- [ ] 限流、排行榜、延迟队列三个 demo 跑通

</details>

## 本课验收

用两个组织、两版制度设计四个缓存键。撤回一个用户权限，证明旧答案无法再读出。记录判断发生在查缓存前还是命中之后。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

固定查询 q 与同一可见范围，枚举 `A:v1:q`、`A:v2:q`、`B:v1:q`、`B:v2:q`。同组织不同权限还要细分范围或用户。撤权后先拒绝访问，再检查日志确认旧值没被返回。

</details>

---

原作者 Karovia · [W03-Redis全集](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W03-Redis%E5%85%A8%E9%9B%86.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./21-认证授权.md)　·　[主线目录](./index.md)　·　[下一课 · 23 限流、缓存与可靠重试 →](./23-限流、缓存与可靠重试.md)
