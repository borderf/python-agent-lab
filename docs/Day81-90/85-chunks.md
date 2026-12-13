# 第 85 课　文档切分、索引更新与检索评估

一份手册有三十页，用户只问“取消后能否再报”。整份作为一个候选会挤占上下文。每句话都单独入库又可能把“仅适用于免费活动”与后面的规定拆散。我们需要确定检索返回的基本单位，也就是**文档块**。

## 按标题与段落切分

以下是虚构的图书馆规则。每个标题下有几句话，逐段保留标题、来源、版本和句子起始位置，组合成能回到原文的编号。

```python
def chunks(source, version, title, text, size=2, overlap=1):
    if not 0 <= overlap < size:
        raise ValueError("重叠长度需要小于窗口")
    lines = [s.strip() for s in text.split("。") if s.strip()]
    for start in range(0, len(lines), size - overlap):
        key = f"{source}/{version}/{title}/{start}"
        body = "。".join(lines[start:start+size]) + "。"
        yield {"id": key, "text": title + " " + body}
        if start + size >= len(lines):
            break

page = "只限本馆读者。到期前可以续借。每本限续一次。有预约时不能续借。"
items = list(chunks("借书规则", 2, "续借", page))
for row in items:
    print(row)
```

窗口宽两句，每次向前移一句，得到三块。第 2、3 句能够同时出现，代价是同一句会存两次。第三块单独看仍缺少“本馆读者”的限制。对重要适用条件，可把它纳入每块标题，或者命中后展开相邻段落。真实文件应按结构解析，表头和数据行要保留关联。

## 更新索引

给每份文档一个稳定来源号。开始前记录内容摘要、更新时间、切分规则和嵌入模型名。内容改变时生成新版本的块，构建并检查新索引，切换查询指向后再回收旧块。更换向量模型也要重算索引。查询时先限制读者能访问的文档范围，再从这个范围里选候选。

## 排名如何比较

三次查询的首个相关结果排在第 1、3 位和未找到。只看前两条，命中率为 1/3。平均倒数排名 MRR 以第一个相关结果的排名取倒数再平均，未找到按 0 计。

```python
ranks = [1, 3, None]
hit = sum(r is not None and r <= 2 for r in ranks) / len(ranks)
mrr = sum(1 / r for r in ranks if r is not None) / len(ranks)
print(round(hit, 3), round(mrr, 3))
```

结果分别为 0.333 和 0.444。只要前两条含任意相关项就算一次命中。如需找到多段依据，还要看所有应找回的证据里实际拿到多少，即召回率。

## 练习

把 overlap 设为 0。“到期前可以续借”和“每本限续一次”能在同一块里找到吗？给出一次可比较的实验。

<details>
<summary>参考解答</summary>

不能。只得到第 1、2 句和第 3、4 句两块。固定好问题、检索器和前两条的限制，用原文句号位置标注必要证据。分别比较两种切法下前两条是否包含全部所需句子，同时记录入库总字数。用原句定位可以避免改了切法，旧块编号也随之失效。

</details>
