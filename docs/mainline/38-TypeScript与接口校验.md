# 38 TypeScript 与接口校验

> JavaScript 与浏览器　·　主课　·　本课焦点：拒绝伪造的引用结果　·　含验收约 4.5 小时

## 引子 · 编辑器保证有来源，用户却点开一个空链接。

服务器送来 `{status:'quote', source:null}`。给响应写上 `as Reply` 后编译器安静了，收到的值并没有改变。

**学到什么程度**　能在边界验证 unknown，在内部穷尽合法状态。复杂条件类型先按实际需求学。

**本课主线**　TS 的类型系统可以理解为“在编译期跑的另一种程序”：联合类型是数据可能取值，类型守卫是在分支里缩小范围，泛型是带参数的函数，条件类型与 infer 是类型层的 if 与变量解构。把握“类型在运行时被完全擦掉”这条底线，所有高级类型都有共同的用途。

**阅读提示（版本与勘误）**

- TypeScript 7 计划移除部分旧编译配置项（如过时的 `target: es5`/旧模块解析选项）；新项目直接用现代 `moduleResolution: bundler/nodenext` 与 `strict: true`，以官方迁移文档为准。

## 第 1 步 · 让错误在自己的电脑上出现

下面把 `Quote` 当成一份字段约定。`unknown` 要求先检查再使用，`as Quote` 则让编译器接受你给出的判断。先读代码预测，按下方安装步骤准备好 TypeScript 后再运行。先猜编译器能检查到什么，再看运行时实际打印的对象。
```ts
type Quote = { status: "quote"; source: string }
const raw: unknown = JSON.parse('{"status":"quote","source":null}')
const claimed = raw as Quote
console.log(claimed.source)
```
输出依然是 null。把最后一行换成读取 `claimed.source.length`，假设才会暴露。接下来要把外部输入和已验证结果分开。

### 安装 + tsconfig.json

```bash
pnpm add -D typescript tsx
pnpm tsc --init   # 生成 tsconfig.json
```

#### 关键字段

`tsconfig.json` 允许写注释（JSONC 格式），下面用 `jsonc` 标注：

`noUncheckedIndexedAccess` 让 `arr[0]` 类型变 `T | undefined` 逼你防越界。最大坑是 `paths` 里的 `@/*` 只让 TS 类型检查认识，运行打包靠 Vite——必须在 `vite.config.ts` 的 `resolve.alias` 同步配 `@`，否则编译全绿、运行找不到模块。`moduleResolution: "Bundler"` 允许省略扩展名。

```jsonc
{
  "compilerOptions": {
    "target": "ES2022",          // 编译到哪个 ES 版本
    "module": "ESNext",          // 模块格式
    "moduleResolution": "Bundler",
    "strict": true,              // ⭐ 严格模式（必开）
    "noUncheckedIndexedAccess": true,  // arr[0] 自动加 undefined
    "esModuleInterop": true,     // CJS/ESM 互操作
    "skipLibCheck": true,        // 跳过 .d.ts 检查（提速）
    "paths": {                   // 路径别名
      "@/*": ["./src/*"]
    },
    "outDir": "./dist",
    "declaration": true          // 输出 .d.ts
  },
  "include": ["src"]
}
```

> ⚠️ `strict: true` 一上来就开！否则后期改一遍工程量惊人。

### 基础类型

```typescript
let s: string = '小明';
let n: number = 18;
let b: boolean = true;
let u: undefined = undefined;
let nl: null = null;
let v: void = undefined;       // 函数无返回
let nv: never = (() => { throw new Error(); })();  // 永远到不了
let any1: any = '什么都行';     // ❌ 等于关掉 TS
let unk: unknown = '更安全的 any'; // ✅ 必须收窄后才能用

// 数组
let arr1: number[] = [1, 2];
let arr2: Array<number> = [1, 2];

// 元组（定长 + 类型固定）
let tuple: [string, number] = ['张三', 18];

// 对象 / 字面量
let obj: { name: string; age?: number } = { name: '小明' };
```

#### any vs unknown

`any` 和 `unknown` 都能接收任何值，但 `any` 放弃检查：`const n: any = 1; n.foo.bar()` 编译放行、运行才崩；`unknown` 则要求先收窄，没做 `typeof u === 'string'` 判断前访问属性直接编译报错，判断通过后块内自动缩成 string 才能调 `.toUpperCase()`。接外部 API 的 JSON、第三方输入或 catch 异常优先用 `unknown`，别随手写 any 关掉安全网。

```typescript
let a: any = 1;
a.foo.bar();      // ✅ 能编译，运行可能炸

let u: unknown = 1;
u.foo;            // ❌ 编译错
if (typeof u === 'string') u.toUpperCase();  // ✅ 收窄后可用
```

> 💡 **能用 unknown 就别用 any**。`unknown` 强制你做类型判断，安全得多。

### 为什么需要 TypeScript？

> 📖 **类比**：JS 像没有质检的小作坊——东西做出来才知道哪里不对。TS 是给生产线加传感器，每一道工序都帮你检查。

左边 JS 传 null 到运行 `user.name` 才炸；右边类型标了 `| null`，TS 当场标红。右边 `user?.name.toUpperCase()` 不会在 undefined 上调方法，是因为可选链 `?.` 一旦短路会跳过后续整条链直接返回 undefined；只有当 `name` 本身也可能为空时，才需要在 name 后再加一个 `?.`。

```javascript
// JS：运行时才崩
function getName(user) {
  return user.name.toUpperCase();
}
getName(null);  // 💥 TypeError
```

```typescript
function getName(user: { name: string } | null) {
  return user?.name.toUpperCase();  // 强制处理 null
}
```

**真实案例**：Airbnb 引入 TS 后，38% 的生产事故被编译器提前发现。

### interface vs type

| 维度 | interface | type |
|---|---|---|
| 对象/类形状 | ✅ | ✅ |
| 联合/交叉/字面量 | ❌ | ✅ |
| 重复声明合并 | ✅ | ❌ |
| 继承 | extends | & |
| 性能（编译） | 略快 | 略慢 |

核心区别在第一二行：`interface` 同名重复声明会合并（declaration merging）字段，`type` 同名直接报错。合并方便给第三方库做模块扩充，但你两个文件手滑起同名接口也会悄悄合并出诡异类型。`type` 不可替代的是联合类型（`'a'|'b'`）、原始别名和复杂工具类型；Props 和可扩展对象契约用 interface，联合用 type。

```typescript
interface User { name: string }
interface User { age: number }   // 自动合并
// 等价于 { name: string; age: number }

type Status = 'a' | 'b';         // type 才能写联合
```

**经验法则**：

- **库的公开 API** → interface（用户可扩展）
- **内部工具类型 / 联合 / 工具组合** → type

### 枚举 enum

数字枚举默认从 0 开始且有反向映射（`Role[0]` 得 `'Admin'`），两个坑：`Role.Admin` 值是 0 属假值，`if (role)` 会把它漏掉（判断写显式 `===`）；字符串枚举没有反向映射。`const enum` 编译时内联成数字省运行时，但与 Vite/esbuild 常用的 `isolatedModules` 冲突。现代项目用 `type Status = 'pending' | 'done'` 字面量联合最轻量，零运行时代码。

```typescript
enum Role { Admin, User, Guest }   // 0, 1, 2
Role.Admin;     // 0
Role[0];        // 'Admin'（反向映射）

// 字符串枚举（推荐）
enum Status { Pending = 'PENDING', Done = 'DONE' }

// const enum：编译时被替换成字面量，0 运行时开销
const enum Color { Red, Blue }
const c = Color.Red;   // 编译为 const c = 0;
```

> 💡 现代项目更喜欢用**字面量联合**：`type Status = 'pending' | 'done'`，更轻量。

## 第 2 步 · 能否让非法组合根本写不出来

### 联合 | 与交叉 &

`|` 是“或”（满足任一），`&` 是“交叉”（同时满足全部字段）。联合类型收窄规则：`id` 是 `string | number` 时只能调两边共有的方法（直接 `id.trim()` 报错，number 没有）；进 `if (typeof id === 'string')` 后 TS 自动缩成 string，出了 if 剩余分支里排除掉 string 自动推成 number，所以最后的 `id.toFixed(2)` 合法。这就是控制流 narrowing。

```typescript
type ID = string | number;        // 联合：是其中之一
type Admin = User & { role: 'admin' };  // 交叉：两个都满足

function format(id: ID) {
  if (typeof id === 'string') return id.trim();
  return id.toFixed(2);
}
```

### 泛型 Generics

```typescript
function identity<T>(x: T): T { return x; }
identity<string>('hi');
identity(42);   // T 自动推导为 number

// 多参数
function pair<A, B>(a: A, b: B): [A, B] { return [a, b]; }

// 约束
function getKey<T, K extends keyof T>(obj: T, key: K): T[K] {
  return obj[key];
}

// 默认值
type ApiResp<T = unknown> = { code: number; data: T };
```

#### 实战：类型安全 EventEmitter

映射类型 `[K in keyof E]` 用 `E[K]` 取每个事件的载荷类型，泛型 K 同时约束 `name` 和回调参数——传 `'login'` 时 K 推成 `'login'`，`data` 自动获得 `{ user: string }` 类型。因此末尾 `user: 1`（应 string）和不存在的事件名 `'xxx'` 都在编译期报错。

```typescript
type Events = {
  login: { user: string };
  logout: void;
  error: Error;
};

class Emitter<E extends Record<string, any>> {
  private h: { [K in keyof E]?: ((p: E[K]) => void)[] } = {};
  on<K extends keyof E>(name: K, fn: (p: E[K]) => void) {
    (this.h[name] ??= []).push(fn);
  }
  emit<K extends keyof E>(name: K, p: E[K]) {
    this.h[name]?.forEach(fn => fn(p));
  }
}

const e = new Emitter<Events>();
e.on('login', p => p.user.toUpperCase());  // ✅
e.emit('login', { user: 'tom' });
e.emit('login', { user: 1 });              // ❌ 类型错
e.emit('xxx', null);                       // ❌ 不存在的事件
```

### 机制串讲 · 联合、收窄、泛型是“描述可能性”到“保留精确性”的过程

TS 基础类型那一节（string、number、enum、interface/type）都在做一件事：描述一个位置可能装什么形状的数据。联合类型 `A | B` 用“或”描述可能性；交叉类型 `A & B` 用“且”把结构叠在一起；类型守卫则利用控制流分析——编译器追踪你在 if 分支里做过哪些判断，从而缩小该变量在这个分支里的类型，这和你写普通 JS 逻辑完全一致，只是编译器在替你做证明。这就是为什么 `any` 危险：它等于告诉编译器放弃跟踪，`unknown` 才安全，因为它强制你先收窄再使用。

泛型解决的是另一个常见问题：一个函数的返回值类型取决于传入参数的类型。`function first<T>(arr: T[]): T` 里的 `<T>` 像函数的“类型参数”，调用 `first([1, 2])` 时 T 被推断为 number，返回就是 number；如果只写 `unknown[]` 返回类型就退化成 unknown，丢失了信息。interface 和 type 大多数时候可以互换（interface 适合可扩展的对象/类契约、支持声明合并，type 能写联合和映射类型），记住它们都是编译期的结构约束，不是运行时的类。

### 原理推演 · 为什么给每个字段都加问号反而更难用？

若 status、source 都是可选字段，类型就允许“有引用状态却没有来源”。用联合类型分别描述三种状态，让 quote 分支必须有 source，另两种状态不展示链接。对已校验的 reply 用 switch 分支处理，默认分支写 `const missing: never = reply`。以后新增状态却忘记渲染时，编译器会指出哪一种还没处理。

先列三个状态。引用要带来源和原文，缺少资料和系统不可用则需要不同提示。按 status 分支后，只有一个分支可以访问来源。

<details>
<summary>按需展开 · 函数重载</summary>

```typescript
function fn(x: string): string;
function fn(x: number): number;
function fn(x: any): any { return x; }

fn('hi');   // string
fn(42);     // number
```

</details>

## 第 3 步 · 收到字节以后，谁兑现这份约定

### 案例推演 · 先预测结果，再看演示

让入口先接收 unknown，确认它是非空对象，再读 status。进入 quote 分支后还要检查 source 的真实结构。假设契约要求非空字符串，就要验证它是字符串且去空格后有内容，才能交给显示组件。

### 类型守卫（缩窄）

四种收窄各管场景：`typeof` 判原始类型（小心 `typeof null` 也是 object）、`instanceof` 判类实例、`'age' in user` 区分对象键。第四种 `a is Cat` 类型谓词让函数返回 true 时 TS 把 `a` 当 Cat（else 里缩成 Dog），最大风险是 TS 完全相信你的声明、不核实函数体写得对不对——若靠 `(a as Cat)` 硬断言或检查写错，编译放行运行照样炸，守卫里要写真实运行时检查。

```typescript
// 1. typeof
if (typeof x === 'string') { /* x: string */ }

// 2. instanceof
if (err instanceof Error) { err.message; }

// 3. in
if ('age' in user) { user.age; }

// 4. 自定义守卫，检查外部数据
function isCat(a: Cat | Dog): a is Cat {
  return (a as Cat).meow !== undefined;
}
```

### 原理精讲 · TypeScript 原理：结构化类型 + 编译后完全擦除

#### 类型擦除：运行时没有 `interface`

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

#### 结构化类型与收窄

TS 主要采用**结构化类型（鸭子类型）**：对象只要具备目标类型要求的形状就能赋值，不要求显式 `implements`（接口同名/兼容也可）。注意一个经典坑：**弱类型/多余属性检查只在“对象字面量直接赋给具名类型”时触发**，变量间接赋值时宽对象可能因为共享一个字段而被放行——让 Pydantic `extra="forbid"` 守后端边界，前端用 `unknown` 收窄守入口边界，两边都不要只靠静态声明。

#### `unknown` 比 `any` 好在哪里

- `any` 关闭类型检查，赋值、访问属性、调用全部合法，错误一路潜伏到运行时。
- `unknown` 表示“确实有值，但我还没证明它是什么”：**默认禁止任何属性访问和调用**，只有经过 `typeof`、实例检查、字段检查或类型守卫后才能收窄。接 API、接 `JSON.parse`、接 `catch (err)` 里的异常一律优先用 `unknown`。

#### 协变/逆变与 TS 7 配置变化

- 数组/返回类型通常是“协变”直觉：`Cat` 能用在期待 `Animal` 的位置；而函数参数位置相反（逆变）：一个能处理 `Animal` 的函数才能安全替代期待 `Cat` 参数的回调（TS 对方法参数有双变兼容的宽松历史包袱，严格模式下注意 `strictFunctionTypes`）。
- **TS 7 版本提示**：TypeScript 7 转向 Go 原生编译器，`target: es5`、`moduleResolution: node/node10/classic`、`baseUrl` 等旧配置不再支持，`types` 默认变为 `[]`、`rootDir` 默认 `./`；具体从哪个版本起生效、如何迁移，以官方说明为准（[TypeScript 原生编译器公告](https://devblogs.microsoft.com/typescript/typescript-native-port/)、[tsconfig 参考](https://www.typescriptlang.org/tsconfig)）。现代 Vite 项目保持 `ES2022`/`ESNext` + `moduleResolution: "Bundler"` 的方向，新建项目用 `tsc --init` 生成基线后按官方升级指南核对，不要把十年前老项目的 `tsconfig` 原样拷过来。

先补齐正文，使用 `{status:"quote", source:null, text:"申请入口"}`。保持 text 不变，只把 `source` 从 null 依次换成空串、空格和 F2。若漏掉 text，四次都失败，就判断不出是哪一项出了问题。若纯空格也应拒绝，字符串类型检查之后还要检查 trim 后的长度。用同一组输入核对下面的解析器。

<details>
<summary>按需展开 · 条件类型 + infer</summary>

```typescript
type IsString<T> = T extends string ? true : false;
type A = IsString<'hi'>;   // true
type B = IsString<42>;     // false

// infer：在条件类型里"抓"一个类型出来
type ReturnType<T> = T extends (...args: any[]) => infer R ? R : never;
type R = ReturnType<() => string>;   // string

// 提取数组元素
type ArrayElement<T> = T extends (infer U)[] ? U : never;
type N = ArrayElement<number[]>;     // number

// 提取 Promise 值
type Awaited<T> = T extends Promise<infer V> ? Awaited<V> : T;
```


**分布式条件类型**


```typescript
type ToArray<T> = T extends any ? T[] : never;
type R = ToArray<string | number>;
// = string[] | number[]（联合类型逐个分发）
```

</details>

<details>
<summary>按需展开 · Mapped Types + 内置工具类型</summary>

```typescript
// 自己写一个 Partial
type MyPartial<T> = { [K in keyof T]?: T[K] };

// 自己写一个 Readonly
type MyReadonly<T> = { readonly [K in keyof T]: T[K] };
```


**用内置工具类型表达字段变化**


| 工具 | 作用 |
|---|---|
| `Partial<T>` | 全部变可选 |
| `Required<T>` | 全部必填 |
| `Readonly<T>` | 全部只读 |
| `Pick<T, K>` | 挑出指定 key |
| `Omit<T, K>` | 排除指定 key |
| `Record<K, V>` | 字典 `{ [k: K]: V }` |
| `Exclude<T, U>` | 联合中去除 |
| `Extract<T, U>` | 联合中保留 |
| `NonNullable<T>` | 去掉 null/undefined |
| `ReturnType<T>` | 函数返回值类型 |
| `Parameters<T>` | 函数参数元组 |
| `Awaited<T>` | Promise 解包 |

```typescript
type User = { id: number; name: string; pwd: string };
type PublicUser = Omit<User, 'pwd'>;
type UserMap = Record<string, User>;
```

</details>

### 机制串讲 · 条件类型、infer、Mapped Types 是类型世界的函数式编程

看到条件类型 `T extends U ? X : Y` 和 infer，很多人以为要学一套全新的魔法符号，其实它们和 JS 代码里的三元表达式、解构赋值一一对应：`extends ? :` 就是 if 判断，用来检查类型形状是否符合条件；`infer R` 就是解构赋值里“把匹配到的这个部分起个名字存成变量”——比如从函数类型里把返回值部分提取出来命名 R。Mapped Types 里的 `[K in keyof T]` 则是对对象类型的每个键做遍历映射，`Partial<T>`、`Pick<T, K>`、`Readonly<T>` 全是用这几块积木拼出来的普通小函数。

把它们当成编程而不是背模板，“用内置工具类型表达字段变化”那几行就不需要死记：知道 Partial 的意思是“给每个属性加上 `?`，让它变成可选（键可以整个不出现）”，ReturnType 的意思是“infer 出函数类型的返回值部分”，工具类型一推就写出来。最后仍要守住那条底线：这些类型在编译后被完全擦掉，运行时接口返回什么、表单提交什么，都要靠 Zod 之类的运行时 schema 校验兜底——TS 类型保证代码自洽，schema 保证外部数据可信，两者缺一不可。

### 综合实战

1. 完成 [type-challenges](https://github.com/type-challenges/type-challenges) easy 全部（13 题）+ medium 5 题
2. 把第 37 课（模块系统与工程化）打包的 mini-lodash 全量类型化（10 个函数都要类型安全）
3. 写一个类型安全的 `pick(obj, ['a','b'])` —— 只能传 obj 里存在的 key

```typescript
function pick<T, K extends keyof T>(obj: T, keys: K[]): Pick<T, K> {
  const out = {} as Pick<T, K>;
  keys.forEach(k => out[k] = obj[k]);
  return out;
}
const u = { id: 1, name: 'a', age: 18 };
pick(u, ['id', 'name']);   // ✅
pick(u, ['xxx']);          // ❌
```

### 本课练习

1. 写 `DeepReadonly<T>` 让对象嵌套全部 readonly
2. 写 `DeepPartial<T>`
3. 写 `Get<O, P>`：`Get<{a:{b:1}}, 'a.b'>` = `1`
4. 用模板字面量实现一个 SQL 类型解析器（极简）

#### 参考：DeepReadonly

内置 `Readonly` 只管第一层，递归条件类型 `T[K] extends object` 让子对象继续调用 `DeepReadonly`，直到基本类型停下，故 `obj.a.b = 1` 也报错。注意两点：它只管编译期，运行时对象仍可改（要真锁死用 `Object.freeze`）；`extends object` 对数组和函数也为真，精细处理需加分支。

```typescript
type DeepReadonly<T> = {
  readonly [K in keyof T]: T[K] extends object ? DeepReadonly<T[K]> : T[K];
};
```

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 原理配套实验 · 动手实验

```bash
node examples/principles_web.mjs
node --test tests/test_web_principles.mjs
```

打开 `examples/principles_web.mjs`，找到状态批处理模拟 `simulateStateQueue(initial, updates)`：同一批次里传入三个常量（`simulateStateQueue(0, [1, 1, 1])`，对应三次 `setCount(count + 1)`）和三个函数（`simulateStateQueue(0, [c => c + 1, c => c + 1, c => c + 1])`），结果分别是 1 和 3，为什么不同？用“每次渲染都看到一份状态快照”解释。

### 专项练习 · 把协议错误和业务结果分开

第 20 课的 `POST /ask` 返回普通 JSON。用 `question` 作为请求字段，先检查 HTTP 状态，再读响应体。用空白问题触发的 422 是入参错误。相反，模型供应方返回 429 时，本仓库的服务台会把故障转换成 HTTP 200 的 `unavailable`，并保留 `rate_limited`。只判断 `response.ok` 会漏掉第二种情况。

下面的解析器对应 `examples/helpdesk.py` 当前返回的完整 Answer 结构。先校验，再只把界面需要的字段交给显示层。可在单独的 TypeScript 文件中运行。

```ts
type ErrorCode = "rate_limited" | "forbidden" | "timeout" | "invalid_output" | "upstream_error"
type Reply =
  | {status: "quote", source: string, text: string}
  | {status: "unknown"}
  | {status: "unavailable", error_code: ErrorCode, retryable: boolean}

function isErrorCode(x: unknown): x is ErrorCode {
  return x === "rate_limited" || x === "forbidden" || x === "timeout" ||
         x === "invalid_output" || x === "upstream_error"
}

function parseReply(value: unknown): Reply {
  if (!value || typeof value !== "object" || Array.isArray(value) ||
      !("status" in value) || !("source" in value) || !("text" in value) ||
      !("error_code" in value) || !("retryable" in value))
    throw Error("响应字段不完整")

  const {status, source, text, error_code, retryable} = value
  if (status === "quote" && typeof source === "string" && source.trim() &&
      typeof text === "string" && text.trim() && error_code === null && retryable === false)
    return {status, source, text}
  if (source !== null || text !== "") throw Error("无效的引用数据")
  if (status === "unknown" && error_code === null && retryable === false)
    return {status}
  if (status === "unavailable" && isErrorCode(error_code) && typeof retryable === "boolean")
    return {status, error_code, retryable}
  throw Error("状态与错误字段不匹配")
}

const sample = {
  status: "unavailable", source: null, text: "",
  error_code: "rate_limited", retryable: true
}
const reply = parseReply(sample)
if (reply.status === "unavailable") console.log(reply.error_code, reply.retryable)
```

这次应输出 `rate_limited true`。保留其他字段，只把状态改为 `quote`，解析应抛错。再把状态设为 `unknown`、错误码设为 null、可重试设为 false，才是一次有效的“无资料”。可以重试表示允许用户稍后再试，不能让页面立即无限循环重发。

`examples/principles_web.mjs` 里的 narrowReply 演示了另一种边界，允许省略某些字段，并拒绝未知字段。这里为了检查完整后端响应，要求五个字段都出现，并对状态组合做更严格的检查。接入项目时要与后端共同决定是否允许新增字段。

<details>
<summary>速查 · 模板字面量类型（用到再查）</summary>

```typescript
type Greet = `Hello, ${string}!`;
const g: Greet = 'Hello, World!';

// 大小写转换
type Upper = Uppercase<'abc'>;       // 'ABC'

// 路由参数提取（前缀用 ${string}: 匹配任意路径段，如 /post/:postId）
type ExtractParam<T> = T extends `${string}:${infer P}/${infer R}`
  ? P | ExtractParam<`/${R}`>
  : T extends `${string}:${infer P}` ? P : never;

type Params = ExtractParam<'/:userId/post/:postId'>;
// 'userId' | 'postId'
```

</details>

<details>
<summary>速查 · 装饰器（实验性 → Stage 3）（用到再查）</summary>

```typescript
function log(target: any, key: string, desc: PropertyDescriptor) {
  const orig = desc.value;
  desc.value = function (...args: any[]) {
    console.log(`call ${key}`, args);
    return orig.apply(this, args);
  };
}

class Api {
  @log
  get(id: number) { return { id }; }
}
```

> ⚠️ 旧装饰器需要 `experimentalDecorators: true`；TS 5+ 的新版规范不需要，但语法略有差异。

</details>

<details>
<summary>速查 · 常见错误（用到再查）</summary>

| 现象 | 原因 |
|---|---|
| `Object is possibly 'null'` | 必须 `?.` 或类型守卫 |
| `xx is of type 'unknown'` | 收窄后再用 |
| 类型死循环 | 递归没有终止条件 |
| as 强转后运行时崩 | as 只骗编译器，不改值 |
| 泛型推导不对 | 加约束 `<T extends ...>` |

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 💡 **本课目标**：从"会写 JS"升级到"写有类型的 JS"。让 IDE 当你的副驾驶，编译期发现 90% 的 bug。

**资源**

- [TS 中文手册](https://www.typescriptlang.org/zh/docs/)
- [Total TypeScript](https://www.totaltypescript.com/)（Matt Pocock）
- [type-challenges](https://github.com/type-challenges/type-challenges)
- 《Effective TypeScript》62 条建议

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 类型检查通过为什么运行时还会崩**

为什么接口返回的 JSON 需要用 Zod 等做运行时校验，而不能只写 interface？

**自测 2 · 联合类型怎么收窄**

写出一个带 kind 字段的判别联合，并说明 switch 为什么能自动收窄。

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 类型检查通过为什么运行时还会崩**

- 直觉：TS 类型在编译后被擦除，运行时不存在；它只检查代码内部一致性，不检查外部数据真实形状。
- 卡点：把 API 响应当成已校验；用 as 断言掩盖不确定。

**2. 联合类型怎么收窄**

- 直觉：typeof、instanceof、in、判别联合（共同的 kind 字段）能让编译器在分支里确定具体类型。
- 卡点：`as` 只是告诉编译器"相信我"，不做运行时检查；自定义类型守卫返回类型谓词。

</details>

**原理闭卷自测 · JavaScript 运行时与 TypeScript 类型边界**

1. 执行 `Promise.resolve().then(() => console.log(1)); console.log(2)`，输出顺序是什么？如果在 `then` 里再排入一个 `then`，第二个 `then` 会等下一个宏任务吗？
2. React 组件里 `setTimeout(() => setText(input), 1000)` 有什么坑？为什么 `input` 可能是旧值？
3. 后端接口字段已经从 `string` 改成了 `number`，前端写 `const r = raw as Reply` 能发现问题吗？TypeScript 为什么拦不住？
4. 为什么用 `AbortController.abort()` 后，最好仍保留请求序号或忽略过期响应的保护？

<details>
<summary>展开核对 · JavaScript 运行时与 TypeScript 类型边界 自测参考答案</summary>

1. 先输出 2 后输出 1；微任务在执行期间新加入的微任务会在当前轮继续排空，不等下一个宏任务。
2. 定时器回调闭包捕获的是创建那次渲染时的 `input` 变量绑定快照（1 秒后的新渲染不会改写这次渲染的旧作用域变量）。应在依赖里响应 `input` 变化并清理旧定时器，或从 ref 读最新值。
3. 不能；`as` 编译后完全擦除，没有运行时检查代码。只有运行时类型守卫或 schema 校验库能拦住脏数据。
4. 因为 abort 只是发出取消信号：若响应在 abort 前已经完成解析或底层请求没有响应 signal，旧的异步流程仍可能继续执行到 `setState`；序号门保证无论请求何时完成都不会覆盖更新的状态。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- TypeScript 类型在编译后被**擦除**，运行时不检查任何类型：`as Reply` 只是命令编译器闭嘴，不会验证 JSON 结构；来自网络/存储的数据必须用 `unknown` 接收并写运行时类型守卫（`narrowReply`）。
- 结构化类型（鸭子类型）：只要结构兼容就赋值成功，但对象字面量会触发多余属性检查；`unknown` 是安全顶层类型，使用前必须收窄，`any` 会关闭检查应避免。
- 联合类型用判别字段收窄（`if (reply.status === 'quote')`），`never` 用于穷尽检查（`switch` 漏分支时编译报错）；泛型用于保持输入输出类型关联，而非到处 `any`。
- 类型断言与类型守卫的差别是“编译期谎言 vs 运行时验证”；`satisfies` 校验表达式符合类型但不改变推断结果。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**自测 Checklist**

- [ ] tsconfig 关键字段全懂
- [ ] 知道 any/unknown/never 区别
- [ ] 写得出泛型函数 + 约束
- [ ] 用 infer 抓返回值类型
- [ ] 解释分布式条件类型
- [ ] 至少做完 type-challenges easy

</details>

## 本课验收

把 `{status:'quote',source:null}` 交给校验器，应报协议错误。另测 `unknown` 和 `unavailable`，两个状态应有不同提示。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

引用缺失应报告协议错误。合法的 unknown 表示确实没有资料，unavailable 表示本次服务不可用。三个输入分别渲染，避免把坏响应解释成“没有制度”。

</details>

**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。

```powershell
node --test tests/test_web_principles.mjs
```

## 阶段交付

交付可键盘操作的问答表单，用一份非法响应和一个乱序请求验证显示逻辑。

**面试追问**　换成 TypeScript 还能收到坏响应吗？用一条缺少来源的真实 JSON 演示静态类型与运行时校验的分工。

**跨课回炉自测（先闭卷作答，再展开核对）**

1. TypeScript 声明了 `{ source: string }`，页面却还是渲染了缺少来源的回答，TS 为什么没拦住？

2. 把方法 `f = obj.method` 摘出来传给按钮回调，与 `addEventListener` 后事件委托，两件事里 `this` 和 `event.target` 各看什么？

<details>
<summary>展开核对 · 跨课回炉自测参考思路</summary>

**1.** TS 类型在编译后擦除，`fetch` 回来的 JSON 在运行时只是 `unknown`。必须在边界用类型守卫或 Schema 校验窄化，静态类型只约束校验之后的内部代码。

**2.** 普通调用下非严格模式 `this` 指向全局对象、严格模式为 `undefined`；事件监听回调的 `this` 是绑定监听的那个元素，`event.target` 是最初触发的子节点，`currentTarget` 才是当前监听所在元素。

</details>

---

原作者 Karovia · [W09-TypeScript完全指南](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W09-TypeScript%E5%AE%8C%E5%85%A8%E6%8C%87%E5%8D%97.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./37-模块系统与工程化.md)　·　[主线目录](./index.md)　·　[下一课 · 39 CSS进阶与动画 →](./39-CSS进阶与动画.md)
