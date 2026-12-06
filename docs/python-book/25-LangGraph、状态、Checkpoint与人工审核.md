---
search: false
lessonSource: docs/karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md
---

# 第25章　LangGraph、状态、Checkpoint 与人工审核

[进入扩展教程的对应课程](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md)。原理、案例与练习已在该课程中连续展开。

## 1. 学习目标与前置知识

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#1-学习目标与前置知识)。

## 2. 基础知识讲解

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#2-基础知识讲解)。

## 3. 原理讲解与推导

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#3-原理讲解与推导)。

## 4. 示例与逐步走查

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#4-示例与逐步走查)。

## 5. 动手练习

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#5-动手练习)。

## 6. 验收与自测

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#6-验收与自测)。

## 7. 面试问答与迁移

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#7-面试问答与迁移)。

## 8. 本章小结与参考

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#8-本章小结与参考)。

### 2.1 State是字段与更新规则

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#21-state是字段与更新规则)。

### 2.2 Checkpoint不等于业务数据库

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#22-checkpoint不等于业务数据库)。

### 2.3 Interrupt与Resume需要版本约束

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#23-interrupt与resume需要版本约束)。

### 2.4 会话、任务与长期记忆保存不同事实

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#24-会话任务与长期记忆保存不同事实)。

### 2.5 恢复前先过五道状态门

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#25-恢复前先过五道状态门)。

### 3.1 状态字段的合并规则如何改变最终结果

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#31-状态字段的合并规则如何改变最终结果)。

### 3.2 检查点只说明图已经确认到哪里

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#32-检查点只说明图已经确认到哪里)。

### 3.3 恢复为何再次检查批准版本

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#33-恢复为何再次检查批准版本)。

### 3.4 三种存储范围为什么不能混用

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#34-三种存储范围为什么不能混用)。

### 3.5 恢复门槛怎样按先后保护效果

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#35-恢复门槛怎样按先后保护效果)。

### 4.1 同一采购请求：准备并暂停

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#41-同一采购请求准备并暂停)。

### 4.2 同一采购请求：重启、恢复与对账

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#42-同一采购请求重启恢复与对账)。

### 任务中途改变时，哪些记忆还有效

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#任务中途改变时哪些记忆还有效)。

### 本章累计任务：保存、批准、冻结与对账

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#本章累计任务保存批准冻结与对账)。

#### 案例推进：先把图还原成状态转换

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#案例推进先把图还原成状态转换)。

#### 案例推进：分别检查状态与效果

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#案例推进分别检查状态与效果)。

#### 案例推进：中断、恢复、重放分别测试

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md#案例推进中断恢复重放分别测试)。
