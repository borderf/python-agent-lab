# 第 78 课　文本表示、词频与词向量

计算机接收的是字符串。要比较两段话，可以先规定哪些片段算一个词，列出所有词，再数出每个词在各段话中出现的次数。这个方法叫**词袋模型**。为了看清计算，下面的中文已经用空格分好词。

## 从词到矩阵

```python
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

docs = ["周日 速写 速写", "周日 蓝晒", "周日 观鸟"]
count = CountVectorizer(tokenizer=str.split, token_pattern=None)
print(count.fit_transform(docs).toarray())
print(count.get_feature_names_out())
print(count.transform(["周日 雕刻"]).toarray())
```

看打印的词表确定列顺序。矩阵一行是一个文档，一列是一个词。第一行有一个 1 和一个 2。新句子中出现的“雕刻”在词表以外，对已有四列都没有贡献。把“周日 速写”和“速写 周日”交给这个模型，结果相同。要保留一点次序，可以把相邻的两个词也当特征，指定 `ngram_range=(1, 2)`。

## 同样出现一次，权重可以不同

每篇都提到“周日”，用它很难区分三篇记录。TF 表示词在本文档的频次，IDF 表示逆文档频率。用库的默认平滑公式，出现于 d 篇的词在 N 篇文档中的 IDF 为 `ln((1+N)/(1+d)) + 1`。“周日”得 1，“蓝晒”得约 1.693。两者相乘后通常再把每行缩放到单位长度。

```python
from sklearn.metrics.pairwise import cosine_similarity

tf = TfidfVectorizer(tokenizer=str.split, token_pattern=None)
matrix = tf.fit_transform(docs)
print(dict(zip(tf.get_feature_names_out(), tf.idf_.round(3).tolist())))
q = tf.transform(["周日 蓝晒"])
print(cosine_similarity(q, matrix).round(3))
```

第二项等于 1，查询与第二行的方向完全一致。真实搜索只在文档库上学习词表和权重，查询进来时用 transform。若每次都在查询上重新 fit，列的含义会改变。

## 稠密向量

“借阅”和“借书”可以表达接近的意思，以上方法却把它们放在两列。嵌入模型通过训练，把词或句子映射为一组连续数值，让相关表达有机会在向量空间里靠近。单独某一维通常很难命名。模型、训练目标和语种都会影响距离，选择前用自己的问题核对排名。

## 练习

查询只含“雕刻”时会得到什么结果？此时能把第一条当作答案吗？

<details>
<summary>参考解答</summary>

得到一个全零行。数学上零向量的余弦没有定义，这个库对它与各行的相似度都返回 0。按下标取第一名会造成误导，应提示未找到匹配或换一种检索方法。

</details>
