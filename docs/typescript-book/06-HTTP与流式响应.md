---
search: false
lessonSource: docs/karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md
lessonId: typescript-book-06
---

# 第06章　HTTP、SSE 与流式 AI 响应

[进入扩展教程的对应课程](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#深入精讲httpsse-与流式-ai-响应)。原理、案例与练习已在该课程中连续展开。

## 1. 学习目标与前置知识

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--1-学习目标与前置知识)。

## 2. 基础知识讲解

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--2-基础知识讲解)。

## 3. 原理讲解与推导

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--3-原理讲解与推导)。

## 4. 示例与逐步走查

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--4-示例与逐步走查)。

## 5. 练习

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--5-练习)。

## 6. 验收与自测

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--6-验收与自测)。

## 7. 面试问答与参考回答

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--7-面试问答与参考回答)。

## 8. 本章小结与参考

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--8-本章小结与参考)。

### 2.1 HTTP 响应不是“有 body 就成功”

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--21-http-响应不是有-body-就成功)。

### 2.2 SSE 的线格式

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--22-sse-的线格式)。

### 2.3 字节、行与事件分开处理

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--23-字节行与事件分开处理)。

### 2.4 线格式通过后，再校验业务事件

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--24-线格式通过后再校验业务事件)。

### 2.5 供应商流式不是应用事件

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--25-供应商流式不是应用事件)。

### 2.6 半行、空行与 EOF 的处理对照

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--26-半行空行与-eof-的处理对照)。

### 2.7 三种响应读取形式对照

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--27-三种响应读取形式对照)。

### 3.1 流式响应的失败边界

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--31-流式响应的失败边界)。

### 3.2 背压与渲染

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--32-背压与渲染)。

### 3.3 类型边界

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--33-类型边界)。

### 一次网络读取能对应几个文本事件

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--一次网络读取能对应几个文本事件)。

### 练习一：跟写

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--练习一跟写)。

### 练习二：改造

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--练习二改造)。

### 练习三：独立

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--练习三独立)。

### 6.1 先预测，再查看解释

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--61-先预测再查看解释)。

### 8.1 一页知识地图

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--81-一页知识地图)。

### 8.2 参考与后续学习

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--82-参考与后续学习)。

#### 先看一次正常流，再改变结束条件

[在主线课程阅读本节](../karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#ts06--先看一次正常流再改变结束条件)。
