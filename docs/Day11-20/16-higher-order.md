# 第 16 课　高阶函数与排序

Python 的函数可以赋给变量，也可以传给另一个函数。接收函数作为参数或返回函数的函数称为高阶函数。

## 函数名与函数调用

```python
f = abs
print(f(-8))                        # 8
print(sorted([-3, 2, -1], key=f))   # [-1, 2, -3]
```

`abs` 代表函数自身，`abs(-8)` 才是调用后的结果。sorted 用 key 分别计算每项的排序依据，然后返回排好序的原始元素。

## lambda 表达式

```python
rows = [("小林", 82), ("小江", 91), ("小齐", 82)]
print(sorted(rows, key=lambda r: r[1], reverse=True))
```

lambda 定义只包含一个表达式的小函数。这里与 `def score(r): return r[1]` 等效。排序结果依次是小江、小林、小齐。相同分数仍保持原来的先后次序，称为稳定排序。若要求分数降序、同分按名字升序，可使用 `key=lambda r: (-r[1], r[0])`。

## 映射、过滤与偏函数

```python
from functools import partial

parse_hex = partial(int, base=16)
print(parse_hex("ff"))                       # 255
items = ["3", "-1", "4"]
numbers = map(int, items)
positive = filter(lambda n: n > 0, numbers)
print(list(positive))                        # [3, 4]
print(list(positive))                        # []
```

partial 固定一部分参数，得到一个新调用方式。map 对每项做变换，filter 保留判断结果为真的项。两者按需产生结果，迭代完不会自行重新开始。小任务也可用 `[n for n in map(int, items) if n > 0]` 表达。

## 写一个接收函数的函数

给一组价格打折或扣除优惠券，遍历价格的步骤完全相同，只有每次计算新价格的公式不同。把这个公式作为函数传进来。

```python
def adjust(prices, rule):
    result = []
    for price in prices:
        result.append(rule(price))
    return result

def coupon(price):
    return max(0, price - 300)

prices = [100, 600, 1200]
print(adjust(prices, coupon))
print(adjust(prices, lambda p: p * 9 // 10))
```

第一种方案每件减 300 分，最低减到零。第二种方案按原价九折计算，余下不足一分的部分舍去。输出为 `[0, 300, 900]` 和 `[90, 540, 1080]`。传入 coupon 时它还没有运行，等到循环取到 100，才执行第一次 `coupon(100)`。

可以把 adjust 的循环换成 `return [rule(price) for price in prices]`。要同时打印计算前后的单价，保留普通循环通常更容易调试。选用 lambda 时也要看公式是否值得单独命名和测试。

## 练习

有三个文件名 `["B.txt","a.txt","A.TXT"]`，忽略大小写排序，并保留原始拼写。再按末尾扩展名分组。

<details>
<summary>参考解答</summary>

`sorted(names, key=str.lower)` 得到 `['a.txt', 'A.TXT', 'B.txt']`。对每个名字用 `ext = name.rsplit(".", 1)[-1].lower()` 得到分组键，再向 `groups.setdefault(ext, [])` 追加原名。

</details>
