---
search: false
lessonSource: docs/karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md
lessonId: ai-foundations-03
---

# 第03章　Embedding：把语义变成向量

[进入扩展教程的对应课程](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#深入精讲embedding把语义变成向量)。原理、案例与练习已在该课程中连续展开。

## 1. 学习目标与前置知识

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--1-学习目标与前置知识)。

## 2. 基础知识讲解

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--2-基础知识讲解)。

## 3. 原理讲解与推导

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--3-原理讲解与推导)。

## 4. 示例与逐步走查

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--4-示例与逐步走查)。

## 5. 练习

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--5-练习)。

## 6. 验收与自测

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--6-验收与自测)。

## 7. 面试问答与参考回答

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--7-面试问答与参考回答)。

## 8. 本章小结与参考

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--8-本章小结与参考)。

### 2.1 向量是固定长度的数字序列

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--21-向量是固定长度的数字序列)。

### 2.2 点积与余弦

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--22-点积与余弦)。

### 2.3 token 向量与句子向量不是一回事

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--23-token-向量与句子向量不是一回事)。

### 2.4 表示学习：相似来自训练目标

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--24-表示学习相似来自训练目标)。

### 2.5 维度、归一化与索引

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--25-维度归一化与索引)。

### 3.1 相似度不是事实函数

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--31-相似度不是事实函数)。

### 3.2 为什么“意思相反”也可能相似

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--32-为什么意思相反也可能相似)。

### 3.3 维度灾难与近似检索

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--33-维度灾难与近似检索)。

### 相似度里被消掉的量

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--相似度里被消掉的量)。

### 4.1 用三个文档观察相似度排序

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--41-用三个文档观察相似度排序)。

### 4.2 检索高分为何仍会答错

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--42-检索高分为何仍会答错)。

### 练习一：跟写

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--练习一跟写)。

### 练习二：改造

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--练习二改造)。

### 练习三：独立

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--练习三独立)。

### 6.1 先预测，再查看解释

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--61-先预测再查看解释)。

### 8.1 一页知识地图

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--81-一页知识地图)。

### 8.2 参考与后续学习

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai03--82-参考与后续学习)。
