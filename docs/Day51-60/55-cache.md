# 第 55 课　缓存与数据失效

缓存是保存在较快位置、可以重复使用的计算结果。一次查询在缓存中找到合适结果叫命中，没找到时需要执行实际计算或读取数据源。

## 函数结果缓存

```python
from functools import lru_cache

@lru_cache(maxsize=2)
def square(n):
    print("计算", n)
    return n * n

for n in [2, 3, 2, 4, 3]:
    print(square(n))
print(square.cache_info())
```

容量为 2。读取 2、3 后两项都已保存。再次读取 2 命中，3 变成最久没有使用的一项。存入 4 时淘汰 3，最后一次访问 3 又需要计算。总共命中 1 次、未命中 4 次。

## 缓存键和更新

```python
source = {"blue": 1}
cache = {}

def seats(key):
    if key not in cache:
        cache[key] = source[key]
    return cache[key]

print(seats("blue"))        # 1
source["blue"] = 0
print(seats("blue"))        # 1
cache.pop("blue", None)
print(seats("blue"))        # 0
```

源数据变化后，旧副本不会自动跟着变化。常用办法包括写入后使旧键失效、设置有效期、按数据版本生成新键。先读后写又可能与其他请求交错，所以最终能否报名仍要在数据库事务中决定。

## 何时不适合共用缓存

一天的公开活动简介适合重复读取。包含 mine 的列表与具体访问者有关，若缓存键只包含价格，可能把甲的报名状态发送给乙。把可共享的公开内容与每次查询的个人状态分开，能使边界更清楚。

多个请求在同一热门键过期时同时回源会突然增加负载。可以合并同一个键的并发加载，或者对大量不同键的过期时间作分散处理。

## 练习

若命中用 2 毫秒，未命中共需 52 毫秒，命中率为 90%，平均需要多少毫秒？为什么这不足以评价最慢的请求？

<details>
<summary>参考解答</summary>

按两种情形的比例加权得到 `0.9 × 2 + 0.1 × 52 = 7` 毫秒。仍有十分之一的请求要等 52 毫秒。平均数会掩盖慢请求。

</details>
