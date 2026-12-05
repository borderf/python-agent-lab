# W09 - TypeScript 完全指南 🛡️

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W09-TypeScript%E5%AE%8C%E5%85%A8%E6%8C%87%E5%8D%97.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“本节原理”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

> 💡 **本周目标**：从"会写 JS"升级到"写有类型的 JS"。让 IDE 当你的副驾驶，编译期发现 90% 的 bug。

---

## ❓ 一、为什么需要 TypeScript？

> 📖 **类比**：JS 像没有质检的小作坊——东西做出来才知道哪里不对。TS 是给生产线加传感器，每一道工序都帮你检查。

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

---

<!-- course-supplement: ❓ 一、为什么需要 TypeScript？ -->
### 本节原理 ❓ 一、为什么需要 TypeScript？

**编译检查能提前排除哪些情况**

将外部 JSON 声明成 User 并不会插入验证代码。检查器在有契约的程序内部传播类型，生成的 JavaScript 继续按运行时对象执行。getName(null) 的潜在问题可在 strictNullChecks 下发现，但任意网络值、竞态或错误金额公式仍需边界验证与行为测试。
<!-- /course-supplement -->

## ⚙️ 二、安装 + tsconfig.json

```bash
pnpm add -D typescript tsx
pnpm tsc --init   # 生成 tsconfig.json
```

### 关键字段

```json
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

---

<!-- course-supplement: ⚙️ 二、安装 + tsconfig.json -->
### 本节原理 ⚙️ 二、安装 + tsconfig

**编译目标与模块解析分别影响哪里**

target 决定语法降级范围，lib 决定可见 API 声明，不会自动给旧浏览器安装这些 API。module 决定输出的模块形态，moduleResolution 决定编译器怎样找导入。paths 别名只解决类型解析时不代表 Node 也认识同样路径，要使运行宿主或打包器遵守同一映射。
<!-- /course-supplement -->

## 🧱 三、基础类型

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

### any vs unknown

```typescript
let a: any = 1;
a.foo.bar();      // ✅ 能编译，运行可能炸

let u: unknown = 1;
u.foo;            // ❌ 编译错
if (typeof u === 'string') u.toUpperCase();  // ✅ 收窄后可用
```

> 💡 **能用 unknown 就别用 any**。`unknown` 强制你做类型判断，安全得多。

---

<!-- course-supplement: 🧱 三、基础类型 -->
### 本节原理 🧱 三、基础类型

**基础类型如何区分未知和任意**

unknown 要先检查再操作，any 允许大范围跳过检查。number 包含 NaN 与无穷，整数和金额范围仍需运行时约束。数组下标可能越界，noUncheckedIndexedAccess 将缺值风险反映到读取类型。把 null 与 undefined 是否允许写进字段契约，别只依赖默认值碰巧可用。
<!-- /course-supplement -->

## 🏷️ 四、枚举 enum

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

---

<!-- course-supplement: 🏷️ 四、枚举 enum -->
### 本节原理 🏷️ 四、枚举 enum

**枚举的运行时形态怎样影响接口**

普通 enum 通常生成运行时代码，数值枚举可有反向映射，字面量联合则只存在于类型分析。外部收到一个字符串仍要检查是否在允许集合。协议字段建议固定序列化值，成员改名或重排数值时要考虑已有数据库与调用者。
<!-- /course-supplement -->

## ➕ 五、联合 | 与交叉 &

```typescript
type ID = string | number;        // 联合：是其中之一
type Admin = User & { role: 'admin' };  // 交叉：两个都满足

function format(id: ID) {
  if (typeof id === 'string') return id.trim();
  return id.toFixed(2);
}
```

---

<!-- course-supplement: ➕ 五、联合 | 与交叉 & -->
### 本节原理 ➕ 五、联合 | 与交叉 &

**联合和交叉如何组合允许值**

A | B 允许任一成员，只有两边都支持的操作可直接使用。A & B 要同时满足两种约束，两个同名字段分别要求 string 与 number 就不可能提供普通有效值。先画每种成员允许的对象，再判断组合是否扩大还是缩小集合。

#### 从可构造的值推导联合与交叉

设 `A = {kind:"ready"; value:number}`，`B = {kind:"error"; message:string}`。联合 `A | B` 包含两种形状，读取 value 前要先确认 kind。若交叉 `A & B`，同一个 kind 要同时等于 ready 和 error，无普通对象能满足，矛盾判别字段会使结果收敛为 never。

```ts
type Ready = { kind: "ready"; value: number };
type Failed = { kind: "error"; message: string };
type Outcome = Ready | Failed;

function describe(result: Outcome): string {
  if (result.kind === "ready") {
    return result.value.toFixed(2);
  }
  return result.message;
}

// @ts-expect-error The ready member requires its value field.
const incomplete: Outcome = { kind: "ready" };
```

这里检查的是两个字段的相关关系。改成 kind、value、message 都可选，会接受“既没有值也没有错误”等组合。创建状态时约束完整形状，消费者才可以通过一个判别字段安全走到相应分支。
<!-- /course-supplement -->

## 🔍 六、类型守卫（缩窄）

```typescript
// 1. typeof
if (typeof x === 'string') { /* x: string */ }

// 2. instanceof
if (err instanceof Error) { err.message; }

// 3. in
if ('age' in user) { user.age; }

// 4. 自定义守卫（最强大）
function isCat(a: Cat | Dog): a is Cat {
  return (a as Cat).meow !== undefined;
}
```

---

<!-- course-supplement: 🔍 六、类型守卫（缩窄） -->
### 本节原理 🔍 六、类型守卫（缩窄）

**收窄为什么依赖可达分支**

检查 kind === "done" 后，编译器保留满足字面量条件的成员。提前 return 会让对应成员无法到达后续代码；重新赋值又改变此处的流类型。自定义 x is User 是程序员的承诺，错误实现也能误导检查器，所以验证器要用坏样本独立核对。
<!-- /course-supplement -->

## 📐 七、interface vs type

| 维度 | interface | type |
|---|---|---|
| 对象/类形状 | ✅ | ✅ |
| 联合/交叉/字面量 | ❌ | ✅ |
| 重复声明合并 | ✅ | ❌ |
| 继承 | extends | & |
| 性能（编译） | 略快 | 略慢 |

```typescript
interface User { name: string }
interface User { age: number }   // 自动合并
// 等价于 { name: string; age: number }

type Status = 'a' | 'b';         // type 才能写联合
```

**经验法则**：

- **库的公开 API** → interface（用户可扩展）
- **内部工具类型 / 联合 / 工具组合** → type

---

<!-- course-supplement: 📐 七、interface vs type -->
### 本节原理 📐 七、interface vs type

**结构类型怎样判断兼容性**

一个值只要具备目标需要的结构，通常可赋给对应接口。对象字面量的额外属性检查更严格，并非任意对象都禁止附加字段。interface 可声明合并，type 可表示联合等表达式。选择应依据扩展与组合需求，真实接口字段仍由运行时契约约束。
<!-- /course-supplement -->

## 🧬 八、泛型 Generics（核心！）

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

### 实战：类型安全 EventEmitter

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

---

<!-- course-supplement: 🧬 八、泛型 Generics（核心！） -->
### 本节原理 🧬 八、泛型 Generics（核心！）

**泛型如何保留两个位置的对应**

`identity<T>(x:T):T` 让返回类型沿实参流转。若写成 unknown 输入和 unknown 输出，信息会丢失。约束 `T extends {id:string}` 允许函数安全读 id，却不允许凭空构造任意 T。函数若自己返回 `{id:"A"}`，无法保证调用者原本还要求哪些额外字段。

#### 约束为什么不能让实现构造任意子类型

```ts
function preserve<T extends { id: string }>(input: T): T {
  return input;
}

const withTitle = preserve({ id: "A", title: "Policy" });
const title: string = withTitle.title;

function invent<T extends { id: string }>(): T {
  // @ts-expect-error T could require additional fields such as title.
  return { id: "A" };
}
```

调用 preserve 时，T 可以被推断为含 id 和 title 的结构，返回输入就保留了这份结构。invent 的调用方也可以选同一个 T，但实现只造了 id，缺少 title。extends 只允许实现使用约束保证的成员，无法把约束本身当成每个可能 T 的完整实例。

若算法会返回新形状，应该声明真实的新形状，或者让调用方提供能构造 T 的工厂。用类型断言强行压过这个错误，会把缺字段风险推到执行时。
<!-- /course-supplement -->

## 📞 九、函数重载

```typescript
function fn(x: string): string;
function fn(x: number): number;
function fn(x: any): any { return x; }

fn('hi');   // string
fn(42);     // number
```

---

<!-- course-supplement: 📞 九、函数重载 -->
### 本节原理 📞 九、函数重载

**重载签名与实现为何要一起核验**

调用点按公开重载推断参数和返回值，实现签名必须能接住所有公开组合。运行时仍是同一个函数体，需要按实参检查分支。只有几个重载并不自动让实现知道该执行哪个分支，使用联合变量调用时还要确认有合适的签名覆盖它。
<!-- /course-supplement -->

## 🤯 十、条件类型 + infer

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

### 分布式条件类型

```typescript
type ToArray<T> = T extends any ? T[] : never;
type R = ToArray<string | number>;
// = string[] | number[]（联合类型逐个分发）
```

---

<!-- course-supplement: 🤯 十、条件类型 + infer -->
### 本节原理 🤯 十、条件类型 + infer

**条件类型在哪一步分发**

T extends U ? X : Y 在 T 是裸类型参数时对联合逐项分发。对 string | number 分别判断后再合并，和一次判断整个联合不同。用 [T] extends [U] 包起来可以抑制分发。infer 提取被匹配结构中的类型，失败分支应明确给 never 或其他结果。

#### 把分发条件类型展开成两次判断

```ts
type Each<T> = T extends string ? "text" : "other";
type Whole<T> = [T] extends [string] ? "text" : "other";

const textCase: Each<string | number> = "text";
const otherCase: Each<string | number> = "other";
const wholeCase: Whole<string | number> = "other";

// @ts-expect-error The whole union is not assignable to string.
const impossibleWhole: Whole<string | number> = "text";

type Item<T> = T extends readonly (infer U)[] ? U : never;
const item: Item<readonly number[]> = 3;
```

Each 接收到联合时，裸参数 T 分别替换成 string 和 number，得到 text 与 other 再合并。Whole 的检查对象是含 T 的元组，整体联合无法完全赋给 string，于是只有 other。infer U 在匹配数组结构成功的分支中取得元素类型，输入换为 string 时匹配失败得到 never。先做这个逐项代入，再读嵌套条件，容易辨认条件是在判断一个成员还是整个集合。
<!-- /course-supplement -->

## 📝 十一、模板字面量类型

```typescript
type Greet = `Hello, ${string}!`;
const g: Greet = 'Hello, World!';

// 大小写转换
type Upper = Uppercase<'abc'>;       // 'ABC'

// 路由参数提取
type ExtractParam<T> = T extends `/:${infer P}/${infer R}`
  ? P | ExtractParam<`/${R}`>
  : T extends `/:${infer P}` ? P : never;

type Params = ExtractParam<'/:userId/post/:postId'>;
// 'userId' | 'postId'
```

---

<!-- course-supplement: 📝 十一、模板字面量类型 -->
### 本节原理 📝 十一、模板字面量类型

**模板类型怎样描述字符串集合**

类型层模板如 `event:${Name}` 能描述允许的拼接形式，输入字符串仍需解析。两个包含多个成员的联合相拼会形成组合，成员数按组合增长。外部协议最好验证完整字符串和分隔符转义，避免把有类型的本地生成器误当所有外部输入的保证。
<!-- /course-supplement -->

## 🔧 十二、Mapped Types + 内置工具类型

```typescript
// 自己写一个 Partial
type MyPartial<T> = { [K in keyof T]?: T[K] };

// 自己写一个 Readonly
type MyReadonly<T> = { readonly [K in keyof T]: T[K] };
```

### 内置必背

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

---

<!-- course-supplement: 🔧 十二、Mapped Types + 内置工具类型 -->
### 本节原理 🔧 十二、Mapped Types + 内置工具类型

**映射类型怎样按键改变约束**

Partial 把字段变可选，Readonly 限制类型层的赋值，均不会深冻结运行对象。keyof 得到可用键的联合，T[K] 将该键和取值类型连起来。部分更新还要定义 undefined、null 和缺字段的不同含义，不能用 Partial 自动确定业务语义。
<!-- /course-supplement -->

## 🎀 十三、装饰器（实验性 → Stage 3）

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

---

<!-- course-supplement: 🎀 十三、装饰器（实验性 → Stage 3） -->
### 本节原理 🎀 十三、装饰器（实验性 → Stage 3）

**装饰器模型为何要明确是哪一套**

TypeScript 的较新标准装饰器和 experimentalDecorators 旧模型有不同签名、初始化与元数据兼容性。库要求哪一套必须按配置与其版本核对。标准装饰器可以通过上下文安排初始化器，不能把旧 emitDecoratorMetadata 的行为套过来。[TypeScript 装饰器版本说明](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-0.html#decorators)
<!-- /course-supplement -->

## 🏋️ 十四、综合实战

1. 完成 [type-challenges](https://github.com/type-challenges/type-challenges) easy 全部（13 题）+ medium 5 题
2. 把 W8 的 mini-lodash 全量类型化（10 个函数都要类型安全）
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

---

<!-- course-supplement: 🏋️ 十四、综合实战 -->
### 本节原理 🏋️ 十四、综合实战

**全栈类型怎样穿过实际网络边界**

把后端固定响应样本交给前端解析器，先验证 unknown 再转成内部类型。让一个字段缺失、日期过期、响应乱序，分别核对验证、业务和状态更新。共享声明减少重复，但两端一起写错仍需独立样本发现。
<!-- /course-supplement -->

## 📝 本周练习

1. 写 `DeepReadonly<T>` 让对象嵌套全部 readonly
2. 写 `DeepPartial<T>`
3. 写 `Get<O, P>`：`Get<{a:{b:1}}, 'a.b'>` = `1`
4. 用模板字面量实现一个 SQL 类型解析器（极简）

### 参考：DeepReadonly

```typescript
type DeepReadonly<T> = {
  readonly [K in keyof T]: T[K] extends object ? DeepReadonly<T[K]> : T[K];
};
```

---

## ✅ 自测 Checklist

- [ ] tsconfig 关键字段全懂
- [ ] 知道 any/unknown/never 区别
- [ ] 写得出泛型函数 + 约束
- [ ] 用 infer 抓返回值类型
- [ ] 解释分布式条件类型
- [ ] 至少做完 type-challenges easy

---

## 🐛 常见错误

| 现象 | 原因 |
|---|---|
| `Object is possibly 'null'` | 必须 `?.` 或类型守卫 |
| `xx is of type 'unknown'` | 收窄后再用 |
| 类型死循环 | 递归没有终止条件 |
| as 强转后运行时崩 | as 只骗编译器，不改值 |
| 泛型推导不对 | 加约束 `<T extends ...>` |

---

## 📚 资源

- [TS 中文手册](https://www.typescriptlang.org/zh/docs/)
- [Total TypeScript](https://www.totaltypescript.com/)（Matt Pocock）
- [type-challenges](https://github.com/type-challenges/type-challenges)
- 《Effective TypeScript》62 条建议

> 🎯 **下周预告**：W10 V8 引擎与性能优化——揭秘 JS 是怎么被"跑快"的。第 02 章压轴！
