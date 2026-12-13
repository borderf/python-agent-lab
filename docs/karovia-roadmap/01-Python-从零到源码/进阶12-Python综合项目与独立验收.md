---
courseOwned: true
---

# 综合实作 · 文件报告

<!-- course-reading -->

### 做一份重复运行也算得准的订单报告

现在做一次完整练习。文件里有三行，A 重复了一次，B 还没付款。你觉得“读了几行”“有几笔订单”和“收到多少钱”会分别得到什么？先写下答案，再将下面三行保存为 `orders.jsonl`。每行是一个独立的 JSON 对象。

```json
{"id":"A","user":"li","amount_cents":6000,"status":"paid"}
{"id":"A","user":"li","amount_cents":6000,"status":"paid"}
{"id":"B","user":"wu","amount_cents":4000,"status":"pending"}
```

下面先假设每行字段都齐全。`json.loads` 把一行文字读成字典。`seen` 按编号保存每张订单，最后只加状态为 `paid` 的金额。金额用整数分表示。

```python
def build_report(rows):
    seen = {}
    count = 0
    for row in rows:
        count += 1
        key = row["id"]
        if key in seen and seen[key] != row:
            raise ValueError(key)
        seen[key] = row
    paid = sum(r["amount_cents"] for r in seen.values()
               if r["status"] == "paid")
    return dict(input_count=count, order_count=len(seen), paid_amount_cents=paid)

import json
with open("orders.jsonl", encoding="utf-8") as f:
    print(build_report(json.loads(line) for line in f))
```

结果依次为 3、2、6000。行数在去重前统计，订单数在去重后统计，金额还要筛选已付。顺序换了，就可能把重复付款算两遍。

把脚本做成命令行工具时，在入口逐行解析、清理 ID、校验字段并保留行号。算完再写同目录临时文件，成功后替换旧报告。下方完整项目给出参数、安装和失败处理。

### 把三种情况写成自动检查

把下面的代码放到 `build_report` 定义之后，在同一个文件中运行。这里直接传列表，就能单独检查计算部分。

```python
item = {"id": "A", "user": "li", "amount_cents": 6000, "status": "paid"}
assert build_report([])["order_count"] == 0
assert build_report([item, item])["paid_amount_cents"] == 6000

changed = item.copy()
changed["amount_cents"] = 6100
try:
    build_report([item, changed])
except ValueError as error:
    print("内容冲突", error)
else:
    raise AssertionError("漏掉了冲突")
```

前两条检查通过时不打印内容。第三次应看到“内容冲突 A”。这里的 `else` 属于 `try`，只有没有抛出异常时才执行。若删掉冲突判断，测试就会主动报错。

为什么要先 `copy`？若写成 `changed = item`，两个名字指向同一个字典，改了第二份也会改掉第一份。程序收到两行一模一样的记录，这样就测不到冲突了。

**试一试**　第二行金额改成 6100，旧报告应该显示什么？

<details class="course-answer">
<summary>核对思路</summary>

旧报告保持原样，新命令以非零状态结束并说明 A 有冲突。金额冲突与合法的空批次含义不同，不能都输出三个零。

</details>

<details class="course-practice">
<summary>配套练习</summary>

第一次做项目时，可以先只写 [week01_orders.py](../../../practice/python_ai_course/week01_orders.py) 中的 `total_amount_cents`。保持已有的函数签名。`status` 是 `None` 就加全部，否则只加匹配的状态。空列表返回 0。检查方法见[整数分练习](../../../practice/python_ai_course/练习说明.md#从旧订单迁移到整数分)。

</details>

**阶段验收**　保留一份成功报告，依次加入重复行、冲突行和半截 JSON。第一次结果不变，后两次应报错且旧文件逐字节不变。用自己的实现测试，不要只运行参考程序。
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 完整讲解与更多例子</summary>

[基础知识讲解](#2-基础知识讲解) · [原理讲解与推导](#3-原理讲解与推导) · [示例与逐步走查](#4-示例与逐步走查) · [动手练习](#5-动手练习) · [面试问答与迁移](#7-面试问答与迁移)

<!-- course-material -->

## 1. 学习目标与前置知识

这是项目实战的起点。先给订单报告写出正常、空列表和冲突三个用例，再独立实现 [4.1 统一业务函数](#41-写统一业务函数)和 [4.2 文件入口与安装](#42-接文件入口并声明安装信息)。需要追查去重、报告写入或取消行为时，分别回读[第 3 章](W02-数据结构.md#深入精讲一批记录容器查找与聚合)、[第 7 章](W06-迭代器与生成器.md#深入精讲从模块到可运行报告)和[第 11 章](W07-并发与异步.md#深入精讲异步线程进程与性能边界)。
**任务卡**
- 接收：订单 JSONL 和报告规则。可带入已有的校验、CLI 和查询代码，也可用本章固定输入从头实现。
- 只新增：`order-service/` 项目骨架、统一 `build_report`、`order-report` 入口与可编辑安装。
- 交付：源码、固定 JSONL、测试、安装命令和一次正常/失败运行记录。
- 验收：在独立虚拟环境可编辑安装；CLI 正常退出并生成报告，冲突或坏行非零退出且保留旧报告。
**本章从这里开始：** 单文件示例都能运行，但换一个入口或输入就可能重复计金额、覆盖旧报告。现在用一条固定数据流把它们组合起来，并让另一个人按命令复现。
## 2. 基础知识讲解
### 2.1 先固定订单契约

[对应原理 3.1 规范化改变了哪两个订单算同一笔](#31-规范化改变了哪两个订单算同一笔)


每条订单只有 `id/user/amount_cents/status` 四个字段。`id/user` 去两端空白后必须非空；金额是非负整数且拒绝 `bool`；状态为 `paid/pending/cancelled`。同 ID 完全重复保留首条，同 ID 内容冲突则整批失败。

报告固定为 `input_count/order_count/paid_amount_cents`。空输入返回三个 0；字段错误保留行号或字段名；冲突不能伪装成空报告。
#### 案例推进：先规范化，再去重，最后汇总
```python
# study-example: S12A
def normalize(raw):
    result = []
    for row in raw:
        clean = dict(row)
        clean["id"] = row["id"].strip()
        if not clean["id"] or type(row["amount_cents"]) is not int or row["amount_cents"] < 0:
            raise ValueError("非法订单")
        result.append(clean)
    return result
def unique(rows):
    by_id = {}
    for row in rows:
        if row["id"] in by_id and by_id[row["id"]] != row:
            raise ValueError("订单冲突")
        by_id.setdefault(row["id"], row)
    return list(by_id.values())
raw = [{"id": " A ", "amount_cents": 1990, "status": "paid"},
       {"id": "A", "amount_cents": 1990, "status": "paid"}]
rows = unique(normalize(raw))
assert len(rows) == 1 and sum(row["amount_cents"] for row in rows) == 1990
assert raw[0]["id"] == " A "
print({"rows": len(rows), "paid_amount_cents": sum(row["amount_cents"] for row in rows),
       "input_unchanged": raw[0]["id"] == " A "})
```

这是最小数据流探针，完整项目还要检查字段集合、用户、状态和错误位置。先统计再去重会把 1990 错算成 3980。同一示例最后打印的汇总结果为：

```text
{'rows': 1, 'paid_amount_cents': 1990, 'input_unchanged': True}
```

其中 `input_unchanged` 检查规范化没有回写调用方的原始字典；报告只消费去重后的行，所以金额不会随重复输入翻倍。

### 2.2 入口、业务和输出各负一项责任

[对应原理 3.2 纯计算与输出提交之间要留哪道边界](#32-纯计算与输出提交之间要留哪道边界)


CLI 解析参数和文件，业务函数校验、去重、汇总，输出函数负责编码与原子替换。异步查询只返回原始订单，不自己计算金额。这样文件、查询和后面的 HTTP 入口可以复用同一规则。

资源责任也要明确：输入文件由 `with` 关闭；输出先写同目录临时文件，全部成功后再替换目标；失败时删除本次临时文件并保留旧报告。
临时替换保证的是单机文件在一次成功发布时的完整性，不保证文件与数据库同时提交。若后续引入数据库，需要额外定义恢复与对账，不能沿用“换文件”作为分布式事务。

下面模拟“消费完全部输入后才写临时文件”。第二行故意失败，因此替换与临时文件清理都不应发生，旧报告保持不变。

```python
import json
from pathlib import Path
from tempfile import TemporaryDirectory

def render(rows):
    return json.dumps({"count": sum(1 for _ in rows)}, ensure_ascii=False)

def broken_rows():
    yield {"id": "A"}
    raise ValueError("第2行坏JSON")

with TemporaryDirectory() as directory:
    target = Path(directory) / "report.json"
    temporary = target.with_suffix(".tmp")
    target.write_text('{"count": 1}', encoding="utf-8")
    try:
        try:
            payload = render(broken_rows())
        except ValueError as exc:
            error = str(exc)
        else:
            temporary.write_text(payload, encoding="utf-8")
            temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    print(target.read_text(encoding="utf-8"), error, list(Path(directory).glob("*.tmp")))
```

预期输出为 `{"count": 1} 第2行坏JSON []`。执行时先遍历生成器，异常发生在写临时文件之前；`finally` 仍检查并删除本次临时路径。如果异常发生在写入后、替换前，旧目标同样保留；`replace` 成功后目标才成为新报告。这个局部原子性不覆盖数据库或外部 HTTP。

### 2.3 可编辑安装与 wheel 是两种验收

[对应原理 3.3 可编辑安装为何掩盖打包缺口](#33-可编辑安装为何掩盖打包缺口)


本章使用 `pip/uv` 的可编辑安装，让新虚拟环境能找到 `order-report` 入口；它仍指向当前源码，适合开发。wheel 是独立安装产物，第13章再构建并放到非源码目录验证。两种证据不能互相替代。

| 安装方式 | 可观察数据流 | 预期结果 | 不能证明 |
| --- | --- | --- | --- |
| 可编辑安装 | 项目外空目录 → `order-report` → 当前 `src` 源码 | 入口退出 0，报告金额 1990 | wheel 是否包含全部文件 |
| wheel 安装 | `dist/*.whl` → 新环境 site-packages → 非源码目录入口 | 同一输入得到同一报告 | 真实外部服务或所有平台 |
| 当前目录直接运行 | shell 当前目录 → 偶然可导入的包 | 可能成功 | 安装元数据与入口是否正确 |

因此本章验收命令必须切到项目外空目录，并记录解释器与入口的绝对路径；第13章再切换为 wheel 数据流。

### 2.4 用需求—验收矩阵组织四类证据

[对应原理 3.4 验收矩阵如何证明规则覆盖](#34-验收矩阵如何证明规则覆盖)


先让每条需求都有可观察的验收条件，再选测试和命令；不要从“已经写了哪些测试”反推需求覆盖。

| 需求或契约 | 正常证据 | 边界证据 | 失败证据 | 副作用证据 |
| --- | --- | --- | --- | --- |
| 订单报告 | A 的 paid 金额为 1990 | 空文件、完全重复、两端空白 | 坏 JSON、同 ID 冲突非零退出 | 输入不变，旧报告不被失败覆盖 |
| CLI 与安装 | 项目外目录能发现入口并退出 0 | 绝对路径、空白行、省略可选参数仍成功 | 缺输入、非法参数有明确错误 | 仅目标报告变化，临时文件被清理 |
| 异步查询接入 | 多用户结果保持输入顺序 | 空列表、重复用户、达到并发上限 | 超时或下游失败可区分 | 无遗留任务，失败不产生半份报告 |

“正常”证明主路径，“边界”证明输入极限，“失败”证明错误语义，“副作用”证明文件、网络、数据库或任务没有越权。四类证据互相不能替代：退出码为 0 不代表没有多写文件，业务断言通过也不代表安装入口可用。

变更先映射到契约，再决定测试范围：改字段规则要同步规范化、冲突判断、固定数据和全链测试；改 CLI 参数要覆盖解析与集成；改打包入口要在干净环境重新安装。未被触及的公共契约仍跑回归，不能只重跑离改动最近的一个函数。

独立实现先用矩阵和失败样例约束行为，再对照参考代码解释差异；照抄参考不算独立完成。行为相同可以保留不同实现，参考暴露遗漏时则修改实现或测试并记录理由，而不是为了对齐而删除反例。

安装验收至少从项目外的空工作目录执行入口。可编辑安装仍使用源码，不能据此证明 wheel 自包含；第13章用 `dist` 产物重复验收。输入、输出和解释器均用绝对路径，避免验证的是当前目录恰好提供的导入或文件。

用四笔输入核对职责最省力：A 已支付 1990 分、B 待支付 1000 分、再重复 A，最后一行改为同 ID 不同金额。前三笔应该得到两张有效订单和 1990 分，第 4 笔则要让整次命令失败。分别记录 CLI 退出码、旧报告内容和业务错误行，方便定位组合失败。

## 3. 原理讲解与推导
按第 2 节的顺序解释每个知识点。可以读完一个基础小节，顺着小节下方的链接来这里推导，再返回下一项。

### 3.1 规范化改变了哪两个订单算同一笔

A 与两端带空白的 A 先清理后会得到同一键。若先去重，两者各占一个位置，清理后可能把同笔计两次。先校验与规范化，再检查内容重放或冲突，最后汇总。

给两个同 ID 的坏样本，一个仅空白不同，一个金额不同。前者可合并，后者中止整批。这个对照能验证规范化与冲突判断的顺序。

用两条完全相同的订单检验解读顺序。输出先汇总为 3980，先去重再汇总为 1990。这里只演示重放，应在真实订单中额外检查同 ID 但内容不同的记录。

```python
# theory-example: P12A
rows = [
    {"id": "A", "amount_cents": 1990, "status": "paid"},
    {"id": "A", "amount_cents": 1990, "status": "paid"},
]

def total(items):
    return sum(row["amount_cents"] for row in items if row["status"] == "paid")

def unique(items):
    return list({row["id"]: row for row in items}.values())

print("sum-first", total(rows))
print("unique-first", total(unique(rows)))
```

[回看 2.1 先固定订单契约](#21-先固定订单契约) · [继续 2.2 入口、业务和输出各负一项责任](#22-入口业务和输出各负一项责任)

### 3.2 纯计算与输出提交之间要留哪道边界

完整原理与实验已合并到[统一课程的对应位置](W03-函数与模块.md#深入推导-python-12-32)。

<!-- theory-source: docs/karovia-roadmap/01-Python-从零到源码/W03-函数与模块.md#python-12-32 -->

[回看 2.2 入口、业务和输出各负一项责任](#22-入口业务和输出各负一项责任) · [继续 2.3 可编辑安装与 wheel 是两种验收](#23-可编辑安装与-wheel-是两种验收)

### 3.3 可编辑安装为何掩盖打包缺口

完整原理与实验已合并到[统一课程的对应位置](W09-工程化与发布.md#深入推导-python-12-33)。

<!-- theory-source: docs/karovia-roadmap/01-Python-从零到源码/W09-工程化与发布.md#python-12-33 -->

[回看 2.3 可编辑安装与 wheel 是两种验收](#23-可编辑安装与-wheel-是两种验收) · [继续 2.4 用需求—验收矩阵组织四类证据](#24-用需求验收矩阵组织四类证据)

### 3.4 验收矩阵如何证明规则覆盖

把「支付才计费」对应到 paid+pending，把「错误不覆盖旧报告」对应到预置旧文件再送坏末行，把「可安装」对应到新环境。三条各自给出能让同一规则失效的最小变化。

若矩阵只有成功、失败两行，可能在某一行同时触发三种错误，无法定位首错。每条先固定其他条件，再改变一项。

[回看 2.4 用需求—验收矩阵组织四类证据](#24-用需求验收矩阵组织四类证据) · [第 4 节综合走查](#4-示例与逐步走查)

## 4. 示例与逐步走查
### 4.1 写统一业务函数
#### 案例推进：从原始行生成报告

把下面保存为 `src/order_service/core.py`。它接收可迭代的原始字典，因此文件加载器和异步查询都能接入。
```python
# book-example: B12
FIELDS = {"id", "user", "amount_cents", "status"}
STATUSES = {"paid", "pending", "cancelled"}
class OrderConflict(ValueError):
    pass
def normalize(row):
    if not isinstance(row, dict) or set(row) != FIELDS:
        raise ValueError("订单字段必须恰好是 id/user/amount_cents/status")
    for field in ("id", "user"):
        if not isinstance(row[field], str) or not row[field].strip():
            raise ValueError(f"{field} 必须是非空文本")
    if type(row["amount_cents"]) is not int or row["amount_cents"] < 0:
        raise ValueError("amount_cents 必须是非负整数分")
    if not isinstance(row["status"], str) or row["status"] not in STATUSES:
        raise ValueError("非法订单状态")
    return {"id": row["id"].strip(), "user": row["user"].strip(),
            "amount_cents": row["amount_cents"], "status": row["status"]}
def build_report(raw_rows):
    by_id, input_count = {}, 0
    for line_number, raw in enumerate(raw_rows, 1):
        input_count += 1
        try:
            row = normalize(raw)
        except ValueError as exc:
            raise ValueError(f"第{line_number}条: {exc}") from exc
        if row["id"] in by_id and by_id[row["id"]] != row:
            raise OrderConflict(f"第{line_number}条: 订单冲突:{row['id']}")
        by_id.setdefault(row["id"], row)
    return {"input_count": input_count, "order_count": len(by_id),
            "paid_amount_cents": sum(row["amount_cents"] for row in by_id.values()
                                     if row["status"] == "paid")}
```

以固定三条输入（A/Alice/1990/paid、B/Bob/1000/pending、A 的完全重复行）调用 `build_report`，预期返回 `{'input_count': 3, 'order_count': 2, 'paid_amount_cents': 1990}`。执行过程先逐行规范化并累计输入数，再按 ID 保留首条，最后只汇总 `paid` 金额；若第三条 A 的金额改成 1991，应在去重冲突检查处抛出 `OrderConflict`，不会生成部分报告。

### 4.2 接文件入口并声明安装信息
#### 案例推进：失败时保留旧报告

保存为 `src/order_service/cli.py`；空 JSONL 行跳过，坏行带行号报错。
```python
import argparse
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from .core import build_report
def load_orders(path):
    with open(path, encoding="utf-8") as stream:
        for line_number, text in enumerate(stream, 1):
            if not text.strip():
                continue
            try:
                yield json.loads(text)
            except json.JSONDecodeError as exc:
                raise ValueError(f"第{line_number}行不是合法JSON") from exc
def main(argv=None):
    parser = argparse.ArgumentParser(description="生成订单报告")
    parser.add_argument("input")
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    try:
        result = build_report(load_orders(args.input))
        payload = json.dumps(result, ensure_ascii=False)
        target = Path(args.output)
        temporary = None
        try:
            with NamedTemporaryFile("w", encoding="utf-8", dir=target.parent,
                                    prefix=f".{target.name}.", suffix=".tmp", delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(payload)
            temporary.replace(target)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    except (OSError, ValueError) as exc:
        print(f"失败:{exc}", file=sys.stderr)
        return 1
    print(payload)
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
```

项目骨架与 `pyproject.toml` 如下；`src/order_service/__init__.py` 留空即可。
```toml
[build-system]
requires = ["uv_build>=0.12.17,<0.13.0"]
build-backend = "uv_build"

[project]
name = "order-service"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = []

[project.scripts]
order-report = "order_service.cli:main"

[dependency-groups]
dev = ["pytest>=9.1.1"]
```
### 4.3 用固定数据完成安装验收
#### 案例推进：先正常，再把最后一条改成冲突

`data/orders.jsonl` 放三条记录：A/Alice/1990/paid、B/Bob/1000/pending、与 A 完全相同的一条。先在项目根确定绝对路径，再切到项目外新建的空目录执行；输入、输出和解释器都不依赖当前源码目录。

```powershell
$project = (Resolve-Path ".").Path
$work = Join-Path $env:TEMP ("order-report-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory $work | Out-Null
uv venv "$work/.venv"
uv pip install --python "$work/.venv/Scripts/python.exe" -e $project
Push-Location $work
try {
    & "$work/.venv/Scripts/order-report.exe" (Join-Path $project "data/orders.jsonl") --output (Join-Path $work "report.json")
} finally {
    Pop-Location
}
```

正常报告应为 `{"input_count": 3, "order_count": 2, "paid_amount_cents": 1990}`。把第三条 A 的金额改为 1991，再运行同一命令：应非零退出，stderr 含冲突，`report.json` 仍是上一次成功内容。这里验证的是可编辑安装，不是 wheel 内容完整性。
空文件应得到三个 0；空白行不计入 `input_count`，但合法 JSON 的每一行都计入。损坏末行发生在报告计算和替换之前，因此旧报告与输入文件都不会被本次失败改写。
### 4.4 选读：模式匹配与海象表达式

订单项目不需要这两种语法。理解 `match` 后，可以用它重写按类型分支的入口；下面保留原 `S04G` 实验，它不改变前面的数据流。

```python
# study-example: S04G
payload = {"type": "query", "limit": 3}
match payload:
    case {"type": "query", "limit": limit} if type(limit) is int and limit > 0:
        action = "查询"
    case _:
        action = "拒绝"
assert action == "查询"
raw = " Alice "
if (name := raw.strip()):
    assert name == "Alice"
```

## 5. 动手练习
### 本章累计任务：独立交付订单程序

用固定 JSONL 验收完整链路，将原始订单统一交给 `build_report`。测试空输入、完全重复、同 ID 冲突和损坏末行。完成可编辑安装后记录正常与失败命令、退出码和报告内容。已有第 11 章异步查询时，再把它返回的原始订单交给同一个函数，核对结果与文件入口一致。HTTP 和数据库在后续章节接入。
## 6. 验收与自测
**验收产物：** 新虚拟环境中的 `order-report` 入口，以及正常/冲突两次运行记录；冲突运行不得改写旧 `report.json`。
### 6.1 先预测，再查看参考推导

为什么单元测试都通过，仍要跑一次“文件→校验→去重→汇总→替换输出”的完整链路？

<details>
<summary>完成预测后查看解释</summary>

组合错误常发生在契约衔接处，例如单位不一致、先统计后去重或失败后覆盖输出。完整链路用固定数据检查这些前后条件，也能发现入口和资源管理问题。

</details>

### 6.2 用操作、预期结果与证据验收

| 操作 | 预期结果 | 证据 |
| --- | --- | --- |
| 在项目外空目录可编辑安装并运行固定输入 | 退出 0，报告为 3/2/1990 | 安装命令、入口绝对路径与 stdout |
| 把第三条 A 改成冲突金额，再制造坏 JSON 行 | 非零退出，stderr 指向冲突或行号 | 两次命令与退出码 |
| 比较失败前后的目标、输入和临时文件 | 旧报告与输入不变，无本次 `.tmp` 残留 | 文件清单与内容哈希 |

## 7. 面试问答与迁移
**问：怎样说明项目不是只会跑示例？**
答：换一份未见输入，从安装入口运行到报告，再制造冲突和坏行；解释首次失败位置、退出码和旧报告为何保留。证据要覆盖正常与失败路径。
**问：为什么本章不用 wheel 验收？**
答：可编辑安装验证入口、依赖声明和开发环境能否找到项目；wheel 还要验证打包内容与源码解耦。第13章在干净环境完成后者，避免两种失败混在一起。
## 8. 本章小结与参考

- 统一契约：严格字段、规范化、去重、整数分汇总。
- 统一数据流：所有入口把原始订单交给同一个 `build_report`。
- 明确资源责任：失败不覆盖旧报告，临时文件必须清理。
- 本章交付可编辑安装的订单项目，第13章增加可复现环境与 wheel。

参考：[Python 打包](https://packaging.python.org/en/latest/tutorials/packaging-projects/)、[uv 项目](https://docs.astral.sh/uv/guides/projects/)。

[上一章](W07-并发与异步.md#深入精讲异步线程进程与性能边界) · [下一章](../05-后端开发-FastAPI-Node/进阶13-环境、分层、配置与工程交付.md)

</details>
