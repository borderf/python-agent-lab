# 25　让八个人同时争最后一个名额

两台设备试一次能发现问题，却很难在每次改代码后重现同样的时机。今天把三个层面的验收写下来。纯规则可以给定输入直接断言，数据库要观察真实记录，HTTP 还要检查身份和状态码。

## 读第一条自动化测试

仓库里有 `tests/test_weekend.py`。在根目录执行下面命令，使用第 17 课的解释器。discover 会从指定目录发现 test 开头的文件，-v 显示每项测试的名字。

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
<summary>做完再看参考解法</summary>

活动换成 bird，全部使用不同的 n，预期两次 reserved、六次 full，最终余位 0。查询记录的 id 也要改。若 enter 始终传相同的访客 `"A"`，八次都应是 reserved，最终余位 1。返回八次成功只能说明八次调用都达成了同一目标，所以最后核对数据库很重要。

</details>
