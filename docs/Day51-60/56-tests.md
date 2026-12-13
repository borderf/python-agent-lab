# 第 56 课　单元测试、接口测试与并发测试

单元测试验证一个独立函数或类，集成测试验证几个部件合作的结果。接口测试从 HTTP 请求和响应观察服务行为。这里使用真实临时数据库，把测试数据和开发环境分开。

## 怎样把一句承诺写成能检查的条件

**断言**把“如果程序是对的，此刻应该满足什么条件”写成可检查的表达式。先写清一件事在操作前后会怎样变化，才能判断应该检查哪个结果。

以“取消别人的报名不会生效”为例。要分清是哪两个人、各自做了什么、最后检查谁的记录。

| 阶段 | 这条测试具体做什么 |
| --- | --- |
| 准备 | 建一个只有一席的活动，先让 A 报名 |
| 操作 | 让从未报过名的 B 尝试取消自己的报名 |
| 断言 | A 仍显示已报名，余位仍为 0，B 再报名仍得到已满 |

准备、操作、断言这三步，也常写成 Arrange、Act、Assert。把上表的验收条件换成能运行的代码，就有了自动化测试。

**只断言“取消接口返回 200”，能不能发现程序误删了 A 的记录？**

不能。正确实现和错误实现都可能返回 200。只有重新读取 A 的记录或检查 B 能否占用该席，才会暴露这次误删。

## 读第一条自动化测试

仓库里有 `tests/test_weekend.py`。在根目录执行下面命令，使用第 47 课的解释器。discover 会从指定目录发现 test 开头的文件，-v 显示每项测试的名字。

```sh
python -m unittest discover -s tests -v
```

测试类继承 unittest.TestCase。每次执行测试方法前，setUp 创建临时目录和全新的数据库路径。addCleanup 登记清理动作，因此测试之间不会争用上一次的名额，也不会污染你浏览器使用的数据库。先找到 test_restart，它新增报名，再次初始化，检查报名还在。这个例子验证了初始化能否安全重跑。

## 看懂同时出发的八个工作线程

```python
def test_concurrent_visitors(self):
    store.prepare(self.path)
    barrier = Barrier(8, timeout=15)

    def enter(n):
        barrier.wait()
        return store.reserve(self.path, "blue", str(n))

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(enter, range(8)))
    self.assertEqual(results.count("reserved"), 1)
    self.assertEqual(results.count("full"), 7)
    blue = next(r for r in store.events(self.path, "") if r["id"] == "blue")
    self.assertEqual(blue["seats"], 0)
```

线程允许一段程序中有多个工作者。Barrier 是集合点，凑齐八个再放行。map 把 0 到 7 交给 enter，得到八个结果。没有规定谁赢，因为系统调度顺序不固定。三条断言分别关心谁成功了多少次、其他人是否明确被拒绝、真实数据有没有留下正确余位。

把 max_workers 设为 4 而集合点还在等 8 个，前四个工作者就会等到超时。因此本例让两者一致。一次通过只证明这次运行满足预期。事务边界和约束仍然需要检查。

## 从失败报告回到代码

可以临时把断言里的 7 改成 6 再运行。找到 FAIL 行，看具体方法、代码行和两边的值，恢复后重跑。若遇到 ERROR，通常说明未能正常完成测试，例如依赖缺失。先读最下面的异常类型。单跑报名文件用 `python -m unittest discover -s tests -p test_weekend.py -v`。

## 练习

把这段并发测试改成八个人报河岸观鸟。又假设八次都来自同一个人，该如何调整判断？先猜测再做，保留原测试另起一个方法。

<details>
<summary>参考解答</summary>

活动换成 bird，全部使用不同的 n，预期两次 reserved、六次 full，最终余位 0。查询记录的 id 也要改。若 enter 始终传相同的访客 `"A"`，八次都应是 reserved，最终余位 1。返回八次成功只能说明八次调用都达成了同一目标，所以最后核对数据库很重要。

</details>
