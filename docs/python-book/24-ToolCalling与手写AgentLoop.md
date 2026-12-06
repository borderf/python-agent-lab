---
search: false
lessonSource: docs/karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md
---

# 第24章　Tool Calling 与手写 Agent Loop

[进入扩展教程的对应课程](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md)。原理、案例与练习已在该课程中连续展开。

## 1. 学习目标与前置知识

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#1-学习目标与前置知识)。

## 2. 基础知识讲解

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#2-基础知识讲解)。

## 3. 原理讲解与推导

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)。

## 4. 示例与逐步走查

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#4-示例与逐步走查)。

## 5. 动手练习

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#5-动手练习)。

## 6. 验收与自测

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#6-验收与自测)。

## 7. 面试问答与迁移

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#7-面试问答与迁移)。

## 8. 本章小结与参考

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#8-本章小结与参考)。

### 2.1 工具请求还不是业务执行

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#21-工具请求还不是业务执行)。

### 2.2 一轮循环必须回填真实观察

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#22-一轮循环必须回填真实观察)。

### 2.3 循环需要多种预算

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#23-循环需要多种预算)。

### 2.4 轨迹证明实际发生了什么

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#24-轨迹证明实际发生了什么)。

### 2.5 用事件序列判断循环是否真正闭环

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#25-用事件序列判断循环是否真正闭环)。

### 3.1 工具建议怎样通过三道执行检查

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#31-工具建议怎样通过三道执行检查)。

### 3.2 观察为什么必须与原调用配对

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#32-观察为什么必须与原调用配对)。

### 3.3 预算超出时该结束在哪一层

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#33-预算超出时该结束在哪一层)。

### 3.4 轨迹怎样证明某个动作真的被执行

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#34-轨迹怎样证明某个动作真的被执行)。

### 3.5 怎样从事件序列发现循环没闭合

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#35-怎样从事件序列发现循环没闭合)。

### 4.1 同一采购请求：先提出，再执行

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#41-同一采购请求先提出再执行)。

### 4.2 从零 12 步写出可验收的工具循环

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#42-从零-12-步写出可验收的工具循环)。

### 4.3 流式工具参数：增量装配，闭合才执行

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#43-流式工具参数增量装配闭合才执行)。

### 本章累计任务：看见同一采购请求的真实工具执行

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#本章累计任务看见同一采购请求的真实工具执行)。

#### 案例推进：先固定采购请求的工具契约

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#案例推进先固定采购请求的工具契约)。

#### 案例推进：用乱序结果检查对应关系

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#案例推进用乱序结果检查对应关系)。

#### 案例推进：停止与完成证据同样重要

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#案例推进停止与完成证据同样重要)。

#### 案例推进：把P200的两次模型请求排成消息流

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#案例推进把p200的两次模型请求排成消息流)。
