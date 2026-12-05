---
companionSource: docs/karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md
---

# W03-Function-Calling与Tool-Use 原理伴读

[基础课](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md) · [伴读目录](index.md)

按原课的标题和顺序展开。先用对应小节解释操作为何成立，再沿深读链接进入进阶教材。供应方接口的文档核对日期为 2026-12-05，具体可用性以实际模型与配置验证。

## 0. 为什么 LLM 必须会用工具

**工具增加的是哪种能力**

模型本身不能凭一段生成文字读数据库。程序暴露受控查询和计算，再把实际结果送回模型，才能获得当前事实。先用固定计算或只读查询验证，检查可调用范围和费用。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#0-为什么-llm-必须会用工具) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 1. 类比：让一位顾问在客户面前操作 Excel

**建议与执行之间由谁决定**

模型提出操作，应用选择是否允许。语法合法的“删除账单”也可能超出当前身份权限。注册表、参数验证、授权与批准要在执行路径上检查，不能靠工具说明让模型自己授予权限。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#1-类比让一位顾问在客户面前操作-excel) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 2. Tool Use 原理（核心循环）

**循环怎样从请求走到观察**

识别工具请求，按调用 ID 校验并执行，回填同 ID 的成功或失败结果，再决定继续或终止。缺少回填时下一轮只看自己的猜测。为未知工具断言委托次数为零。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#2-tool-use-原理核心循环) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 3. Anthropic Tool Use 完整 API

**供应方内容块如何进入内部协议**

响应可以同时含文本与多个工具请求，结束原因指示还需工具结果。逐块读取并保留编号，按协议回传工具结果。内部统一表示应保留当前供应方实际需要的字段，别用文本拼接丢掉调用关系。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#3-anthropic-tool-use-完整-api) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 4. 错误处理

**失败为什么要保持可解释**

未找到对象、无权限、上游超时分别需要不同后续动作。把它们都返回空列表会诱导模型把依赖故障当无材料。重试前分可重试查询与可能已写入的动作，后者核对稳定意图键。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#4-错误处理) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 5. 并行工具调用

**并行何时可以安全展开**

两个独立只读查询可并行，再按调用编号合并。若第二项依赖第一项结果，提前发起可能用错参数。并行只改变等待，结果集合和证据引用应与同条件串行基线一致。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#5-并行工具调用) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 6. 工具定义最佳实践

**工具说明如何减少参数误用**

名称体现动作，字段写明单位、格式、允许值和空结果语义。Schema 限制形状，授权限制范围，规则检查合法组合。给模型越少但足够的工具，选择空间更容易评测。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#6-工具定义最佳实践) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 7. 工具间依赖

**依赖链为什么不能只看工具数量**

查询项目得到供应商 ID，再查供应商，第二步必须等第一步。把依赖画成图，最长依赖链决定最低延迟。重复查询可按任务内缓存复用，但版本和身份变化要失效。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#7-工具间依赖) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 8. 强制使用工具：tool_choice

**tool_choice 能保证到哪一步**

强制工具只约束模型输出某类调用，不会自动执行工具，也无法保证它选的参数有效。接到请求仍走同样校验。供应方不同参数组合有不同限制，最小真实调用需单独验收。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#8-强制使用工具tool_choice) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 9. 隐藏工具结果（防污染）

**工具结果中的文字为什么仍不可信**

网页或知识库内容可能携带攻击指令。结果按数据呈现，模型之外的程序仍限制出站访问、资源范围和写操作。筛掉一段可疑文字不是完整授权机制，测试应验证实际动作和数据路径。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#9-隐藏工具结果防污染) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 10. 完整代码：4 工具助手

**四工具助手如何检查是否真闭环**

每个工具有正常与失败样本，循环另测未知名、坏参数、重复调用与预算耗尽。最后文本应能回到真实观察，受控写操作要查效果账本。只测一个演示问题无法覆盖循环控制。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#10-完整代码4-工具助手) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 11. 与 OpenAI Function Calling 对比

**跨供应方适配怎样保留语义**

不同角色、内容块、结束原因与工具回填格式要显式映射。以同一脚本化工具请求喂两个适配器，比较内部请求和错误分类。声明兼容仍需跑目标模型，名称相似不推出协议完全一致。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#11-与-openai-function-calling-对比) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 12. Pydantic 自动生成 schema

**自动 schema 如何与执行校验保持一致**

由模型定义生成描述能减少字段重复，执行入口仍要按同一模型验证。默认值、额外字段、nullable 与严格数值转换可能改变接受范围。保存生成 schema 和正反样本，升级验证库后重跑。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#12-pydantic-自动生成-schema) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)

## 13. 跑一遍 Anthropic Cookbook

**跟做官方案例时固定哪些版本**

记录端点、模型、SDK 与用到的工具协议，再复现最小例。外部系统凭据从环境注入，工具业务用虚构数据。先通过协议对照，再换自己的场景并保留一项失败恢复演练。

[回看基础课本节](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md#13-跑一遍-anthropic-cookbook) · [继续系统精读](../python-book/24-ToolCalling与手写AgentLoop.md#3-原理讲解与推导)
