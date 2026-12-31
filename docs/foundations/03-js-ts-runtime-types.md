# 03　JavaScript 运行时与 TypeScript 类型边界

> 先修位置：主线第 1 阶段后半（JS 基础之后立刻学 TS）。支撑原课 02 W01–W09、React Hooks 与 `practice/web`。

前端 AI 应用有两类高发故障：一类是“回调拿到的总是旧状态 / 请求乱序覆盖”，来自 JS 运行时与闭包机制；另一类是“TypeScript 编译全绿，线上 JSON 一进来就崩”，来自不理解 **TS 类型在运行时不存在**。

## 1. 原始值、引用与不可变更新

JS 的原始类型（string、number、boolean、undefined、null、symbol、bigint）按值赋值；对象和数组赋值时复制的是**引用地址**。

```javascript
const a = {tags: ["vpn"]};
const b = a;
b.tags.push("network");
// a.tags 也变成了 ["vpn", "network"]，因为是同一个数组
```

React 状态更新依赖浅层引用比较（`Object.is`）判断是否重渲染。直接 `state.items.push(x)` 改的是原数组，引用没变，React 可能认为状态没变而跳过渲染。不可变更新要创建新容器（浅拷贝 `[...items, x]` 或 `structuredClone` 深拷贝），同时保持未改动子对象引用不变，让 `memo` 能省掉无关组件重渲染。

## 2. 闭包捕获的是“环境记录里的绑定”

函数内部引用外部变量时，闭包保存的是对该**变量绑定**的引用，不是创建函数那一刻把值复印一份。

- `for (var i = 0; i < 3; i++) setTimeout(() => console.log(i), 0)` 用 `var` 只有函数作用域，循环结束时 `i` 是 3，回调都在同一绑定上读到 3。
- 换成 `for (let i = 0; ...)`，`let` 在每次循环迭代会创建新的词法绑定，三次回调分别拿到 0、1、2。

React 组件每次渲染都会**重新调用组件函数**，产生一份新的局部变量（包括新的 `props`、`state` 和内部函数闭包）。`setTimeout` 里捕获的 `count` 是发起那次渲染时的旧值——这就是“过期闭包（stale closure）”。解法只有两类：用函数式更新 `setCount(c => c + 1)` 不读旧闭包，或在 effect 里写对依赖数组并及时清理订阅。

## 3. 事件循环：调用栈、微任务队列、宏任务队列

事件循环的一轮不是“栈空了随便拿个任务”，而是有严格优先级：

1. 执行当前**调用栈**上的同步代码直到栈清空；
2. **排空微任务队列（microtask queue）**：`Promise.then/catch/finally`、`queueMicrotask`、`await` 后续恢复代码（以及浏览器 MutationObserver）都在这一层；微任务执行过程中新产生的微任务也会**在同一轮全部排空**，如果微任务里无限产生微任务，页面会卡死饿死宏任务。
3. 浏览器渲染机会（请求动画帧、样式与布局绘制，视帧预算决定）。
4. 取一个**宏任务/任务（macrotask/task）**：如 `setTimeout`、`setInterval`、网络回调或消息事件，执行完再回第 2 步排空微任务。

Node 中应区分模块格式与当前执行位置。在普通 CommonJS 顶层同时登记 nextTick 和 queueMicrotask，一般先运行 nextTick。ES 模块顶层的求值已经处于微任务处理中，顺序会反过来。

Promise 的两个本质特征：
- **状态不可逆**：一旦变为 fulfilled 或 rejected，就不会再次改变；之后 resolve/reject 多次只有第一次生效。
- **区分工作和表示结果的 Promise**。`new Promise(executor)` 会同步调用 executor，而网络请求何时启动取决于你何时调用 fetch。把一个尚未调用的函数放入 Promise.all，不会自动执行它。等待尚未落定的 Promise 时，后续代码要等到它落定才有机会作为微任务继续。Promise 没有通用的取消操作，需把 AbortSignal 交给支持取消的底层工作。

## 4. 竞态：为什么“后发的请求”不一定“后返回”

用户连续输入 `vpn` → `vpn r`，前端发出请求 R1（慢，500ms）和 R2（快，100ms）。R2 先回来更新了界面，R1 后回来又把旧查询结果覆盖上去。

两种标准解法：
- **取消前一个请求**：每次发新请求前 `controller.abort()` 旧请求，新建 `AbortController` 传给 fetch。优点：省带宽和后端工作。
- **单调递增序号门（sequence gate）**：每次请求分配递增 token（`++seq`），只有 `token === 当前最新 seq` 的响应才允许写入状态。优点：即使底层无法真正取消，也不会发生旧值覆盖；与取消互补使用最稳。

`examples/principles_web.mjs` 中的 `createRequestGate` 实现了序号门，`tests/test_web_principles.mjs` 专门测试了“先发 R1 后发 R2，R2 先完成、R1 后完成”的反序场景。

## 5. TypeScript 原理：结构化类型 + 编译后完全擦除

### 类型擦除：运行时没有 `interface`

先把 `const reply = raw as Reply` 手动改写成执行时的 `const reply = raw`。右边仍是同一个对象，没有构造函数检查字段，也没有把 null 转成字符串。`interface`、类型别名、类型断言和泛型参数在生成 JavaScript 时会被擦除，实际检查必须写成能执行的判断。

也有语法会产生运行时代码。例如类可以被实例化，普通数字枚举通常会生成从名字到数字、从数字到名字的双向映射，而字符串枚举没有这种反向映射。可对照 [TypeScript 手册中的枚举示例](https://www.typescriptlang.org/docs/handbook/enums.html#reverse-mappings)。

所以下面代码编译通过，运行照样炸：

```typescript
interface Reply { status: "quote" | "unknown"; source: string }
const raw: unknown = JSON.parse('{"status":"ok"}')
const reply = raw as Reply  // 错误示范：as 只是对编译器撒谎
console.log(reply.source.toUpperCase())  // 运行时 TypeError：JSON 里没有 source
```

最后一行抛 `TypeError: Cannot read properties of undefined (reading 'toUpperCase')`：`raw` 里根本没有 `source` 字段，断言却让它通过了编译。`as` 是**类型断言**，意思是“我命令编译器别检查，把 `unknown` 当成 `Reply`”。它不会生成任何字段检查代码。正确做法是用 `unknown` 接收网络返回值，再通过**类型守卫（Type Guard）**检查运行时结构：

```typescript
type Status = "quote" | "unknown" | "unavailable";

function hasKnownStatus(value: unknown): value is { status: Status } {
  return (
    typeof value === "object" && value !== null &&
    "status" in value &&
    typeof (value as { status: unknown }).status === "string" &&
    ["quote", "unknown", "unavailable"].includes((value as { status: string }).status)
  );
}

const parsed: unknown = JSON.parse('{"status":"quote"}');
if (hasKnownStatus(parsed)) {
  // 在这个分支里，TS 把 parsed 收窄为 { status: Status }
  console.log(parsed.status);
}
```

这里故意让缺少 source 的引用通过第一层检查。它只能证明状态名合法，不能据此显示链接。`examples/principles_web.mjs` 提供了可运行的 `narrowReply`（连可选 `error_code` 与返回字段约束一起校验），并由 Node 原生测试覆盖。

### 结构化类型与收窄

TS 主要采用**结构化类型（鸭子类型）**：对象只要具备目标类型要求的形状就能赋值，不要求显式 `implements`（接口同名/兼容也可）。注意一个经典坑：**弱类型/多余属性检查只在“对象字面量直接赋给具名类型”时触发**，变量间接赋值时宽对象可能因为共享一个字段而被放行——让 Pydantic `extra="forbid"` 守后端边界，前端用 `unknown` 收窄守入口边界，两边都不要只靠静态声明。

### `unknown` 比 `any` 好在哪里

- `any` 关闭类型检查，赋值、访问属性、调用全部合法，错误一路潜伏到运行时。
- `unknown` 表示“确实有值，但我还没证明它是什么”：**默认禁止任何属性访问和调用**，只有经过 `typeof`、实例检查、字段检查或类型守卫后才能收窄。接 API、接 `JSON.parse`、接 `catch (err)` 里的异常一律优先用 `unknown`。

### 协变/逆变与 TS 7 配置变化

- 数组/返回类型通常是“协变”直觉：`Cat` 能用在期待 `Animal` 的位置；而函数参数位置相反（逆变）：一个能处理 `Animal` 的函数才能安全替代期待 `Cat` 参数的回调（TS 对方法参数有双变兼容的宽松历史包袱，严格模式下注意 `strictFunctionTypes`）。
- **TS 7 版本提示**：TypeScript 7 转向 Go 原生编译器，`target: es5`、`moduleResolution: node/node10/classic`、`baseUrl` 等旧配置不再支持，`types` 默认变为 `[]`、`rootDir` 默认 `./`；具体从哪个版本起生效、如何迁移，以官方说明为准（[TypeScript 原生编译器公告](https://devblogs.microsoft.com/typescript/typescript-native-port/)、[tsconfig 参考](https://www.typescriptlang.org/tsconfig)）。现代 Vite 项目保持 `ES2022`/`ESNext` + `moduleResolution: "Bundler"` 的方向，新建项目用 `tsc --init` 生成基线后按官方升级指南核对，不要把十年前老项目的 `tsconfig` 原样拷过来。

## 6. 动手实验

```bash
node examples/principles_web.mjs
node --test tests/test_web_principles.mjs
```

打开 `examples/principles_web.mjs`，找到状态批处理模拟 `simulateStateQueue(initial, updates)`：同一批次里传入三个常量（`simulateStateQueue(0, [1, 1, 1])`，对应三次 `setCount(count + 1)`）和三个函数（`simulateStateQueue(0, [c => c + 1, c => c + 1, c => c + 1])`），结果分别是 1 和 3，为什么不同？用“每次渲染都看到一份状态快照”解释。

## 7. 闭卷自测

1. 执行 `Promise.resolve().then(() => console.log(1)); console.log(2)`，输出顺序是什么？如果在 `then` 里再排入一个 `then`，第二个 `then` 会等下一个宏任务吗？
2. React 组件里 `setTimeout(() => setText(input), 1000)` 有什么坑？为什么 `input` 可能是旧值？
3. 后端接口字段已经从 `string` 改成了 `number`，前端写 `const r = raw as Reply` 能发现问题吗？TypeScript 为什么拦不住？
4. 为什么用 `AbortController.abort()` 后，最好仍保留请求序号或忽略过期响应的保护？

## 8. 自测参考

1. 先输出 2 后输出 1；微任务在执行期间新加入的微任务会在当前轮继续排空，不等下一个宏任务。
2. 定时器回调闭包捕获的是创建那次渲染时的 `input` 变量绑定快照（1 秒后的新渲染不会改写这次渲染的旧作用域变量）。应在依赖里响应 `input` 变化并清理旧定时器，或从 ref 读最新值。
3. 不能；`as` 编译后完全擦除，没有运行时检查代码。只有运行时类型守卫或 schema 校验库能拦住脏数据。
4. 因为 abort 只是发出取消信号：若响应在 abort 前已经完成解析或底层请求没有响应 signal，旧的异步流程仍可能继续执行到 `setState`；序号门保证无论请求何时完成都不会覆盖更新的状态。
