---
search: false
lessonSource: docs/karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md
lessonId: typescript-book-14
---

# 第14章　AI SDK、工具调用与 MCP

[进入扩展教程的对应课程](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#深入精讲ai-sdk工具调用与-mcp)。原理、案例与练习已在该课程中连续展开。

## 1. 学习目标与前置知识

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--1-学习目标与前置知识)。

## 2. 基础知识讲解

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--2-基础知识讲解)。

## 3. 原理讲解与推导

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--3-原理讲解与推导)。

## 4. 示例与逐步走查

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--4-示例与逐步走查)。

## 5. 练习

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--5-练习)。

## 6. 验收与自测

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--6-验收与自测)。

## 7. 面试问答与参考回答

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--7-面试问答与参考回答)。

## 8. 本章小结与参考

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--8-本章小结与参考)。

### 2.1 先抽象模型边界，再选 SDK

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--21-先抽象模型边界再选-sdk)。

### 2.2 工具描述不是权限

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--22-工具描述不是权限)。

### 2.3 工具参数必须重新校验

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--23-工具参数必须重新校验)。

### 2.4 工具执行：允许列表 + 租户 + 幂等

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--24-工具执行允许列表--租户--幂等)。

### 2.5 流式工具事件

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--25-流式工具事件)。

### 2.6 MCP：跨进程工具协议

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--26-mcp跨进程工具协议)。

### 2.7 结构化输出

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--27-结构化输出)。

### 2.8 最小工具序列：输入、判断与输出

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--28-最小工具序列输入判断与输出)。

### 2.9 工具错误与HTTP错误不要混用

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--29-工具错误与http错误不要混用)。

### 2.10 SDK、自建适配器与MCP的对照

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--210-sdk自建适配器与mcp的对照)。

### 3.1 模型是建议者，服务端是决策者

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--31-模型是建议者服务端是决策者)。

### 3.2 工具调用的状态机

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--32-工具调用的状态机)。

### 3.3 成本与重试

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--33-成本与重试)。

### 3.4 callId、proposalId与动作键不是一回事

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--34-callidproposalid与动作键不是一回事)。

### 一次模型响应结束意味着什么

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--一次模型响应结束意味着什么)。

### 4.1 当前Ollama映射实际走到哪里

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--41-当前ollama映射实际走到哪里)。

### 5.1 跟写

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--51-跟写)。

### 5.2 改造

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--52-改造)。

### 5.3 独立

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--53-独立)。

### 6.1 先预测，再查看解释

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--61-先预测再查看解释)。

### 8.1 一页知识地图

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--81-一页知识地图)。

### 8.2 参考与后续学习

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md#ts14--82-参考与后续学习)。
