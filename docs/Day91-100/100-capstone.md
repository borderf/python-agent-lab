# 第 100 课　综合实战　从时长筛选到智能推荐

回到第 92 课的访谈场景。小安周日只有一小时，原页面需要逐张阅读时长。你的任务是把时间预算做成一个完整功能。先关掉答案，单独做一次。功能长度不重要，关键是你能解释从用户需要到最终数据的每个决定。

## 先给自己一页需求

**目标**是在输入 60 分钟后，看不到超过一小时的活动，刚好一小时的活动仍可报名。时间只计算活动本身，暂不包含通勤。控件必须把这个限制说出来。可选择 60、90 或不限。刷新余位和取消报名后仍遵守当前条件。

**验收**使用项目初始数据。不限得到三条，60 分钟只剩室内速写，90 分钟得到蓝晒和速写。90 分钟且仅免费只剩速写。直接请求 0 或负数分钟，API 应返回 422。不得改变已有的名额与取消规则。

**助手**支持一句精确的“推荐一小时内的室内活动”。只报有余位的室内活动，答案不能编造通勤时间。无合适活动时说清楚。把这个问题加到行为测试，不能只看 source。

## 怎样证明一条需求从页面到数据库都成立

“最多一小时”的边界是 60 分钟。**边界值测试**专门检查分界线和两侧最靠近它的取值。固定一场时长为 60 分钟的活动，分别把预算设为 59、60 和 61，应该得到不显示、显示、显示。只测 59 和 61，无法区分开发时写的是小于还是小于等于。

页面只提供 60、90 和不限，怎么测到 59？直接向接口传参。不同层的检查各自回答一个问题。

- **接口**检查传入的分钟数是否有效，边界值是否筛对。
- **页面**检查下拉框是否真的把参数送出，刷新后是否沿用选择。
- **助手**还要检查当前余位。哪怕活动恰好 60 分钟，报满后也不能推荐。

最后再跑原来的费用筛选和报名测试。给新功能写验收，给旧功能做回归，两者一起才知道这次改动影响了谁。

**一场满员的 60 分钟活动仍出现在列表，助手却没有推荐它，这一定是错误吗？**

看两处的约定。列表按时长展示，允许保留已满的卡片，已经报名的人还要从这里取消。助手只推荐有余位的场次。若其他条件一致，这两个结果可以同时正确。

## 实现顺序

1. 在项目副本上练习。使用 Git 时可以用 `git switch -c feature/duration` 新建分支。画一个窄屏草图，找一个人读出时长控件的含义。
2. 在 tests/test_weekend.py 增加一个测试方法，先看到失败，再改 list_events。
3. 给界面添加 select，沿用 update，观察 Network 里有没有新增查询参数。
4. 给 answer 增加专门的只读分支。在临时库把速写报满，检查答复变化。
5. 运行全部测试。录下或写出“空结果、刚好 60 分钟、报名后刷新”三条验收记录。保留一次失败和修正的原因。

## 练习

交付一份可以由另一人从零复现的版本。需要一页需求、一次带观察记录的试用、实现、自动化测试、启动办法和已知限制。以下是可以逐段对照的实现。先给自己一个机会独立完成。

<details>
<summary>参考解答</summary>

**一，给 BookingTest 增加方法。** 方法和同一个类里的其他 test 方法对齐。原接口忽略未知查询参数，第一条就应揭露问题。

```python
    def test_duration(self):
        with TestClient(self.app) as client:
            for value, ids in [(60, ["draw"]), (90, ["blue", "draw"])]:
                rows = client.get("/api/events", params={"minutes": value}).json()
                self.assertEqual([r["id"] for r in rows], ids)
            rows = client.get("/api/events?minutes=90&budget=0").json()
            self.assertEqual([r["id"] for r in rows], ["draw"])
            for invalid in (0, -1):
                self.assertEqual(client.get("/api/events", params={"minutes": invalid}).status_code, 422)
```

**二，在 main.py 中替换 list_events 的函数签名。** 保留装饰器、凭证和读取 rows 的逻辑。

```python
def list_events(request: Request, response: Response, budget: int = Query(999, ge=0),
                minutes: int | None = Query(None, gt=0)):
```

把这个函数末尾的 return 换成下面的表达式。None 表示调用者省略了参数。

```python
return [row for row in rows if row["price"] <= budget
        and (minutes is None or row["minutes"] <= minutes)]
```

**三，在 bar 里添加控件。**

```html
<label>活动时长（不含路程）
  <select id="minutes">
    <option value="">不限</option>
    <option value="60">一小时内</option>
    <option value="90">九十分钟内</option>
  </select>
</label>
```

把 app.js 内原先读取 rows 的网络请求换成下面三行，再在首次 update 调用前添加 `$("#minutes").addEventListener("change", () => update())`。省略不限的参数，传空字符串会触发验证错误。

```js
const params = new URLSearchParams({budget: $("#budget").value})
if ($("#minutes").value) params.set("minutes", $("#minutes").value)
rows = await request("/api/events?" + params)
```

**四，在 answer 函数检索 notes 之前增加分支。**

```python
    if question == "推荐一小时内的室内活动":
        titles = [r["title"] for r in rows
                  if r["indoors"] and r["minutes"] <= 60 and r["seats"] > 0]
        return {"mode": "条件筛选", "text": "、".join(titles) or "没有符合条件的余位。"}
```

独立核验这一分支，不依赖手动点击。保存到仓库根目录运行。

```python
from tempfile import TemporaryDirectory
from pathlib import Path
from weekend import store
from weekend.assistant import answer

q = "推荐一小时内的室内活动"
with TemporaryDirectory() as folder:
    path = Path(folder) / "lab.db"
    store.prepare(path)
    assert answer(q, store.events(path, ""))["text"] == "室内速写"
    for visitor in ["甲", "乙", "丙"]:
        store.reserve(path, "draw", visitor)
    assert answer(q, store.events(path, ""))["text"] == "没有符合条件的余位。"
```

**复盘。** 页面和助手各自表达条件，用户问助手时不会自动继承页面价格偏好。这个版本只理解一种提问方式。下一次可以把公共筛选规则抽成函数，写更多中文表达的验证集。最后尝试把项目迁移成自习室预约，先说清房间与时段怎样组合成唯一的可预约资源，再开始写代码。

</details>
