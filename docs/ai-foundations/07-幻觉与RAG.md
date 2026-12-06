---
search: false
lessonSource: docs/karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md
lessonId: ai-foundations-07
---

# 第07章　幻觉、RAG 与微调：知识放在哪里

[进入扩展教程的对应课程](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#深入精讲幻觉rag-与微调知识放在哪里)。原理、案例与练习已在该课程中连续展开。

## 1. 学习目标与前置知识

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--1-学习目标与前置知识)。

## 2. 基础知识讲解

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--2-基础知识讲解)。

## 3. 原理讲解与推导

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--3-原理讲解与推导)。

## 4. 示例与逐步走查

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--4-示例与逐步走查)。

## 5. 练习

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--5-练习)。

## 6. 验收与自测

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--6-验收与自测)。

## 7. 面试问答与参考回答

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--7-面试问答与参考回答)。

## 8. 本章小结与参考

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--8-本章小结与参考)。

### 2.1 幻觉不是单一原因

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--21-幻觉不是单一原因)。

### 2.2 参数记忆 vs 非参数记忆

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--22-参数记忆-vs-非参数记忆)。

### 2.3 RAG 的五个阶段

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--23-rag-的五个阶段)。

### 2.4 提示注入

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--24-提示注入)。

### 2.5 RAG、微调、提示怎么选

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--25-rag微调提示怎么选)。

### 3.1 为什么“有引用”也可能不可信

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--31-为什么有引用也可能不可信)。

### 3.2 检索失败与生成失败怎么分

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--32-检索失败与生成失败怎么分)。

### 3.3 长上下文与 RAG

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--33-长上下文与-rag)。

### 怎样用一段标准原文分开两种失败

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--怎样用一段标准原文分开两种失败)。

### 4.1 固定证据后的支持检查

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--41-固定证据后的支持检查)。

### 4.2 从召回失败走到生成失败

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--42-从召回失败走到生成失败)。

### 练习一：跟写

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--练习一跟写)。

### 练习二：改造

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--练习二改造)。

### 练习三：独立

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--练习三独立)。

### 6.1 先预测，再查看解释

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--61-先预测再查看解释)。

### 8.1 一页知识地图

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--81-一页知识地图)。

### 8.2 参考与后续学习

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md#ai07--82-参考与后续学习)。
