# 扩展教程原理伴读

## 怎样交替阅读

读基础课的一小节，用标题下的「本站原理补充」进入同名、同编号的小节，先预测例子的执行结果，再核对推导。需要完整代码时点「进阶推导与实验」，之后回到原课继续下一项。Python 的 117 项、TypeScript 的 14 项和 AI 的 88 项已建立这种对应。

## 版本条件怎样核对

本轮官方资料核对日期为 2026-12-05。Python 官方当前文档入口指向 3.15，仓库的示例在锁定的 3.12 环境验证，伴读在发生差异的主题中注明新语义从哪个版本引入。查源码时使用与运行环境一致的分支或 tag。[Python 当前官方文档](https://docs.python.org/3/)

自由线程要同时确认构建是否支持及进程是否实际启用 GIL。3.14 起默认注解延迟求值，使用 future annotations 的字符串化模型还要另看。字节码与 GC 策略随版本改变，固定的指令名、内存曲线或某个代数配置需要按对应版本重验。[3.15 自由线程](https://docs.python.org/3.15/howto/free-threading-python.html) · [注解求值](https://docs.python.org/3.15/library/annotationlib.html) · [字节码](https://docs.python.org/3.15/library/dis.html) · [GC](https://docs.python.org/3.15/library/gc.html)

TypeScript 的新旧装饰器使用不同模型，按项目和所用库选择配置。模型供应方的缓存、结束原因和工具协议按端点核对，先对照文中机制再运行最小请求。固定的节省比例或某份型号排行会随条件变化。[TypeScript 装饰器](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-0.html#decorators) · [Claude 提示缓存](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)

## Python

从正在读的用法章节进入同编号原理解读。Python 十课伴读按原文小节逐一展开，进阶教材提供更完整的实验、接口与项目链路。

| 基础课 | 同序原理文章 |
| --- | --- |
| [W01-语法基础](../karovia-roadmap/01-Python-从零到源码/W01-语法基础.md) | [逐节读原理](Python-W01-语法基础.md) |
| [W02-数据结构](../karovia-roadmap/01-Python-从零到源码/W02-数据结构.md) | [逐节读原理](Python-W02-数据结构.md) |
| [W03-函数与模块](../karovia-roadmap/01-Python-从零到源码/W03-函数与模块.md) | [逐节读原理](Python-W03-函数与模块.md) |
| [W04-面向对象](../karovia-roadmap/01-Python-从零到源码/W04-面向对象.md) | [逐节读原理](Python-W04-面向对象.md) |
| [W05-装饰器与上下文](../karovia-roadmap/01-Python-从零到源码/W05-装饰器与上下文.md) | [逐节读原理](Python-W05-装饰器与上下文.md) |
| [W06-迭代器与生成器](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md) | [逐节读原理](Python-W06-迭代器与生成器.md) |
| [W07-并发与异步](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md) | [逐节读原理](Python-W07-并发与异步.md) |
| [W08-类型系统与Pydantic](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md) | [逐节读原理](Python-W08-类型系统与Pydantic.md) |
| [W09-工程化与发布](../karovia-roadmap/01-Python-从零到源码/W09-工程化与发布.md) | [逐节读原理](Python-W09-工程化与发布.md) |
| [W10-CPython源码导读](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md) | [逐节读原理](Python-W10-CPython源码导读.md) |

涉及语言更新时，以文中明确的版本为条件。仓库练习继续以已锁定的环境运行。阅读 GIL、字节码、缓存或类型注解时，先确认正在运行哪个解释器。

## TypeScript 与 AI

| 基础课 | 同序原理文章 |
| --- | --- |
| [W09-TypeScript完全指南](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md) | [逐节读原理](TypeScript-W09-TypeScript完全指南.md) |
| [W01-LLM全景与API](../karovia-roadmap/07-AI基础-Prompt与LLM/W01-LLM全景与API.md) | [逐节读原理](AI-W01-LLM全景与API.md) |
| [W02-Prompt工程进阶](../karovia-roadmap/07-AI基础-Prompt与LLM/W02-Prompt工程进阶.md) | [逐节读原理](AI-W02-Prompt工程进阶.md) |
| [W03-Function-Calling与Tool-Use](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md) | [逐节读原理](AI-W03-Function-Calling与Tool-Use.md) |
| [W04-RAG完整实现](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md) | [逐节读原理](AI-W04-RAG完整实现.md) |
| [W05-评测与LLM-as-Judge](../karovia-roadmap/07-AI基础-Prompt与LLM/W05-评测与LLM-as-Judge.md) | [逐节读原理](AI-W05-评测与LLM-as-Judge.md) |
| [W06-从零实现GPT](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md) | [逐节读原理](AI-W06-从零实现GPT.md) |
