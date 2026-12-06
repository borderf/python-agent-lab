---
search: false
lessonSource: docs/karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md
lessonId: typescript-book-16
---

# 第16章　Playwright 与浏览器验收

[进入扩展教程的对应课程](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#深入精讲playwright-与浏览器验收)。原理、案例与练习已在该课程中连续展开。

## 1. 学习目标与前置知识

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--1-学习目标与前置知识)。

## 2. 基础知识讲解

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--2-基础知识讲解)。

## 3. 原理讲解与推导

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--3-原理讲解与推导)。

## 4. 示例与逐步走查

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--4-示例与逐步走查)。

## 5. 练习

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--5-练习)。

## 6. 验收与自测

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--6-验收与自测)。

## 7. 面试问答与参考回答

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--7-面试问答与参考回答)。

## 8. 本章小结与参考

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--8-本章小结与参考)。

### 2.1 E2E 只覆盖关键路径

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--21-e2e-只覆盖关键路径)。

### 2.2 用角色/标签定位

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--22-用角色标签定位)。

### 2.3 登录状态复用

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--23-登录状态复用)。

### 2.4 网络替身

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--24-网络替身)。

### 2.5 等待状态，不要等待时间

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--25-等待状态不要等待时间)。

### 2.6 可访问性

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--26-可访问性)。

### 2.7 CI 与稳定性

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--27-ci-与稳定性)。

### 2.8 最小配置的输入输出边界

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--28-最小配置的输入输出边界)。

### 2.9 网络替身、真实冒烟与时序测试的分工

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--29-网络替身真实冒烟与时序测试的分工)。

### 2.10 常见失败与定位顺序

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--210-常见失败与定位顺序)。

### 3.1 E2E 证明“集成后仍可用”

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--31-e2e-证明集成后仍可用)。

### 3.2 选择器即契约

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--32-选择器即契约)。

### 3.3 测试环境要可控

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--33-测试环境要可控)。

### 3.4 等待的本质是建立“条件已满足”的证据

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--34-等待的本质是建立条件已满足的证据)。

### 页面显示来源后，还缺哪条浏览器证据

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--页面显示来源后还缺哪条浏览器证据)。

### 4.1 当前宿主页哪些断言有真实落点

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--41-当前宿主页哪些断言有真实落点)。

### 5.1 跟写

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--51-跟写)。

### 5.2 改造

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--52-改造)。

### 5.3 独立

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--53-独立)。

### 6.1 先预测，再查看解释

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--61-先预测再查看解释)。

### 8.1 一页知识地图

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--81-一页知识地图)。

### 8.2 参考与后续学习

[在主线课程阅读本节](../karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md#ts16--82-参考与后续学习)。
