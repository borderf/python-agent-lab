# 06　让程序逐个检查活动

从今天开始，一行输出就能代表一个产品决定。价格刚好等于预算时能不能选？免费但在户外呢？先跟使用者约定好，再写符号。

## 分支像一道有顺序的选择题

新建 `pick.py`。我们先接受一条规则，下雨时不参加室外活动。

```python
price = 39
budget = 39
raining = True
indoors = False

if price > budget:
    print("超出预算")
elif raining and not indoors:
    print("下雨，先看看室内项目")
else:
    print("可以参加")
```

`if` 先检查第一项。39 大于 39 吗？不成立。`elif` 接着检查第二项。`not` 把 False 翻成 True，`and` 要求两侧都为真。因此输出第二条，后面的 else 跳过。改成两个独立的 if 后，两个判断都有机会执行。把预算改成 20，观察区别。

每个条件后用英文冒号。往右缩进四个空格表示哪些语句属于这一段；恢复到左边表示这段结束。输入 `"False"` 是有内容的字符串，放进 if 会被当作真。表示布尔值时别加引号。

## 连续处理三个价格

把下面的程序另存为 `prices.py`。方括号里是一个列表，for 每次拿一个值，按从左到右的顺序让 price 指向它。

```python
budget = 30
count = 0
for price in [0, 39, 0]:
    if price > budget:
        continue
    count = count + 1
    print("找到", price, "元的活动")
print("合计", count)
```

| 本轮 price | 超预算吗 | 本轮结束后的 count |
| --- | --- | --- |
| 0 | 否 | 1 |
| 39 | 是，跳到下一轮 | 1 |
| 0 | 否 | 2 |

把第一行改成 39，第三条也应计入，总数为 3。把最后的 print 缩进一层，观察为什么会出现好几次“合计”。当你只想找第一条符合条件的记录，可以在找到后用 `break` 提前结束整个循环。

## 不知道要重复几次怎么办

```python
while True:
    choice = input("只看室内吗？输入 y 或 n：").strip().lower()
    if choice in ["y", "n"]:
        break
    print("没看懂，请再试一次")
print("只看室内", choice == "y")
```

`while` 每一轮开始前检查条件。True 总成立，所以要安排离开的路径。strip 清除首尾空白，lower 把英文字母转小写。先输入 x，再输入带空格的 Y。误写了停不下来的循环，在终端按 Ctrl+C 中断。

## 练习

依次检查 0、20、39、60 四个价格。只要免费或处在 30 到 50 元之间就显示。从中找出第一场符合条件的收费活动。预测边界值 30、50 会怎样。

<details>
<summary>做完再看参考解法</summary>

```python
prices = [0, 20, 39, 60]
for price in prices:
    if price == 0 or 30 <= price <= 50:
        print(price)

for price in prices:
    if 30 <= price <= 50:
        print("第一场", price)
        break
```

`or` 只要一侧成立就通过。第一段显示 0、39，第二段停在 39，30 和 50 都包含在区间内。若列表没有符合条件的收费活动，第二段将安静地结束。产品上应考虑给用户一个提示。

</details>
