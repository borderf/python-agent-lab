---
search: false
lessonSource: docs/karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md
lessonId: ai-foundations-04
---

# 第04章　Transformer：注意力怎样组合上下文

[进入扩展教程的对应课程](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#深入精讲transformer注意力怎样组合上下文)。原理、案例与练习已在该课程中连续展开。

## 1. 学习目标与前置知识

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--1-学习目标与前置知识)。

## 2. 基础知识讲解

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--2-基础知识讲解)。

## 3. 原理讲解与推导

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--3-原理讲解与推导)。

## 4. 示例与逐步走查

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--4-示例与逐步走查)。

## 5. 练习

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--5-练习)。

## 6. 验收与自测

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--6-验收与自测)。

## 7. 面试问答与参考回答

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--7-面试问答与参考回答)。

## 8. 本章小结与参考

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--8-本章小结与参考)。

### 2.1 一句话版本

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--21-一句话版本)。

### 2.2 Q/K/V 是什么

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--22-qkv-是什么)。

### 2.3 缩放点积注意力

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--23-缩放点积注意力)。

### 2.4 多头注意力

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--24-多头注意力)。

### 2.5 因果掩码

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--25-因果掩码)。

### 2.6 位置信息

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--26-位置信息)。

### 2.7 残差、归一化与前馈层

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--27-残差归一化与前馈层)。

### 2.8 输出层

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--28-输出层)。

### 3.1 复杂度

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--31-复杂度)。

### 3.2 注意力不是“解释”

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--32-注意力不是解释)。

### 3.3 为什么需要多层

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--33-为什么需要多层)。

### 注意力输出如何混合两个位置

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--注意力输出如何混合两个位置)。

### 练习一：跟写

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--练习一跟写)。

### 练习二：改造

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--练习二改造)。

### 练习三：独立

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--练习三独立)。

### 6.1 先预测，再查看解释

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--61-先预测再查看解释)。

### 8.1 一页知识地图

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--81-一页知识地图)。

### 8.2 参考与后续学习

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--82-参考与后续学习)。

#### 把因果注意力算到每个输出位置

[在主线课程阅读本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md#ai04--把因果注意力算到每个输出位置)。
