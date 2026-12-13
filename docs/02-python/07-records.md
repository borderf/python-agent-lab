# 07　列表、字典和会一起变化的数据

价格和名称分开放，删去第二个价格却忘记删名称，就会给蓝晒课标上“免费”。我们需要一种结构，让同一场活动的资料一直放在一起。

## 读懂两层容器

新建 `records.py`。花括号里的字典用键找到值，冒号左边是键。最外层的列表保留顺序。

```python
events = [
    {"id": "bird", "title": "河岸观鸟", "price": 0, "indoors": False},
    {"id": "blue", "title": "蓝晒工作坊", "price": 39, "indoors": True},
    {"id": "draw", "title": "室内速写", "price": 0, "indoors": True},
]
print(len(events))
print(events[0]["title"])
print(events[-1].get("place", "地点待定"))
print([event["id"] for event in events[:2]])
```

逐行输出 3、河岸观鸟、地点待定、`['bird', 'blue']`。下标从 0 开始，-1 取最后一项。切片 `[:2]` 取到下标 2 之前。用方括号直接读不存在的键会引发 KeyError。必填价格缺失时应该让错误暴露，否则默认填 0 会把收费课误报为免费。

id 是一场活动稳定的标识。按价格排序后第二项换了，blue 仍指蓝晒。后面写报名接口会用到这个区别。

## 筛出免费室内课

继续写在同一个文件末尾。先建空列表，满足条件就把这一项追加到末尾。

```python
visible = []
for event in events:
    if event["indoors"] and event["price"] == 0:
        visible.append(event)
print([item["title"] for item in visible])
```

最后一行是列表推导式。把它念成“对 visible 里的每个 item，取它的 title，组成新列表”。这里应只剩室内速写。先写普通循环也完全可以。

## 一个容易误伤原数据的操作

```python
visible[0]["title"] = "已选"
print(events[2]["title"])
```

两个列表不同，但它们里面放着同一个字典的引用，所以原来的室内速写也变了。撤销上面两行，换成下面三行，重新运行。

```python
card = visible[0].copy()
card["title"] = "已选 · " + card["title"]
print(card["title"], events[2]["title"])
```

现在只有卡片带“已选”。这种拷贝只复制字典外层。若里面还有一个标签列表，修改那个列表仍可能互相影响。本项目把“是否选中”保存在单独的字段里。

## 练习

生成一份按价格从低到高的活动标题表，原列表保持原样。再检查 id 有没有重复，可以用 `set` 集合去掉重复值。先试原数据，再故意把 draw 改成 bird。

<details>
<summary>做完再看参考解法</summary>

```python
def fee(item):
    return item["price"]

ordered = sorted(events, key=fee)
print([r["title"] for r in ordered])
ids = [r["id"] for r in events]
print("有重复", len(ids) != len(set(ids)))
```

fee 是给 sorted 的取值规则，下一课讲函数。结果为河岸观鸟、室内速写、蓝晒工作坊。相同价格的记录保留原本顺序。重复检查先输出 False，改动后变成 True。集合适合做去重和成员检查，不能依赖它保存原顺序。

</details>
