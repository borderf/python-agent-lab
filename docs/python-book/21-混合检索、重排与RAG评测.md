---
search: false
lessonSource: docs/karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md
---

# 第21章　混合检索、重排与 RAG 评测

[进入扩展教程的对应课程](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md)。原理、案例与练习已在该课程中连续展开。

## 1. 学习目标与前置知识

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#1-学习目标与前置知识)。

## 2. 基础知识讲解

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#2-基础知识讲解)。

## 3. 原理讲解与推导

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#3-原理讲解与推导)。

## 4. 示例与逐步走查

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#4-示例与逐步走查)。

## 5. 动手练习

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#5-动手练习)。

## 6. 验收与自测

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#6-验收与自测)。

## 7. 面试问答与迁移

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#7-面试问答与迁移)。

## 8. 本章小结与参考

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#8-本章小结与参考)。

### 2.1 先为不同信号建立基线

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#21-先为不同信号建立基线)。

### 2.2 RRF只整合排名

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#22-rrf只整合排名)。

### 2.3 先定义答案与指标分母

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#23-先定义答案与指标分母)。

### 2.4 重排只处理已有候选

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#24-重排只处理已有候选)。

### 2.5 用一张运行单验收融合与评测

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#25-用一张运行单验收融合与评测)。

### 3.1 为什么要保留两路原始结果

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#31-为什么要保留两路原始结果)。

### 3.2 倒数排名怎样把不同尺度放在一起

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#32-倒数排名怎样把不同尺度放在一起)。

### 3.3 指标怎样从每题标准答案得出

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#33-指标怎样从每题标准答案得出)。

### 3.4 重排为什么只能在已召回的集合里改名次

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#34-重排为什么只能在已召回的集合里改名次)。

### 3.5 运行单怎样控制多变量归因

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#35-运行单怎样控制多变量归因)。

### 4.1 同一查询：先融合，再逐题评测

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#41-同一查询先融合再逐题评测)。

### 4.2 同一查询：判断收益来自哪一步

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#42-同一查询判断收益来自哪一步)。

### 把手算向量换成真实 embedding

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#把手算向量换成真实-embedding)。

### 本章累计任务：按题定位检索失败

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#本章累计任务按题定位检索失败)。

#### 案例推进：同一问题先看两路遗漏

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#案例推进同一问题先看两路遗漏)。

#### 案例推进：手算一次融合

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#案例推进手算一次融合)。

#### 案例推进：用分母理解指标

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#案例推进用分母理解指标)。

#### 案例推进：把错误归到首个分叉

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md#案例推进把错误归到首个分叉)。
