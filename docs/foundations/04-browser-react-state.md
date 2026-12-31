# 04　浏览器渲染、React 状态快照与流式交互

> 先修位置：主线第 2–3 阶段。支撑原课 03 章（HTML/CSS 渲染原理）、04 章 React（Hooks、状态管理、性能、Next.js），以及 AI 对话工作台和审批界面。

AI 应用的前端不只是“画静态页面”：模型每秒吐出几十个 token，用户随时可能点“停止”，审批弹窗不能重复提交，后台查询失败还要给出准确状态。把浏览器渲染机制和 React 状态模型吃透，这些问题都有统一解释。

## 1. 浏览器从 HTML 到像素：关键渲染路径

```text
HTML 字节 → 解码 → 词法解析 → DOM 树
                                  ├──→ Render Tree（可见节点；display:none 不进入，visibility:hidden 进入）
CSS 字节  → CSSOM 样式规则树 ─────┘
                                        ↓
                           Layout（排版：计算每个盒子几何位置与尺寸）
                                        ↓
                            Paint（绘制：填充颜色、文字、边框、阴影成绘制指令）
                                        ↓
                            Composite（合成：把分层位图按变换/透明度合成到屏幕）
```

区分四种性能开销，才不会把优化用错地方：

- **重排（Layout / Reflow）**：几何属性改变（宽高、`top/left`、字体大小、DOM 插入）触发重新计算布局。频繁在循环里“改一点 DOM 再读 `offsetWidth`”会迫使浏览器同步重排（**布局抖动 layout thrashing**）。
- **重绘（Repaint）**：外观变但几何不变（颜色、背景图），成本低于重排但仍需重画。
- **合成（Composite）**：`transform` 和 `opacity` 通常只需合成层贴图变换（不触发排版重绘），适合做动画，所以 CSS 动画优先用 `transform: translateX(...)` 而不是改 `left`。
- **脚本长任务（Long Task）**：单段 JS 跑超过 50ms 就会阻塞主线程，按钮点不动、流式文字卡顿。优化方向是拆分长任务（`scheduler.yield` / 分片调度）、减少无关组件渲染、长列表虚拟化，而不是盲目到处加 `useMemo`。

可访问性与流式输出：AI 回复区域加 `aria-live="polite"` 时要控制播报频率（不要每来一个 token 就让屏幕阅读器重读整段，可按句/段播报或提供“朗读最新回复”按钮）；审批弹窗必须支持键盘 Escape 关闭、焦点锁定与关闭后焦点回到触发按钮。

## 2. React 核心公式：UI 是状态的纯函数投影，但渲染有快照

把 React 想成一个纯函数：`UI = f(props, state)`。组件函数本身应该是**纯函数**——给定同样的 props 和 state，返回同样的 JSX，不在渲染过程中改外部变量、不发网络请求、不改 DOM。

### 状态更新不是“当场改这个变量”

在一次渲染中，`state` 是一个**不可变快照**。看这段经典代码（假设初始 `count = 0`）：

```tsx
function addThreeWrong() {
  setCount(count + 1); // 三次都读到同一次渲染快照里的 count = 0
  setCount(count + 1);
  setCount(count + 1);
} // 结果变成 1，不是 3

function addThreeRight() {
  setCount(c => c + 1); // 把“如何根据前一个状态计算新状态”排进更新队列
  setCount(c => c + 1);
  setCount(c => c + 1);
} // 结果变成 3
```

React 把你排队的更新按顺序应用：直接值更新相当于替换队尾状态，函数式更新则拿到上一步计算出的新状态。**这就是为什么闭包里读到的 `count` 与函数式更新算出来的 `count` 经常不一样。**

`examples/principles_web.mjs` 用纯函数模拟了这两组更新队列（`simulateStateQueue`），`tests/test_web_principles.mjs` 有对应断言。

### key 为什么不能用数组下标（当列表会增删排序时）

React 协调（Reconciliation）靠元素的**类型 + key + 组件位置**判断“这是同一个实例还是全新实例”。如果用数组下标当 key，在列表头部插入一项后，原来第 0 项的 key 变成第 1 项，React 会复用原组件实例并保留它的内部 state（比如输入框未保存内容），导致“文字串行”。给稳定业务 ID（如 `ticket.id`）才能保住组件身份与局部状态。

## 3. Effect 的真正定义：与外部系统同步，不是生命周期仪式

**从一条多发的消息反推清理时机**

用户先打开工单 T1，再切到 T2。若每次都添加订阅却没有解除，T1 更新时也会向 T2 页面推消息。画出正确顺序，先订阅 T1，切换时解除 T1，再订阅 T2，离开时解除 T2。

清理函数用的是创建订阅那次渲染捕获的编号。切换到 T2 后，它仍能正确关闭 T1。把编号从依赖里删掉，组件就可能继续监听旧单。用一个日志数组同时记录订阅和解除，检查任一时刻还剩哪些活跃连接。

很多初学者把 `useEffect` 当成“组件挂载/更新回调”，什么逻辑都往里塞，于是写出连环重渲染。

Effect 把已经提交的界面与网络、WebSocket、计时器等外部系统同步。若同步过程建立了连接、订阅或计时器，要返回对应的清理函数。像更新 document.title 这样的简单赋值，是否恢复旧值取决于页面要求，并非每个 effect 都需要清理。

判断“该不该写 effect”的三问：
1. 这个值能不能在渲染期间直接从已有 props/state 算出来？能就直接算（或 `useMemo` 缓存昂贵计算），不要 `useEffect` + `setState` 制造二次渲染。
2. 它是不是用户点击按钮直接触发的动作（提交工单、点审批按钮）？是就写在**事件处理函数**里，不要设一个 `submitted` state 再写 effect 去监听它——那样既多一次渲染，又容易在参数变化时误触发。
3. 它订阅/连接了外部资源吗？是就写 effect，并在返回的清理函数里关闭连接/取消订阅/abort 请求。

Effect 依赖数组与闭包：effect 函数闭包捕获哪次渲染的变量，就依赖哪些变量（React 官方 ESLint 规则 `react-hooks/exhaustive-deps` 不是唠叨，是在抓过期闭包 bug）。

## 4. React 19 与 React Compiler / 并发模型的正确位置

- **React Compiler 1.0**（2025 年 10 月正式发布）会在编译期自动推断哪些值和 JSX 子树需要记忆化（memoization）。它减轻手写 `useMemo/useCallback` 的负担，但**修不了错误的 effect 依赖、竞态请求和纯函数违规**。
- **并发渲染（Concurrent Rendering）**：React 在更新紧急状态（如用户输入框打字）和非紧急状态（如背后渲染长对话列表）时，可以让高优先级更新打断尚未提交的渲染工作。**渲染阶段因此必须可重入、无副作用**；副作用统一放到已提交后的 effect 或事件中。这也解释了为什么 `requestIdleCallback` 版的玩具 mini-react 和真实 React Scheduler 差距很大（原课 W09–W10 自己也注明部分为教学简化）。

## 5. TanStack Query 与本地状态分工

服务端数据（工单列表、知识库文档、用户信息）有三个特点：不归属于单一组件、需要缓存与失效同步、可能过期或被别的客户端修改。把它们全部塞进 Zustand 全局 store 手写 `loading/error` 标志，是在重新发明 TanStack Query。

- **TanStack Query**：负责服务端状态缓存、按 queryKey 去重请求、失效刷新（invalidate）、窗口聚焦重取。mutation（写操作）后主动 `queryClient.invalidateQueries({ queryKey: ['tickets'] })` 触发重新拉取。
- **本地 `useState` / 少量 Context**：只负责纯 UI 状态（弹窗是否打开、当前选中的 tab、输入框草稿文本）。
- 乐观更新（Optimistic Update）在审批/工单流转里很提升手感，但**必须有 `onError` 回滚快照逻辑**：先取消进行中的查询 → 快照旧数据 → 写入乐观数据 → 失败时回滚并提示“操作未生效”。

## 6. AI 前端核心链路：POST SSE 流解析与取消

浏览器原生 `EventSource` 只支持 GET，且不能方便地携带自定义 `Authorization` Header。因此 AI 问答通常用：

```text
fetch('/ask', { method: 'POST', headers, body: JSON.stringify(question), signal: controller.signal })
  ↓ response.body.getReader() 读取字节，复用同一个 decoder.decode(chunk, {stream: true})
字节块（可能把一个汉字拆在两个网络包里！）
  ↓ 流式 TextDecoder 拼回字符串，放进行缓冲区
按空行切分 SSE 事件块 → 每块内按行解析 event: / data:（多行 data 用 \n 连接）
  ↓
根据 event 类型更新 UI：token → 追加文本；citation → 更新引用；error → 显示业务错误；done → 收尾
```

最容易写错的三个地方（都已在 `examples/principles_web.mjs` 写好并有测试）：
1. **UTF-8 多字节跨块截断**：一个中文字符 3 个字节，网络包第 1 个 chunk 末尾可能只到前 2 个字节。必须 `decoder.decode(chunk, { stream: true })`，不能每块单独 `new TextDecoder().decode(chunk)`（否则出现乱码 `�`）。
2. **网络 chunk ≠ SSE 事件边界**：一个 chunk 里可能有半条事件，也可能有 5 条完整事件。必须保留未遇到空行的尾部字符串拼接到下一轮，只有空行 `\n\n`（兼容 `\r\n\r\n`）才触发分发。
3. **取消要前后端配合**：前端 `controller.abort()` 中止读取后，HTTP 连接关闭或收到取消信号，后端应尽快停止消费模型流并释放上游连接；后端写 SSE 循环里捕获断连/取消（`asyncio.CancelledError`）做好资源清理。对已经执行过的非幂等动作，取消网络读取≠回滚数据库事务（这正是工具调用幂等键与审批恢复机制要解决的问题）。

## 7. 闭卷自测

1. 为什么按钮连续快速点击三次 `setCount(count + 1)` 只加了 1，而 `setCount(c => c + 1)` 加了 3？
2. 用数组下标做 key 在哪些情况下会出 bug？根因是 key 重复还是组件身份错位？
3. 搜索框输入后自动发请求，同时做两件事才能避免旧结果覆盖新结果，分别是什么？
4. 为什么 SSE 解析不能对每个网络 chunk 直接 `JSON.parse` 或直接 `decode`？列出至少三种边界情况。
5. 乐观更新审批状态后接口返回 409 冲突，正确的前端处理步骤是什么？

## 8. 自测参考

1. 同一次渲染快照里 `count` 都是同一个旧值，三次直接值更新后入队的都是同一个结果；函数式更新接收队列上一个状态递推，所以累加三次。
2. 列表头部插入、删除中间项、重新排序时会错；根因是业务项换了位置而 key 没变，React 复用了原本属于另一项的组件实例及其内部 state，产生身份错位。
3. 对上一个请求调 `AbortController.abort()`；同时给请求分配递增序号，仅最新序号响应允许更新 state。
4. 网络 chunk 是任意字节切片：可能把一个 UTF-8 汉字切开、把半行 `data:` 切开、一次包含多条事件、包含 `: ping` 心跳注释或多行 `data` 字段；要用流式 TextDecoder + 行缓冲 + 空行事件边界解析。
5. 取消相关在途查询 → 回滚到 mutation 前的快照数据 → 提示具体冲突原因（如“工单已被他人更新”）→ 主动重新拉取最新工单数据与版本号供用户确认后重试，而不是盲目自动重发。
