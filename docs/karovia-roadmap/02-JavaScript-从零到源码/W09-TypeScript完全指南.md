# W09 - TypeScript 完全指南 🛡️

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W09-TypeScript%E5%AE%8C%E5%85%A8%E6%8C%87%E5%8D%97.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“原理深挖”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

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
### 原理深挖 1 · 类型在编译期：擦除与运行时边界

**问题**：上面 `getName(user: { name: string } | null)` 用了 `?.` 就说"强制处理 null"，可类型注解写在 `.ts` 里，浏览器跑的却是 `.js`——那些 `: string`、`| null` 到底去哪了？既然编译器查过了，为什么 `JSON.parse` 回来的数据仍可能让程序崩？

**机制推导**：先分清两个时刻。**编译期** `tsc` 读你的源码，把每个表达式标注上类型，再依据声明、赋值和控制流判断"这个操作对这类值是否适用"；**运行期**引擎只执行擦除类型后的 JavaScript。接口、类型别名、参数注解、返回注解都只活在编译期，生成 `.js` 时被删掉，这叫**类型擦除**。所以运行时根本没有 `User` 这个类型可供 `typeof` 判断，引擎手里只有值本身。

由此推出关键结论：类型检查证明的是"在你写出的代码里，值的可能类型彼此兼容"，不是"网络另一端一定送来这个结构"。`as User` 是**断言**，只把编译器的看法改成 User，不插入任何校验、也不转换值；`JSON.parse('{"answer":20}')` 得到的 `answer` 仍是数字 20，断言成 `{ answer: string }` 后 `typeof` 依旧是 `number`。要真正拦住坏数据，必须在运行时用**类型守卫**检查结构，守卫返回 `true` 才把 `unknown` 收窄成可信类型。

`strictNullChecks` 能在编译期逼你处理已知的 `User | null`，但它管不到外部输入。合理边界是：外部值先当 `unknown`，逐层校验形状、取值、业务约束，再把结论交给内部类型系统传播。编译通过只意味着"当前配置和可见信息下没发现类型冲突"，竞态、金额公式、授权仍要单独推理。上文"90%""38%"没有可复核来源，不作为量化选型依据。

**对照实验**：把"断言不改值"和"守卫真检查"分开钉住。先预测输出再运行。

```typescript
function assert(cond: boolean): void { if (!cond) throw new Error("assert"); }

// 断言只改变编译器的看法，不改变值
const raw: unknown = JSON.parse('{"answer":20}');
const guessed = raw as { answer: string };
console.log(typeof guessed.answer, guessed.answer);

// 守卫在运行时真正检查结构
function isAnswer(v: unknown): v is { answer: string } {
  return typeof v === "object" && v !== null &&
    "answer" in v && typeof v.answer === "string";
}
console.log(isAnswer(raw));
assert(!isAnswer(raw));

// 类型层性质，tsc 编译期验证：strictNullChecks 拒绝未收窄的 null 访问
function getName(user: { name: string } | null): string {
  // @ts-expect-error user 可能为 null，必须先收窄
  return user.name.toUpperCase();
}
console.log(getName({ name: "tom" }));
```

```text
number 20
false
TOM
```

第一行证明断言没把数字 20 变成字符串；第二行证明守卫真的拒绝了坏结构；`getName` 里的 `@ts-expect-error` 是类型层性质（strict 下 `tsc` 报错），运行时传入合法对象仍输出 `TOM`。

**边界与常见误解**：不要把"编译通过"当成"运行不会错"——擦除后类型不提供任何运行时保护。`as` 不是解析函数，`JSON.parse` 抛语法错误也不代表业务结构正确。`any` 会关闭检查并传染给下游，不正确的 `.d.ts` 声明同样削弱结论。[TypeScript Handbook: Everyday Types](https://www.typescriptlang.org/docs/handbook/2/everyday-types.html)

**对应基础知识**：对应本章深入精讲〈类型只在编译期：TypeScript 的边界〉（TS01 · 2.1 先编译再运行、2.3 `any`/`unknown` 与守卫、3.1 类型检查发生在运行之前）；结构化形状匹配见 TS01 · 2.2。

### 深入精讲：类型只在编译期：TypeScript 的边界

<!-- lesson-begin: typescript-book-01 -->

#### TS01 · 1. 学习目标与前置知识

能解释为什么TypeScript类型检查通过，收到真实JSON后仍可能报错；会先把外部数据当作`unknown`，检查它确实符合要求后再使用。前置：会一种后端语言，能读JSON；不要求JavaScript精通。

**本章从这里开始：** 后端返回一段 JSON，TypeScript 说它是 `Answer`，浏览器却可能收到 `null`、字段缺失或类型不同。类型检查通过了，为什么运行时仍会崩？这一章先建立“类型在编译期、值在运行时”的边界。

#### TS01 · 2. 基础知识讲解

##### TS01 · 2.1 TypeScript 先编译，再运行

`.ts` 文件需要转译后才能作为普通 JavaScript 运行。`tsc` 负责检查类型；配置输出时，它把类型擦除并生成 `.js`（`noEmit: true` 时只检查）。运行时看到的是 JavaScript，类型注解、`interface`、`type` 都不存在。

```ts
interface Citation {
  readonly sourceId: string;
  readonly quote: string;
}

function formatCitation(citation: Citation): string {
  return `${citation.sourceId}: ${citation.quote}`;
}

console.log(formatCitation({ sourceId: "policy-a", quote: "20%" }));
```

编译后的 JavaScript 大致是：

```js
function formatCitation(citation) {
  return `${citation.sourceId}: ${citation.quote}`;
}
```

`Citation` 没有进入运行时。调用方传 `{ sourceId: 1, quote: null }` 时，`tsc` 会报错；但如果数据来自 `JSON.parse`、网络或 `localStorage`，编译器看不到真实值，必须在运行时检查。

`tsconfig.json` 决定检查严格程度。学习阶段至少打开：

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "NodeNext",
    "moduleResolution": "NodeNext",
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "noEmit": true
  }
}
```

`strict` 打开 `strictNullChecks`、`noImplicitAny` 等一组检查；`noUncheckedIndexedAccess` 让 `array[0]` 可能是 `undefined`；`exactOptionalPropertyTypes` 区分“没有这个属性”和“属性值是 undefined”。先用 `pnpm exec tsc --noEmit` 只检查，不产出文件。

##### TS01 · 2.2 结构化类型：形状匹配就能赋值

TypeScript 主要按形状比较，不要求 `implements`：

```ts
type HasId = { id: string };
type Order = { id: string; amountCents: number };

const order: Order = { id: "A", amountCents: 1990 };
const withId: HasId = order; // 多出的字段可以赋值给更窄的形状
```

这带来灵活性，也带来误判：一个对象“看起来像”订单，不代表它的金额、状态和来源已经可信。结构类型只描述形状，不描述业务不变量。

反过来，`Order` 需要的字段少了会报错：

```ts
const incomplete: Order = { id: "B" }; // 缺少 amountCents
```

对象字面量还会触发“多余属性检查”，但把对象先赋给变量再传入，检查会放松。不要依赖多余属性检查来验证外部数据。

把 JSON 样例 `{ question: '限额是多少', tenantId: 'demo' }` 先存进变量，再传给只要求 `question` 的函数。结构满足要求时，变量可以传入，运行时对象仍保留 `tenantId`。改成直接传这个对象字面量，编译器会报告额外属性。要控制哪些字段能过边界，应在运行时校验或重新构造对象。[TypeScript 额外属性检查](https://www.typescriptlang.org/docs/handbook/2/objects.html#excess-property-checks)

##### TS01 · 2.3 `any`、`unknown` 与类型守卫

`any` 关闭检查，值可以随意使用；`unknown` 表示“现在不知道”，使用前必须收窄。外部输入应该先进入 `unknown`，再通过守卫变成可信类型。

```ts
function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isAnswer(value: unknown): value is {
  answer: string;
  citations: { sourceId: string; quote: string }[];
  needsReview: boolean;
} {
  if (!isRecord(value)) return false;
  return (
    typeof value.answer === "string" &&
    value.answer.trim().length > 0 &&
    Array.isArray(value.citations) &&
    value.citations.every((item) =>
      isRecord(item) &&
      typeof item.sourceId === "string" && item.sourceId.trim().length > 0 &&
      typeof item.quote === "string" && item.quote.trim().length > 0
    ) &&
    typeof value.needsReview === "boolean"
  );
}
```

`value is T` 是用户定义类型守卫。守卫返回 `true` 时，调用方在分支内获得 `T` 的类型；返回 `false` 时不应假定字段存在。`typeof` 能收窄原始类型，`in` 能检查属性，`instanceof` 只对类等运行时构造器可靠；JSON 对象不是类实例。

`as` 是断言，不是转换：它只告诉编译器“相信我”，不会在运行时检查，也不会改变值。`as Answer` 用在外部输入上，等于把校验责任丢掉。

##### TS01 · 2.4 `type` 与 `interface` 的选择

两者都能描述对象形状。日常规则：

- 需要联合、交叉、映射、条件类型时用 `type`；
- 需要声明合并时用 `interface`；两者都能被类实现，这不是选 `interface` 的充分理由；
- 同一项目不要为同一形状同时维护两份。

```ts
// Citation 沿用本章开头的 interface；这里只演示 type 描述 Answer。
type Answer = {
  answer: string;
  citations: Citation[];
  needsReview: boolean;
};
```

`readonly` 只阻止通过该类型重新赋值属性，不冻结对象，也不阻止数组内容变化；运行时仍可能被其他引用修改。

##### TS01 · 2.5 类型注解、守卫与断言是三种不同操作

先把三者放在一起看：注解写给编译器，守卫在运行时检查并收窄，断言只改变编译器对值的看法。

| 写法 | 运行时是否检查 | 适用位置 | 失败时发生什么 |
| --- | --- | --- | --- |
| `const value: Answer = input` | 否 | `input` 已是可信的 `Answer` | 类型不兼容时编译失败；若靠断言绕过，运行时可能崩 |
| `if (isAnswer(value)) value.answer` | 是，执行 `isAnswer` | 外部 `unknown` 进入内部契约前 | 守卫返回 `false`，分支内不能使用 `Answer` 字段 |
| `value as Answer` | 否 | 已有独立证据、且没有更安全写法的少数场景 | 编译器不再报错，值本身完全不变 |

```ts
const raw: unknown = JSON.parse('{"answer":20}');
if (isAnswer(raw)) {
  console.log(raw.answer);
} else {
  console.log("格式不合法");
}

const guessed = raw as Answer; // 没有运行检查
console.log(guessed.answer);   // 编译通过；运行时输出 20
```

编译过程：在严格配置下运行 `pnpm exec tsc --noEmit`，成功时没有输出；若把 `raw.answer` 写在守卫之外，会得到“`raw` 的类型为 `unknown`”的编译错误。上述两处 `console.log` 的**预期运行输出**分别是 `格式不合法` 和 `20`：第二行恰好证明断言没有把数字 `20` 转换成字符串。

常见错误：把 `as` 当成解析函数；只写 `value is Answer` 却返回 `true`；或认为 `JSON.parse` 抛出的语法错误能证明 JSON 的业务结构正确。`JSON.parse("20")` 完全可以成功，但仍不是 `Answer`。

#### TS01 · 3. 原理讲解与推导

##### TS01 · 3.1 类型检查发生在运行之前

TypeScript 检查的是“在当前代码里，值的可能类型是否兼容”，不是“运行时一定收到这个类型”。编译器无法知道网络返回什么，也无法阻止别的进程写数据库。因此：

- 内部函数之间可以用类型契约；
- 外部边界必须把 `unknown` 变成已验证值；
- `JSON.parse` 的返回类型是 `any`，应立刻当作 `unknown` 处理。

```ts
const raws: unknown = JSON.parse('{"answer":"20%","citations":[],"needsReview":true}');
if (!isAnswer(raws)) throw new Error("回答格式不合法");
const answer = raws; // 这里才是 Answer
```

如果直接把 `JSON.parse(text) as Answer`，编译器会满意，运行时仍可能拿到 `null`。这是本章最重要的边界。

##### TS01 · 3.2 类型擦除带来两个后果

第一，运行时没有类型信息，不能靠 `typeof value === "Answer"` 判断业务类型；只能检查结构、字段和值。第二，类型不会自动生成文档或校验器，二者要单独维护，最好由同一份 schema 生成。

##### TS01 · 3.3 类型系统的能力边界

TypeScript 能检查：属性是否存在、类型是否兼容、联合是否穷尽、泛型约束是否满足。它不能检查：字符串是否是合法日期、金额是否与原文一致、用户是否有权限、外部服务是否真的返回了这个结构。这些属于运行时和业务规则。

##### TS01 · 3.4 三个严格选项分别拦住哪种疏漏

| 选项 | 被拒绝的代码 | 编译器关注点 |
| --- | --- | --- |
| `strictNullChecks`（随 `strict` 打开） | `const text: string = maybeText`，而 `maybeText: string \| undefined` | 空值是否进入不许为空的位置 |
| `noUncheckedIndexedAccess` | `const first: string = names[0]` | 下标可能越界，读取结果含 `undefined` |
| `exactOptionalPropertyTypes` | `const doc: Document = { id: "D1", deletedAt: null, title: undefined }`，其中 `title?: string` | 可选属性“不存在”不等于“显式等于 undefined” |

```ts
const names = ["A", "B"];
const first = names[0]; // string | undefined
if (first !== undefined) console.log(first.toUpperCase());
```

执行过程：先运行 `pnpm exec tsc --noEmit` 检查，再把同一文件用 `pnpm exec tsc` 在允许产出的配置中转译，最后用 Node 运行生成的 `.js`。成功检查通常没有终端输出；上面的小程序**预期运行输出**为 `A`。不要只看编辑器里的绿色标记，命令行检查使用的 `tsconfig` 和文件范围可能不同。

##### TS01 · 结构相同的两个 ID 能否互换

两个参数都声明为 string，编译器就允许把用户 ID 传给资料查询。可用含有不同判别字段的对象表达两类 ID，并在可信解析入口创建它们。这样编译器能检查应用内的传递关系。网络上收到的字符串仍要先按接口契约验证，编译期关系不会替你查询对象归属。

#### TS01 · 4. 示例与逐步走查

下面把一个“后端回答”从 `unknown` 收窄成可信对象，并保持错误可定位：

```ts
// 复用本章 2.4 的 Citation/Answer；这里只补运行时守卫。
function isCitation(value: unknown): value is Citation {
  return (
    isRecord(value) &&
    typeof value.sourceId === "string" &&
    value.sourceId.length > 0 &&
    typeof value.quote === "string" &&
    value.quote.length > 0
  );
}

function parseAnswer(value: unknown): Answer {
  if (!isRecord(value)) throw new Error("回答必须是对象");
  const { answer, citations, needsReview } = value;
  if (typeof answer !== "string" || !answer.trim()) {
    throw new Error("answer 不能为空");
  }
  if (!Array.isArray(citations) || !citations.every(isCitation)) {
    throw new Error("citations 格式不合法");
  }
  if (typeof needsReview !== "boolean") {
    throw new Error("needsReview 必须是布尔值");
  }
  if (citations.length === 0 && !needsReview) {
    throw new Error("没有引用时必须标记待复核");
  }
  return { answer, citations, needsReview };
}
```

逐步解释：

1. `isRecord` 排除 `null` 和数组，保证后续能按字符串键读取。
2. `isCitation` 检查每个引用；`every` 在遇到第一个 `false` 时返回 `false`，不会访问不存在的字段。
3. 先检查类型，再检查业务规则“无引用必须待复核”；类型系统和业务规则是两层。
4. 返回新对象，不把原对象直接断言成 `Answer`。

尝试把 `parseAnswer(JSON.parse('null'))`、`parseAnswer({answer:"20%",citations:[],needsReview:false})` 和缺字段的输入分别运行，记录错误发生在哪一层。再把 `needsReview` 改成字符串 `"false"`，确认它被拒绝，而不是被当成真值。

同一函数的三种调用形式与**预期结果**：

| 调用 | 预期结果 |
| --- | --- |
| `parseAnswer({ answer: "20%", citations: [], needsReview: true })` | 成功，返回新对象 |
| `parseAnswer({ answer: "20%", citations: [], needsReview: false })` | 抛出 `没有引用时必须标记待复核` |
| `parseAnswer({ answer: 20, citations: [], needsReview: true })` | 抛出 `answer 不能为空`，数字不会被转成字符串 |

```text
Error: 没有引用时必须标记待复核
    at parseAnswer (...)
```

`(...)` 表示调用栈位置随文件而变。复现时先确认这些函数和 `Citation`/`Answer` 在同一作用域，执行 `pnpm exec tsc --noEmit`，再运行转译产物；不要直接让 Node 执行带类型注解的 `.ts`。

#### TS01 · 5. 练习

##### TS01 · 练习一：跟写

为 `Citation` 写 `isCitation`，覆盖 `sourceId` 为空、`quote` 不是字符串、多余字段三种输入。多余字段是否允许由契约决定，不接受“TypeScript 没报错”作为理由。

##### TS01 · 练习二：改造

把 `parseAnswer` 改为返回 `Result<Answer, string>`，不抛异常；调用方必须处理 `ok: false`。保留原有错误信息，不把不同失败压成一个 `"invalid"`。

##### TS01 · 练习三：独立

写一个 `parsePage<T>(value: unknown, parseItem: (item: unknown) => T): { items: T[]; nextCursor: string | null }`。要求 `value` 必须是对象，`items` 必须是数组，`nextCursor` 必须是字符串或 `null`；坏输入给出具体字段。

#### TS01 · 6. 验收与自测

**行为验收：** `pnpm exec tsc --noEmit` 通过；三类坏输入分别被拒绝；合法输入得到新对象；错误信息能指出字段。

**原理验收：** 能解释类型擦除、结构化类型和 `as` 的风险；能举一个“编译通过但运行失败”的输入，并说明运行时守卫在哪一步拦住它。

##### TS01 · 6.1 先预测，再查看解释

`const value: unknown = JSON.parse('{"answer":"20%"}'); if (typeof value === "object" && value !== null) { console.log(value.answer) }` 为什么仍可能报错或得到 `undefined`？

<details>
<summary>完成预测后查看解释</summary>

`typeof value === "object"` 只排除原始类型，`value` 仍是 `object` 或 `null`（已排除），但 TypeScript 不会因此知道它有 `answer` 字段。需要 `isRecord` 或 `"answer" in value` 进一步收窄；即使字段存在，也要检查它是不是非空字符串。

</details>

#### TS01 · 7. 面试问答与参考回答

**问：TypeScript 的类型在运行时存在吗？**

不存在。类型在编译后被擦除，运行时是 JavaScript。类型检查只覆盖编译期能看到的代码；网络、文件、数据库和用户输入必须运行时校验。

**问：`any` 和 `unknown` 有什么区别？**

`any` 关闭检查，可以随意读写；`unknown` 要求先收窄再使用。外部输入应进入 `unknown`，通过类型守卫变成可信类型，而不是用 `as` 跳过检查。

**问：结构化类型有什么风险？**

形状匹配不代表业务不变量成立。一个对象字段齐全，仍可能是旧版本、空字符串或伪造来源；结构类型只保证编译期形状，业务规则要另测。

#### TS01 · 8. 本章小结与参考

##### TS01 · 8.1 一页知识地图

**本章主问题：** 类型检查都通过了，为什么网络返回的 JSON 仍可能在运行时崩？

**一条主线：**

```text
类型标注 → tsc 检查后擦除 → 外部值先收进 unknown → 类型守卫收窄 → 可信的 Answer
```

**三个关键词：** 擦除、结构化类型、类型守卫。擦除说明类型不是运行时证据，结构化类型只比形状、不比业务事实，类型守卫负责把 unknown 变成可用的值。

**最容易错：**

- 用 `as Answer` 接 `JSON.parse` 的结果：断言只让编译器闭嘴，运行时不检查任何字段。
- 以为 `typeof value === "object"` 就能读 `value.answer`，忘了 `null`、数组和缺失字段。
- 把 `readonly` 当运行时冻结，或认为形状匹配就等于金额、状态和来源可信。
- 关掉 `strict`、`noUncheckedIndexedAccess`、`exactOptionalPropertyTypes`，把边界问题留到运行时。

**与前后章：** 上一章（导读）给出 DocPilot 场景与 `pnpm typecheck` 的读法；下一章需要本章结论——类型只约束代码内部——才能把任务状态写成字面量联合。

**学完应能：**

- 用 `unknown` 加 `isAnswer` 把一段 `JSON.parse` 结果收窄成 `Answer`，坏输入报出具体字段；
- 举出一个“编译通过、运行失败”的输入，并指出守卫在哪一步拦住它；
- 解释 `interface`/`type`、`readonly` 和结构化类型各保证什么、不保证什么；
- 在开启 strict 的配置下用 `pnpm exec tsc --noEmit` 复现一次边界错误。

##### TS01 · 8.2 参考与后续学习

参考：[TypeScript Handbook: Everyday Types](https://www.typescriptlang.org/docs/handbook/2/everyday-types.html)、[Narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html)、[tsconfig strict](https://www.typescriptlang.org/tsconfig#strict)。

<!-- lesson-end -->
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
### 原理深挖 2 · tsconfig：检查范围、严格度与目标环境

**问题**：上面把 `target`、`lib`、`strict`、`noUncheckedIndexedAccess` 一股脑列进 `tsconfig.json`，可它们各管什么？为什么开了 `lib: ["DOM"]` 在 Node 里跑 `document` 还是 undefined？为什么编辑器不报红，命令行 `tsc` 却报错？

**机制推导**：tsconfig 同时规定三件独立的事。**检查范围**由 `include`/`files` 决定哪些文件进入编译，不在范围内的文件根本不查；**严格度**由 `strict` 及一组独立开关决定查得多细；**目标环境**由 `target`（输出语法层级）、`lib`（可见的环境类型声明）、`module`/`moduleResolution`（模块加载规则）决定。三者互不替代：`lib` 只是给编译器一份"环境里有哪些全局"的声明清单，不会往运行时注入任何能力。

由此推出两个常见困惑的答案。其一，`lib: ["DOM"]` 让编译器"相信"有 `document`，于是 `document.title` 不报错，但 Node 运行时根本没有 `document`，擦除后访问的就是 undefined——类型声明不等于运行时存在。其二，`target: "ES5"` 只把新语法降级，不会给旧引擎补上 `Array.prototype.at` 这类新方法；较新类型声明也不自动安装相应运行时能力，polyfill 要另外提供。

严格度里 `strict` 打开 `strictNullChecks`、`noImplicitAny` 等一组检查，但索引访问和可选属性还有独立开关：`noUncheckedIndexedAccess` 让 `arr[0]` 的类型显式含 `undefined`，`exactOptionalPropertyTypes` 区分"没有这个属性"和"属性值是 undefined"。还要记住检查、转译、执行是三步——某些工具只删类型快速输出、不做完整检查，项目应有明确的 `tsc --noEmit` 入口，并确认目标文件确实在检查范围内。

**对照实验**：验证"声明不造能力"和"越界本就是 undefined"。

```typescript
function assert(cond: boolean): void { if (!cond) throw new Error("assert"); }

const names = ["A", "B"];
assert(names[2] === undefined);
console.log(typeof names[2]);                    // 越界读取本来就是 undefined
console.log(typeof [].at);                       // Node 自带 at，与 target/lib 配置无关
console.log(typeof (globalThis as Record<string, unknown>).document); // lib 里的 DOM 类型不会造出 document

// 类型层性质，tsc 编译期验证（开启 noUncheckedIndexedAccess 时）：
// const first: string = names[0]; // 报错：string | undefined 不能赋给 string

// 只擦除不检查的工具会放行类型错误：断言绕过后，运行时值原样保留
const n: number = "42" as unknown as number;
console.log(typeof n);
```

```text
undefined
function
undefined
string
```

`names[2]` 运行时就是 undefined，`noUncheckedIndexedAccess` 只是把这件事写进类型；`[].at` 在 Node 里存在与 `target` 无关；`document` 不存在证明 `lib` 不造能力；最后一行 `n` 声明为 number 实际是 string，说明只擦除不检查的工具会放行错误。

**边界与常见误解**：`skipLibCheck` 跳过 `.d.ts` 检查是为提速，不代表你的代码不查。编辑器用的 tsconfig 和命令行可能不同，别只看绿色标记。`strict` 要一上来就开，后期补查工程量惊人。[tsconfig strict](https://www.typescriptlang.org/tsconfig#strict)

**对应基础知识**：见原理深挖 1（编译期擦除与运行时边界）；三个严格选项分别拦住哪种疏漏，见本章深入精讲 TS01 · 3.4 的对照表。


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
### 原理深挖 3 · 推断与字面量拓宽：any、unknown、never 的分工

**问题**：上面 `let s: string = '小明'` 要手写类型，可 `const status = "paid"` 不写注解时它到底是 `"paid"` 还是 `string`？`any` 和 `unknown` 都说"什么都行"，为什么一个能 `a.foo.bar()` 另一个连 `u.foo` 都报错？

**机制推导**：编译器对没注解的变量做**推断**，并在"精确值"和"可变范围"之间选择。`const` 绑定不可重新赋值，于是保留较窄的**字面量类型** `"paid"`；`let` 可重新赋值，推断会**拓宽**成 `string`，否则你下次赋 `"pending"` 就报错。对象属性默认可变，所以 `{ status: "paid" }` 的 `status` 拓宽为 `string`；加 `as const` 才把属性锁成只读字面量。保留字面量利于分支与协议状态推理，但它只是编译期约束，不让运行时对象自动不可变。

`any` 与 `unknown` 的差别在于"谁负责证明"。`any` 关闭检查，值可以随意读写，还会**传染**——把 `any` 赋给 `string` 变量不报错，运行时值却仍是原来的类型。`unknown` 表示"现在不知道"，使用前必须用 `typeof`、`in` 或守卫**收窄**，否则任何属性访问都报错。`never` 表示正常情况下不应有值到达的位置，常用于穷尽性检查；`void` 描述调用者不依赖返回值，不能与任意场景的 `undefined` 简单互换。

数组、对象、可选值也参与控制流分析：判断 `typeof u === "number"` 后，分支内 `u` 才收窄成 number。直接写断言只改变检查器视角，既不能为越界访问创造元素，也不能把字符串转成数字。先想清楚值从哪来、可能取哪些形态，再决定用推断、注解还是运行时转换。

**对照实验**：钉住拓宽规则、any 传染、unknown 收窄、readonly 非冻结。

```typescript
type Eq<A, B> = [A] extends [B] ? ([B] extends [A] ? true : false) : false;
function assertType<T extends true>(): void {}

const statusConst = "paid";          // 推断为字面量 "paid"
let statusLet = "paid";              // 拓宽为 string
const obj = { status: "paid" };      // 属性拓宽为 string
const frozen = { status: "paid" } as const;

// 类型层性质，tsc 编译期验证：
assertType<Eq<typeof statusConst, "paid">>();
assertType<Eq<typeof statusLet, string>>();
assertType<Eq<typeof obj.status, string>>();
assertType<Eq<typeof frozen.status, "paid">>();

// any 传染：赋给 string 不报错，值却仍是 number
let a: any = 1;
const leaked: string = a;
console.log(typeof leaked);

let u: unknown = 1;
// @ts-expect-error unknown 使用前必须收窄（类型层性质，tsc 编译期验证）
u.toFixed(2);
if (typeof u === "number") console.log(u.toFixed(2));

// readonly 不是运行时冻结
console.log(frozen.status);
// @ts-expect-error as const 属性只读，禁止赋值（类型层性质，tsc 编译期验证）
frozen.status = "pending";
console.log(frozen.status);
```

```text
number
1.00
paid
pending
```

`leaked` 声明 string 实际 number，证明 any 传染；`u.toFixed` 收窄后才输出 `1.00`；`frozen.status` 被 `@ts-expect-error` 标记的赋值在运行时仍改成了 `pending`，证明 `as const` 的只读只是编译期约束。

**边界与常见误解**：`as const` 不冻结对象，其他引用仍能改；要运行时不可变需 `Object.freeze` 或复制。能用 `unknown` 就别用 `any`。字面量拓宽只发生在可变位置，`const` 与 `as const` 才保留窄类型。

**对应基础知识**：见原理深挖 1（擦除与断言不改值）；`any`/`unknown` 与守卫见本章深入精讲 TS01 · 2.3；字面量联合与 `as const` 见 TS02 · 2.1（原理深挖 5）。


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
### 原理深挖 4 · enum 的运行时存在：数字映射与字面量联合的取舍

**问题**：上面 `Role[0]` 能拿到 `'Admin'`，说明 enum 在运行时是个真对象；可 `type Status = 'pending' | 'done'` 也是"有限状态"，它运行时存在吗？`const enum` 号称"0 运行时开销"，又是怎么做到的？

**机制推导**：关键区别是**擦除后是否留下代码**。普通 `enum` 是少数会生成运行时代码的类型语法：数字枚举编译成一个对象，既有 `Admin → 0` 的正向映射，又有 `0 → 'Admin'` 的反向映射，所以 `Role[0]` 能取回名字；字符串枚举只有正向映射，没有反向。`const enum` 则在编译期把成员引用直接替换成字面量（`Color.Red` 变成 `0`），不生成枚举对象，因此运行时 `typeof Color` 是 undefined。

字面量联合 `type Light = "red" | "green"` 纯粹是编译期约束，擦除后什么都不留，运行时没有 `Light` 对象可供遍历或反查。若既要类型约束又要运行时遍历，用 `as const` 对象或数组：它保留一个普通 JavaScript 对象，同时让检查器推断较窄的属性类型。三种方式在运行时存在性、可迭代性、构建兼容性上各有差别，现代项目偏好字面量联合正是因为它最轻量、无运行时负担。

还要记住：声明了枚举不等于网络输入已成为合法成员。外部收到的字符串或数字仍要校验；即使成员合法，状态转换也要另行判断。不要让"状态属于集合"和"这次动作被允许"共用一个模糊判断。数字枚举若用于协议传输，自动递增编号在插入成员后会改变含义，应显式固定传输值。

**对照实验**：钉住数字枚举双向映射、字符串枚举无反向、const enum 与联合的运行时不存在。

```typescript
function assert(cond: boolean): void { if (!cond) throw new Error("assert"); }

enum Role { Admin, User, Guest }
console.log(Role.Admin, Role[0]);
console.log(JSON.stringify(Role));

enum Status { Pending = "PENDING", Done = "DONE" }
console.log(JSON.stringify(Status));
console.log((Status as any)["PENDING"]);

const enum Color { Red, Blue }
const c = Color.Red;
console.log(c);
console.log(typeof (globalThis as any).Color);

type Light = "red" | "green";
const light: Light = "red";
assert(light === "red");
console.log(typeof (globalThis as any).Light);
```

```text
0 Admin
{"0":"Admin","1":"User","2":"Guest","Admin":0,"User":1,"Guest":2}
{"Pending":"PENDING","Done":"DONE"}
undefined
0
undefined
undefined
```

第二行的 JSON 同时含数字键和名字键，证明数字枚举的双向映射；字符串枚举没有 `"PENDING"` 反向键，取回 undefined；`const enum` 的 `Color.Red` 内联成 `0` 且对象不存在；字面量联合 `Light` 运行时也不存在。

**边界与常见误解**：`const enum` 的内联依赖编译器，某些只擦除不内联的构建工具（如部分 babel/esbuild 配置）处理不同，跨包时要留意。enum 是运行时对象，联合不是——别指望 `typeof Status` 或遍历联合。外部值仍须校验成员合法性。

**对应基础知识**：字面量联合与 `as const` 见原理深挖 5 及本章深入精讲 TS02 · 2.1；外部输入的运行时校验见原理深挖 6。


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
### 原理深挖 5 · 联合与交叉：判别收窄和约束叠加

**问题**：上面 `type ID = string | number` 要先 `typeof` 判断才能用对应方法，为什么不能直接 `id.toFixed()`？`Admin = User & { role: 'admin' }` 的 `&` 是把两个对象拼起来吗？如果两边对同一字段要求冲突会怎样？

**机制推导**：联合 `A | B` 表示"值是 A 或 B 之一"。尚未区分前，编译器只允许使用两者**共有**的能力——`string` 和 `number` 没有共有的 `toFixed`，所以直接调用报错。若每个对象带不同的 `kind` 字面量（**判别字段**），判断 `kind === "ready"` 后，控制流分析把联合收窄到对应成员，该成员独有的 `value` 字段才变得可访问。这让"状态"和"该状态下的数据"形成可追踪的对应关系，比三个可选布尔字段更能排除"既成功又失败"这类不可能组合。

#### 从可构造的值推导联合与交叉

交叉 `A & B` 表示"同时满足两组约束"，它是**类型层的约束叠加**，不是运行时对象合并——不会把两份对象拷贝到一起，值仍要由你手工构造出同时满足两边的形状。若同一属性一边要求 `"ready"`、一边要求 `"error"`，这两个字面量没有公共值，交叉会把该属性约束成 `never`，进而整个交叉类型收敛为 `never`，没有任何普通对象能满足。所以用交叉前先核对约束是否相容，别以为它一定得到"功能更多的对象"。

把加载中、成功、失败建模成带判别字段的联合变体，再配 `assertNever` 穷尽检查：新增变体而漏处理时，`default` 分支的值无法赋给 `never`，编译失败提醒你补分支，而不是悄悄落入默认展示。

**对照实验**：钉住判别收窄、交叉是约束叠加、矛盾判别收敛 never。

```typescript
function assert(cond: boolean): void { if (!cond) throw new Error("assert"); }
type Eq<A, B> = [A] extends [B] ? ([B] extends [A] ? true : false) : false;
function assertType<T extends true>(): void {}

type Ready = { kind: "ready"; value: number };
type Failed = { kind: "error"; message: string };
type Outcome = Ready | Failed;

function describe(result: Outcome): string {
  if (result.kind === "ready") return result.value.toFixed(2);
  return result.message;
}
console.log(describe({ kind: "ready", value: 3.14159 }));
console.log(describe({ kind: "error", message: "超时" }));

// @ts-expect-error ready 成员必须带 value（类型层性质，tsc 编译期验证）
const incomplete: Outcome = { kind: "ready" };

// 交叉是约束叠加，不是对象合并
type Named = { name: string };
type Aged = { age: number };
const person: Named & Aged = { name: "tom", age: 18 };
assert(person.name === "tom" && person.age === 18);
console.log(JSON.stringify(person));

// 矛盾判别字段的交叉收敛为 never（类型层性质，tsc 编译期验证）
assertType<Eq<Ready & Failed, never>>();
```

```text
3.14
超时
{"name":"tom","age":18}
```

`describe` 判断 `kind` 后才读对应字段；`person` 必须手工提供两边字段，证明交叉不合并对象；`Ready & Failed` 因 `kind` 冲突收敛为 never（类型层性质）。把字段都改成可选会接受"既没值也没错误"的非法组合。

**边界与常见误解**：判别字段必须每个分支取值不同，两个分支用同一字面量就无法收窄。交叉冲突属性得 never 是编译期结论，运行时不会报错提醒你。外部 JSON 仍要先校验判别字段和该分支独有字段。[Discriminated Unions](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#discriminated-unions)

**对应基础知识**：对应本章深入精讲〈联合、收窄与不可表示状态〉（TS02 · 2.2 判别联合、3.1 联合是"或"、3.2 收窄靠控制流）；`never` 穷尽检查见 TS02 · 2.2 的 `assertNever`。


### 深入精讲：联合、收窄与不可表示状态

<!-- lesson-begin: typescript-book-02 -->

#### TS02 · 1. 学习目标与前置知识

能用联合类型列出一个值允许的几种状态，再根据状态字段判断当前有哪些数据可用。这种逐步缩小可能类型的过程叫收窄；还会用`never`帮助发现遗漏的状态。前置：第1章。

**本章从这里开始：** 一个审查任务可能排队、运行、等待批准、完成、失败或取消。用 `loading`、`success`、`error` 三个布尔值表示，会出现“既成功又失败”“未开始却已完成”等组合。类型系统能把这些组合直接删掉吗？

#### TS02 · 2. 基础知识讲解

##### TS02 · 2.1 字面量联合比 string 更精确

`string` 允许任意文本，`"paid" | "pending" | "cancelled"` 只允许三个值：

```ts
type OrderStatus = "paid" | "pending" | "cancelled";

function isPaid(status: OrderStatus): boolean {
  return status === "paid";
}

// isPaid("paidd"); // 编译错误
```

字面量联合适合状态、角色、事件类型和协议字段。运行时数据仍需校验，因为网络可以送来任意字符串；类型只在代码内部约束。

`as const` 可以保留字面量：

```ts
const STATUSES = ["paid", "pending", "cancelled"] as const;
type OrderStatus2 = (typeof STATUSES)[number];
```

`STATUSES` 的类型是只读元组，`OrderStatus2` 是三个字面量的联合。需要运行时遍历时用数组，需要类型约束时用联合，二者可共用一份常量。

##### TS02 · 2.2 判别联合：用字段区分分支

给每个分支一个共同的判别字段：

```ts
type TaskState =
  | { status: "queued" }
  | { status: "running"; startedAt: string }
  | { status: "waiting_approval"; reportId: string; version: number }
  | { status: "completed"; receipt: string }
  | { status: "failed"; error: string }
  | { status: "cancelled"; reason: string };
```

`status` 是判别字段。`switch (state.status)` 后，每个分支自动收窄到对应形状；访问 `reportId` 只在 `waiting_approval` 分支合法。

```ts
function describe(state: TaskState): string {
  switch (state.status) {
    case "queued":
      return "排队中";
    case "running":
      return `运行中，开始于 ${state.startedAt}`;
    case "waiting_approval":
      return `等待批准：${state.reportId} v${state.version}`;
    case "completed":
      return `已完成：${state.receipt}`;
    case "failed":
      return `失败：${state.error}`;
    case "cancelled":
      return `已取消：${state.reason}`;
    default:
      return assertNever(state);
  }
}

function assertNever(value: never): never {
  throw new Error(`未处理的状态: ${JSON.stringify(value)}`);
}
```

新增一个状态而忘记处理时，`state` 在 `default` 分支仍是该新类型，不能赋给 `never`，编译失败。这是“删掉不可能组合”的实用手段。

##### TS02 · 2.3 可选、`undefined` 与 `null`

TypeScript 区分“属性不存在”“属性存在但值为 `undefined`”“属性存在但值为 `null`”。在 `strict` 下，可选属性读取得到 `T | undefined`，必须先判断。

```ts
type Document = {
  id: string;
  title?: string;
  deletedAt: string | null;
};

function displayTitle(doc: Document): string {
  return doc.title?.trim() || "(无标题)";
}
```

`title?: string` 表示可以没有；`deletedAt: string | null` 表示字段必须有，但可以是空值。业务上“从未填写”和“明确删除”不应混成一个 `undefined`。`exactOptionalPropertyTypes` 会进一步区分“没有 title”和“title: undefined”。

不要用 `!` 非空断言掩盖不确定：`doc.title!` 只让编译器闭嘴，运行时仍可能是 `undefined`。

##### TS02 · 2.4 `satisfies` 与 `as const`

`as const` 保留字面量；`satisfies` 检查形状但不拓宽类型：

```ts
type Route = { path: string; auth: boolean };

const routes = {
  search: { path: "/api/search", auth: true },
  health: { path: "/health", auth: false },
} as const satisfies Record<string, Route>;

routes.search.path; // "/api/search"（as const 保留字面量）
```

`satisfies` 只检查“这个值是否兼容目标类型”，**不会自动把属性值保留为字面量**；上面的 `path` 如果没有 `as const`，会被拓宽成 `string`。需要字面量时用 `as const`，需要检查形状时用 `satisfies`，两者解决不同问题。

##### TS02 · 2.5 控制流收窄与类型断言对照

收窄依据代码里可证明的条件；断言是程序员单方面声明。两者都可能让属性访问通过检查，但只有前者有运行时证据。

```ts
function receiptOf(state: TaskState): string | null {
  if (state.status === "completed") return state.receipt;
  return null;
}

function unsafeReceipt(state: TaskState): string {
  return (state as { status: "completed"; receipt: string }).receipt;
}
```

调用 `receiptOf({ status: "queued" })` 的**预期返回值**是 `null`。`unsafeReceipt({ status: "queued" })` 虽能通过编译，运行时却读取不存在的属性，得到 `undefined`，与声明的 `string` 不符。若写 `state.reportId` 而不先判断 `status === "waiting_approval"`，编译器会报告该属性不存在于所有允许的分支。

执行/编译过程：`pnpm exec tsc --noEmit` 检查控制流，不生成文件；断言不会插入检查代码。需要从外部 JSON 得到 `TaskState` 时，仍应先写 `parseTaskState(value: unknown): TaskState`，逐项验证判别字段和该分支独有字段。

常见错误：用 `as Extract<TaskState, { status: "completed" }>` 代替 `if`；两个分支使用相同判别值，导致判断后仍无法收窄；或把 `switch` 的 `default` 改成空返回，主动放弃穷尽检查。

##### TS02 · 2.6 缺属性、显式 undefined 与 null 的边界

以下行为以本章推荐的 `exactOptionalPropertyTypes: true` 为前提；关闭它时，最后两种写法的检查会变松，但运行时值并没有改变。

| 输入 | 类型是否接受 | 运行时 `Object.hasOwn(doc, "title")` |
| --- | --- | --- |
| `{ id: "D1", deletedAt: null }` | 接受 | `false` |
| `{ id: "D1", deletedAt: null, title: undefined }` | 报错：不能把 undefined 赋给可选 string | 即使强行构造，也为 `true` |
| `{ id: "D1", deletedAt: undefined }` | 报错：必填字段必须存在且为 string 或 null | — |

```ts
function titleOf(doc: Document): string {
  return doc.title === undefined ? "(未填写)" : doc.title.trim();
}
```

**预期输出**：缺 `title` 时得到 `(未填写)`；`title: ""` 时得到空字符串，不会自动变成占位文本。若业务要求“空白标题也视为未填写”，应显式写 `doc.title?.trim() || "(未填写)"`。常见错误是把 `null` 自动转成 `undefined`，或用 `doc.title!` 掩盖缺失。

#### TS02 · 3. 原理讲解与推导

##### TS02 · 3.1 联合是“或”，不是“都可选”

`A | B` 表示值属于 A 或 B 之一。没有判别字段时，编译器只能访问两者共有成员；访问分支独有字段会报错。判别字段把“或”变成可分支的结构。

##### TS02 · 3.2 收窄靠控制流

`if`、`switch`、`typeof`、`in`、`instanceof`、自定义类型守卫都会收窄。收窄只在当前分支有效，函数调用后可能失效；把值存进新变量、传进回调时，要重新确认。

在根据 `status` 渲染界面的 `switch` 增加穷尽检查，让漏掉的状态赋值到 `never` 时触发编译错误。新增 `rateLimited` 后，先运行类型检查定位漏改的界面分支，再为这个分支添加重试提示。对于服务端可能送来的陌生状态，仍由入口校验器处理。

##### TS02 · 3.3 不可表示状态优先于运行时检查

如果类型允许“完成但没有回执”，代码就不得不每次检查。用联合把“完成”分支强制带 `receipt`，把“等待批准”强制带 `reportId` 和 `version`，很多错误在编译期就消失。运行时仍需验证外部数据，因为外部值不受类型系统控制。

##### TS02 · 一次重试应该保存哪个错误

若用 loading、error、data 三个独立字段，开始重试时漏清 error 就可能同时显示加载和旧错误。把状态写成带 tag 的联合后，可以明确定义“首次加载”和“已有旧数据、正在刷新”两种成员。收窄到后者才允许读取旧数据，界面保留旧结果便成为有意设计。

###### TS02 · 走一遍分支和合流点的类型变化

设 `state` 声明为 `Queued | Done | Failed`，每种状态有不同的字面量 `kind`。进入 `if (state.kind === "done")` 后，能满足条件的成员只有 Done。false 分支则保留 Queued 和 Failed。若 done 分支提前返回，只有后两类能到下一行；若两分支都继续，到共同出口时要考虑两边可能留下的值。中途给变量赋新成员也会改变此处读取时的流类型，声明的联合仍规定之后可以写入哪些值。

处理完全部成员且各自结束后，剩余路径只具备 `never` 类型。现在加入 Cancelled 并重新检查，编译器会指出它仍可到达剩余路径。用接口收到一个声称 `kind: "done"` 但没有结果的对象时，要先在边界验证字段。直接做类型断言会让编译器相信承诺，执行阶段仍会读到缺失值。[TypeScript 控制流分析](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#control-flow-analysis)

#### TS02 · 4. 示例与逐步走查

下面用**同一个** `TaskState`（含 `cancelled`）表示一次审批任务，并实现“允许的动作”：

```ts
function availableActions(state: TaskState): string[] {
  switch (state.status) {
    case "queued":
      return ["cancel"];
    case "running":
      return ["cancel"];
    case "waiting_approval":
      return ["approve", "reject", "cancel"];
    case "completed":
    case "failed":
    case "cancelled":
      return [];
    default:
      return assertNever(state);
  }
}

const waiting: TaskState = {
  status: "waiting_approval",
  reportId: "R1",
  version: 3,
};
console.log(availableActions(waiting)); // approve, reject, cancel
```

逐步检查：

1. `waiting_approval` 分支一定带 `reportId` 和 `version`，调用方不需要再判断字段是否存在。
2. `completed` 和 `failed` 共用空动作，但状态仍可区分；不要为了省分支把两者合成一个 `done`。
3. 如果删掉 `cancelled` 分支，`default` 会编译失败，提醒你补动作；新增其他状态同理。
4. 外部 JSON 仍要先 `parseTaskState` 验证；类型只约束内部值。

把 `waiting` 与取消状态一起调用，**预期输出**为：

```text
等待批准：R1 v3
已取消：用户离开
["approve","reject","cancel"]
[]
```

```ts
console.log(describe(waiting));
console.log(describe({ status: "cancelled", reason: "用户离开" }));
console.log(availableActions(waiting));
console.log(availableActions({ status: "cancelled", reason: "用户离开" }));
```

这与配套 `state.ts` 的 `describe`、`availableActions` 行为一致。`console.log` 显示数组时会省略首尾引号，所以 `["approve", ...]` 在终端看起来像 `[ 'approve', 'reject', 'cancel' ]`；比较内容时不要依赖空格格式。

#### TS02 · 5. 练习

##### TS02 · 练习一：跟写

给 `TaskState` 增加 `cancelled`，补 `describe` 和 `availableActions`，确认 `default` 仍能触发 `never` 检查。

##### TS02 · 练习二：改造

把 `availableActions` 从字符串数组改为 `Action[]` 联合类型，例如 `"approve" | "reject" | "cancel"`；让调用方不能再拼写错误的动作名。

##### TS02 · 练习三：独立

为 DocPilot 回答定义 `AnswerState`：`loading`、`streaming`（带已收字符数）、`done`（带 citations）、`error`（带可重试标记）。写 `canRetry`，只允许在 `error` 且可重试时返回 `true`。

#### TS02 · 6. 验收与自测

**行为验收：** 每个状态只能访问自己的字段；新增状态时至少一处编译失败；`availableActions` 不返回未定义动作。

**原理验收：** 能解释判别字段、控制流收窄和 `never` 的关系；能举一个“多个布尔值允许不可能组合”的反例。

##### TS02 · 6.1 先预测，再查看解释

`type Result = { ok: true; value: string } | { ok: false; error: string };` 为什么 `result.value` 不能直接访问？

<details>
<summary>完成预测后查看解释</summary>

`result` 可能是失败分支，没有 `value` 字段。必须先 `if (result.ok)` 收窄；`ok` 是判别字段。用可选 `value?: string` 会让失败分支也能访问 `value`，从而掩盖“失败没有值”的约束。

</details>

#### TS02 · 7. 面试问答与参考回答

**问：为什么用联合类型而不是多个布尔值？**

多个布尔值允许 `loading=true` 且 `success=true` 这类不可能组合；联合类型让每个状态只带自己的字段，编译期删掉非法组合。

**问：判别联合的判别字段有什么要求？**

每个分支都有同一个字段，值是不同字面量；`switch` 或 `if` 才能收窄。字段本身要能唯一区分分支，不能两个分支用同一个值。

**问：`never` 检查有什么用？**

它让遗漏的分支变成编译错误：新增状态后，`default` 里的值不能赋给 `never`，提醒你补处理，而不是运行时落入未定义行为。

#### TS02 · 8. 本章小结与参考

##### TS02 · 8.1 一页知识地图

**本章主问题：** 一个审查任务有排队、运行、等待批准、完成、失败、取消六种情况，类型能不能让“既成功又失败”这类组合根本写不出来？

**一条主线：**

```text
字面量联合 → 判别字段区分分支 → switch 收窄 → assertNever 穷尽检查 → 只留下合法状态
```

**三个关键词：** 判别联合、控制流收窄、never。判别字段让每个分支只带自己的字段，控制流把联合收窄到分支，never 把漏掉的分支变成编译错误。

**最容易错：**

- 用 `loading`/`success`/`error` 三个布尔拼状态，允许“加载中且已完成”。
- 用 `value?: string` 代替判别联合，失败分支也能访问 `value`。
- 新增状态后忘补 `switch` 分支，或把 `default` 写成返回 `undefined` 而不是 `assertNever`；以为 `never` 能代替外部校验，而外部 JSON 仍要先 `parseTaskState`。
- 以为 `satisfies` 会保留字面量（还需 `as const`），或把“没有 title”和“title 为 undefined”混成一件事。

**与前后章：** 上一章把外部值经 `unknown` 和守卫变成可信类型；下一章需要这些状态形状去抽 `Page<T>`、`ApiResult<T>` 等泛型契约，并给字段补单位、版本和错误码。

**学完应能：**

- 用字面量联合重写一组布尔状态，删掉不可能组合；
- 写出带 `assertNever` 的 `describe` 和 `availableActions`，新增状态时至少一处编译失败；
- 为“没有值”的三种输入分别建模，并说明 `exactOptionalPropertyTypes` 改变了什么；
- 用 `as const satisfies` 让常量既保留字面量又受形状检查。

##### TS02 · 8.2 参考与后续学习

参考：[Discriminated Unions](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#discriminated-unions)、[satisfies](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-4-9.html)。

<!-- lesson-end -->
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
### 原理深挖 6 · 类型守卫：控制流事实与运行时承诺

**问题**：上面 `if (typeof x === 'string')` 之后 `x` 就变成 string，编译器怎么"知道"的？自定义守卫 `function isCat(a): a is Cat` 里的 `a is Cat` 是编译器帮我验证了函数体，还是我单方面告诉它的？

**机制推导**：收窄来自**控制流分析**——编译器沿代码路径收集"已建立的事实"。`typeof x === "string"` 为真的分支里，`x` 的可能类型被剪到 string；`in`、`instanceof`、非空判断同理。但每个条件只证明它对应的性质：`typeof value === "object"` 不能排除 `null`（`typeof null` 也是 `"object"`），真值判断 `if (value)` 又会错误丢掉合法的 `0` 和空字符串。所以守卫条件必须与想证明的性质精确对应，先判非空再判类型再查字段。

自定义守卫 `value is User` 是**对检查器的承诺**，不是被验证的定理。编译器只认这个签名：守卫返回 `true` 的分支里就把值当 User，它不会自动证明函数体真的检查完了 User 的每个字段。若你只查了 `id` 存在却承诺整个 User，后续所有静态推理都建立在错误前提上——运行时 `fake.name` 仍是 undefined，类型却说是 string。这正是守卫与断言的共同风险：都能让属性访问通过检查，但只有诚实的守卫才有运行时证据。

对象还可能通过别名被修改，过期的检查结果不应无期限复用；收窄只在当前分支有效，函数调用后可能失效。边界上可重新构造所需的可信数据，减少共享可变结构；业务授权要依据当前身份与资源单独判断，不能用某次类型守卫替代。

**对照实验**：钉住"0 是合法值""守卫承诺可被滥用""typeof null 陷阱"。

```typescript
function assert(cond: boolean): void { if (!cond) throw new Error("assert"); }

function parseCount(value: unknown): number {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  throw new Error("不是有限数字");
}
assert(parseCount(0) === 0);
console.log(parseCount(0));
try {
  parseCount("3");
} catch (e) {
  console.log((e as Error).message);
}

// 守卫是承诺：只查 id 却承诺整个 User
type User = { id: string; name: string };
function isUserLoose(v: unknown): v is User {
  return typeof v === "object" && v !== null && "id" in v;
}
const fake: unknown = { id: "u1" };
if (isUserLoose(fake)) {
  console.log(fake.name);
}

console.log(typeof null);
```

```text
0
不是有限数字
undefined
object
```

`parseCount(0)` 返回 0 证明用 `typeof` 而非真值判断才不会丢掉合法零；`isUserLoose` 只查 id 就承诺 User，于是 `fake.name` 编译期是 string、运行时是 undefined；最后一行 `typeof null` 是 `object`，解释为何必须先判非空。

**边界与常见误解**：`instanceof` 只对类等运行时构造器可靠，JSON 对象不是类实例，跨 iframe/跨包副本也可能失效。守卫函数体若偷懒返回 `true`，类型系统不会发现。别用 `value!` 非空断言掩盖不确定。[控制流收窄](https://www.typescriptlang.org/docs/handbook/2/narrowing.html)

**对应基础知识**：对应本章深入精讲〈运行时校验与错误边界〉（TS04 · 2.2 手写校验器、3.1 结构+值+跨字段）；判别联合收窄见原理深挖 5；`unknown` 收窄见本章深入精讲 TS01 · 2.3。

### 深入精讲：运行时校验与错误边界

<!-- lesson-begin: typescript-book-04 -->

#### TS04 · 1. 学习目标与前置知识

能先检查网络、URL等外部数据，再交给后面的代码使用；能分别报告输入不合格、网络失败和服务失败，让调用方知道发生了什么、是否应该重试。前置：第1–3章。

**本章从这里开始：** 后端返回 200，`JSON.parse` 成功，但 `citations` 是 `null`；TypeScript 不会在运行时检查。错误应该在哪一层被拦住，调用方怎样知道“能不能重试”？

#### TS04 · 2. 基础知识讲解

##### TS04 · 2.1 边界只有少数几个

一个前端应用的外部输入通常来自：

- `fetch` 的响应体；
- `localStorage`/`sessionStorage`；
- URL 查询参数；
- 用户表单；
- 第三方 SDK 回调。

这些数据都可能与类型声明不同，所以先把它们视为`unknown`：暂时不知道里面是什么，检查后才能使用。通过检查后，内部函数可以按约定的类型处理数据；这个约定能成立，依赖入口确实做了校验，而不只是写了类型注解。

```ts
async function loadAnswer(url: string): Promise<unknown> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json(); // 运行时是任意 JSON
}
```

`response.json()` 的返回类型是 `Promise<any>`；不要直接 `as Answer`。先把 `any` 收敛成 `unknown`，再走校验。

##### TS04 · 2.2 手写校验器：小、可组合

```ts
type Result<T, E> =
  | { ok: true; value: T }
  | { ok: false; error: E };

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function parseString(value: unknown, field: string): Result<string, string> {
  if (typeof value !== "string" || !value.trim()) {
    return { ok: false, error: `${field} 必须是非空字符串` };
  }
  return { ok: true, value: value.trim() };
}

function parseInteger(value: unknown, field: string): Result<number, string> {
  if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
    return { ok: false, error: `${field} 必须是非负整数` };
  }
  return { ok: true, value };
}
```

`Result` 把失败变成返回值，调用方必须检查 `ok`。它与异常不是互斥的：边界解析用 `Result` 收集字段错误，底层 I/O 仍可抛异常；在边界统一转成 `Result` 或 `ApiError`。

两种调用形式的区别要落实到分支上：

```ts
const parsed = parseInteger(12, "page");
if (!parsed.ok) throw new Error(parsed.error);
console.log(parsed.value + 1); // 13

const result = parseInteger(-1, "page");
console.log(result); // { ok: false, error: 'page 必须是非负整数' }
```

**预期输出**为 `13` 和 `{ ok: false, error: 'page 必须是非负整数' }`。第一种把可预期错误升级成异常，调用链上层必须 `try/catch`；第二种保留结构化错误，适合表单一次显示多个字段问题。漏写 `if (!parsed.ok)` 就访问 `parsed.value`，会得到“属性 value 不存在于失败分支”的编译错误，而不是运行时才偶然发现。

执行过程：先 `pnpm exec tsc --noEmit`，确保两个分支都能收窄；再运行转译后的 JavaScript。解析器本身不应访问网络或写入日志，是否记录、向用户显示什么由边界调用方决定。

##### TS04 · 2.3 错误分类与可重试性

```ts
type AppError =
  | { kind: "input"; message: string; field?: string }
  | { kind: "network"; message: string; retryable: true }
  | { kind: "server"; message: string; retryable: boolean }
  | { kind: "auth"; message: string; retryable: false };
```

错误分类要能驱动 UI：输入错显示字段，网络错给重试，认证错跳登录，服务错按 `retryable` 决定。不要把所有失败压成 `"请求失败"`，那会让用户和日志都无法判断。

例如上游给了 200，`items` 却从数组变成了对象。BFF 可将它归为 `invalid_response`，用户看到可理解的故障信息，日志保留请求号和失败字段。用空数组替代坏响应会让用户以为资料不存在。真正的空结果要有合法响应体。

##### TS04 · 2.4 `Error` 与 `cause`

```ts
class ValidationError extends Error {
  constructor(message: string, readonly field?: string, options?: ErrorOptions) {
    super(message, options);
    this.name = "ValidationError";
  }
}

try {
  JSON.parse("{bad");
} catch (error) {
  throw new ValidationError("响应不是合法 JSON", undefined, { cause: error });
}
```

`cause` 保留底层异常，日志能同时看到业务层和解析层。`instanceof` 只在同一运行时/同一类构造器下可靠；跨 iframe、跨包副本可能失效，必要时用 `name` 或错误码辅助。

##### TS04 · 2.5 返回值错误、异常与错误分类对照

| 工具 | 典型位置 | 调用方必须做什么 | 不适合做什么 |
| --- | --- | --- | --- |
| `Result<T, E>` | 解析表单、响应字段 | 检查 `ok`，处理 `error` | 隐藏不可恢复的程序错误 |
| `throw Error` | I/O 失败、违反内部前置条件 | `try/catch` 或继续向上传播 | 当作正常业务分支频繁跳转 |
| `AppError` | UI/重试决策边界 | 按 `kind`、`retryable` 分支 | 把底层堆栈替换成一句提示 |

```ts
function toInputError(result: Result<string, string>, field: string): AppError | null {
  if (result.ok) return null;
  return { kind: "input", message: result.error, field };
}

const inputError = toInputError(parseString("   ", "question"), "question");
console.log(inputError);
```

**预期输出**为 `{ kind: 'input', message: 'question 必须是非空字符串', field: 'question' }`。这个例子把解析失败映射成可驱动 UI 的错误，没有抛异常。若 `parseString` 已返回失败，上面的成功分支仍必须给出合法值；不要写成 `throw new Error("不可能")` 后假设编译器替你证明。

`ErrorOptions` 与 `cause` 需要 ES2022 或相应的库声明；若 `tsc` 报 `ErrorOptions` 不存在，先检查 `target`/`lib`，不要删除 `cause` 来掩盖配置问题。常见错误还有在 `catch` 中只记录 `error.message`，丢失底层原因和堆栈。

#### TS04 · 3. 原理讲解与推导

##### TS04 · 3.1 校验器必须覆盖“结构 + 值 + 跨字段”

只检查 `typeof` 不够：`amountCents: -1` 类型正确但业务非法；`citations: []` 结构合法但“无引用必须待复核”是跨字段规则。校验顺序通常是：

1. 形状：对象、数组、字段存在；
2. 类型：字符串、数字、布尔；
3. 值域：非空、非负、枚举；
4. 跨字段/业务：引用与复核、版本与权限。

每一步给出具体字段和原因，避免只返回 `false`。

##### TS04 · 3.2 校验失败的策略

- 整个响应不可用：返回一个 `ApiError`，不进入业务层；
- 单条记录坏：可以跳过并记录，但必须让调用方知道有丢弃；
- 字段坏但可修复：明确默认值与审计，不静默修复。

“跳过坏记录”不是默认正确；对合规/审查场景，丢弃可能比报错更危险。

##### TS04 · 3.3 类型与 schema 的单一来源

手写校验器容易和类型漂移。可以用 schema 库（如 Zod）从 schema 推断类型，但库的版本、错误信息和打包体积要评估。本书示例不依赖第三方库；关键是边界只有一个入口，类型和校验在同处维护。

##### TS04 · 把一个有类型的对象交给另一个版本

旧客户端认识 id 和 title，新服务增加可选字段 snippet。忽略陌生展示字段可让只读消费者继续工作；修改审批时，意外字段则可能改变操作含义。对每个端点分别决定保留、忽略或拒绝多余字段，再写兼容样本。校验宽严应来自演进契约。

#### TS04 · 4. 示例与逐步走查

```ts
type Citation = { sourceId: string; quote: string };
type Answer = { answer: string; citations: Citation[]; needsReview: boolean };

function parseCitation(value: unknown, index: number): Result<Citation, string> {
  if (!isRecord(value)) return { ok: false, error: `citations[${index}] 不是对象` };
  const sourceId = parseString(value.sourceId, `citations[${index}].sourceId`);
  if (!sourceId.ok) return sourceId;
  const quote = parseString(value.quote, `citations[${index}].quote`);
  if (!quote.ok) return quote;
  return { ok: true, value: { sourceId: sourceId.value, quote: quote.value } };
}

function parseAnswer(value: unknown): Result<Answer, string> {
  if (!isRecord(value)) return { ok: false, error: "回答必须是对象" };
  const answer = parseString(value.answer, "answer");
  if (!answer.ok) return answer;
  if (!Array.isArray(value.citations)) {
    return { ok: false, error: "citations 必须是数组" };
  }
  const citations: Citation[] = [];
  for (const [index, item] of value.citations.entries()) {
    const parsed = parseCitation(item, index);
    if (!parsed.ok) return parsed;
    citations.push(parsed.value);
  }
  if (typeof value.needsReview !== "boolean") {
    return { ok: false, error: "needsReview 必须是布尔值" };
  }
  if (citations.length === 0 && !value.needsReview) {
    return { ok: false, error: "没有引用时必须标记待复核" };
  }
  return { ok: true, value: { answer: answer.value, citations, needsReview: value.needsReview } };
}
```

逐步解释：

1. 每个字段错误带路径（`citations[0].quote`），用户和日志能定位。
2. 先解析 `sourceId`，失败立即返回，不继续读 `quote`；避免级联空值。
3. 最后检查跨字段规则；类型正确但业务非法仍被拒绝。
4. 返回新对象，不保留原 `unknown` 的引用；后续代码只接触已验证值。

将 `citations` 改为 `[{"sourceId":"a","quote":""}]`，确认错误落在 `citations[0].quote`；把 `needsReview` 改成 `"false"`，确认不被当作真值。

下表可直接作为调用的预期；实际错误对象没有统一调用栈格式，比较 `ok` 与 `error` 字段即可：

| 输入 | 预期 `Result` |
| --- | --- |
| `{ answer: "20%", citations: [], needsReview: true }` | `ok: true`，三项字段齐全 |
| `{ answer: "20%", citations: [{ sourceId: "a", quote: "" }], needsReview: true }` | `ok: false`，`error: "citations[0].quote 必须是非空字符串"` |
| `{ answer: "20%", citations: [], needsReview: "false" }` | `ok: false`，`error: "needsReview 必须是布尔值"` |
| `null` | `ok: false`，`error: "回答必须是对象"` |

合法输入虽然返回“新对象”，但 `citations` 也是逐项创建的新数组；原对象后续被修改不会改写解析结果。相反，若直接返回 `value as Answer`，原对象中嵌套引用的变化会泄漏进内部状态。

#### TS04 · 5. 练习

##### TS04 · 练习一：跟写

为 `parseInteger` 增加最大值参数，错误信息包含字段、实际值和上限；用 `Number.isSafeInteger` 判断安全整数。

##### TS04 · 练习二：改造

把 `parseAnswer` 改成“收集所有字段错误”而不是遇到第一个就返回；返回 `{ok:false, errors: string[]}`。比较两种策略在表单和 API 响应中的适用性。

##### TS04 · 练习三：独立

写 `parseApiError(value: unknown): AppError`，识别 `input/network/server/auth`，未知形状归为 `server` 且 `retryable:false`；记录原始值供日志，但不要把敏感字段写入用户提示。

#### TS04 · 6. 验收与自测

**行为验收：** 坏 JSON、缺字段、空字符串、负数、错误枚举、无引用未复核都被拒绝；错误路径具体；合法输入返回新对象。

**原理验收：** 能说明“类型正确但业务非法”的例子；能解释 `unknown`、`Result`、`cause` 各自解决什么；能说出为什么不能只用 `as`。

##### TS04 · 6.1 先预测，再查看解释

`JSON.parse` 成功但 `response.json()` 返回 `null`，为什么不能直接进入 `parseAnswer(null)` 后访问 `.answer`？

<details>
<summary>完成预测后查看解释</summary>

`parseAnswer` 的第一行检查 `isRecord(value)`，`null` 会返回错误，不会继续访问 `.answer`。如果跳过这层检查，`null.answer` 会在运行时抛 `TypeError`；类型系统看不到网络返回的真实值。

</details>

#### TS04 · 7. 面试问答与参考回答

**问：TypeScript 类型能替代运行时校验吗？**

不能。类型在编译后擦除，网络、存储、用户输入不受编译器控制。外部输入要用 `unknown` 加校验器；类型只约束内部已验证值。

**问：为什么用 `Result` 而不是全部抛异常？**

`Result` 让失败成为显式返回值，调用方必须处理；适合边界解析和可预期错误。异常适合不可恢复或跨层中断；两者可以组合，但不能让失败静默消失。

**问：错误分类为什么重要？**

UI、重试和日志依赖错误类型：输入错不该重试，网络错可退避重试，认证错要重新登录，服务错要看可重试标记。统一字符串会丢失这些决策信息。

#### TS04 · 8. 本章小结与参考

##### TS04 · 8.1 一页知识地图

**本章主问题：** 后端返回 200、`JSON.parse` 也成功，但 `citations` 是 `null`——错误该在哪一层被拦住，调用方又怎么知道能不能重试？

**一条主线：**

```text
外部输入 → unknown → 校验器（形状→类型→值域→跨字段）→ Result/AppError → 调用方分支
```

**三个关键词：** 边界、校验器、错误分类。边界把外部值收进 `unknown`，校验器逐层检查并给出字段路径，错误分类决定 UI、重试和日志。

**最容易错：**

- 只查 `typeof`，漏掉 `amountCents: -1` 这种类型正确、业务非法的值。
- 只验结构不验跨字段，放过“引用为空却没标 `needsReview`”。
- 把所有失败压成一句“请求失败”，或把输入错、认证错也标成可重试。
- `catch` 后丢掉 `cause`，或类型与校验器各写一份，慢慢漂移。

**与前后章：** 上一章的契约只描述形状；下一章需要本章的错误分类去决定异步流程里哪些失败值得重试、哪些要立刻取消。

**学完应能：**

- 写 `parseAnswer`，坏输入返回带 `citations[0].quote` 路径的 `Result`；
- 用 `AppError` 的四个 `kind` 驱动 UI、重试和日志；
- 用 `Error` 加 `cause` 保留底层 `JSON.parse` 异常；
- 说明“跳过坏记录”在审查场景为什么可能比报错更危险。

##### TS04 · 8.2 参考与后续学习

参考：[unknown](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#the-unknown-type)、[Error cause](https://developer.mozilla.org/docs/Web/JavaScript/Reference/Global_Objects/Error/cause)。

<!-- lesson-end -->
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
### 原理深挖 7 · interface 与 type：结构兼容与扩展规则

**问题**：上面表格说 interface 能"重复声明合并"、type 能写联合，可两者都能描述对象形状，到底差在哪？为什么把带 `pwd` 的宽对象传给只要求 `name` 的函数不报错，但直接传对象字面量就报错？

**机制推导**：两者共同点是描述**静态约束**，都不创建对象、不验证 JSON、不提供名义身份。差别在表达能力和扩展规则：interface 支持**声明合并**（同名 interface 自动拼接成员），适合需要被使用者扩展的公共 API；type 是类型别名，能直接表示联合、交叉、条件、映射等复杂表达，但不能重复声明合并。选哪个应围绕"需要哪种类型运算和扩展方式"，而不是期待某一种天然更安全。

兼容性判断主要按**结构**：对象只要具有目标要求的成员，即使还含额外成员，也能赋值成功——这叫结构化子类型。但有个特定保护叫**多余属性检查**：当把"新鲜"的对象字面量直接赋给窄类型时，编译器会拒绝多出来的字段，防止拼写错误。关键在"新鲜"二字——先把字面量存进变量，再传变量，检查就放松了，因为变量可能来自别处、字段是有意保留的。

由此推出一个安全要点：宽对象传给窄接口**不会在运行时删除字段**。`pwd` 仍躺在对象里，`JSON.stringify` 照样序列化出去。出站接口若只能发送某些字段，必须显式重新构造输出对象，不能依赖类型"帮你过滤"。

**对照实验**：钉住声明合并、结构兼容、多余属性检查只拦新鲜字面量、类型不删字段。

```typescript
interface User { name: string }
interface User { age: number }   // 声明合并：等价于 { name: string; age: number }
const u: User = { name: "tom", age: 18 };

type HasName = { name: string };
function greet(x: HasName): string { return `hi ${x.name}`; }

const wide = { name: "tom", age: 18, pwd: "secret" };
console.log(greet(wide));
console.log(JSON.stringify(wide));

// @ts-expect-error 新鲜字面量触发多余属性检查（类型层性质，tsc 编译期验证）
greet({ name: "tom", pwd: "secret" });

type Status = "a" | "b";         // 联合只能写在 type 里
const s: Status = "a";
console.log(s);

const safe = { name: wide.name }; // 出站显式重建，才真正去掉 pwd
console.log(JSON.stringify(safe));
```

```text
hi tom
{"name":"tom","age":18,"pwd":"secret"}
a
{"name":"tom"}
```

`greet(wide)` 通过且 `wide` 序列化后仍含 `pwd`，证明结构兼容不删字段；直接传字面量被 `@ts-expect-error` 标记（多余属性检查）；只有 `safe` 显式重建后才真正去掉 `pwd`。

**边界与常见误解**：多余属性检查不是数据校验，别依赖它过滤外部输入。声明合并是 interface 独有，type 重复声明会报错。两者都能被类 `implements`，这不是选 interface 的充分理由。同一形状别同时维护两份。[Object Types](https://www.typescriptlang.org/docs/handbook/2/objects.html)

**对应基础知识**：见本章深入精讲 TS03 · 2.1（interface 与 type 的选择）；结构兼容与多余属性检查见 TS01 · 2.2；擦除与"类型不删字段"见原理深挖 1。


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
### 原理深挖 8 · 泛型：保留输入输出关联，约束不是构造器

**问题**：上面 `identity(42)` 不用写 `<number>` 就能推断，`getKey(obj, key)` 还能按 key 返回精确类型——泛型到底"保住"了什么？为什么 `function invent<T extends {id:string}>(): T { return {id:"A"} }` 会报错，明明返回的对象满足了约束？

**机制推导**：泛型的核心是**保存输入与输出之间的对应关系**。`identity<T>(value: T): T` 把本次输入的类型记进 T，返回时原样还给你；若写成接收和返回 `any`，这条关联就断了，检查器无从知道返回值类型。`getKey<T, K extends keyof T>(obj: T, key: K): T[K]` 更进一步：K 被约束为 T 的合法键，返回类型 `T[K]` 是该键对应的值类型，于是传 `"amountCents"` 返回 number、传不存在的键直接报错。

#### 约束为什么不能让实现构造任意子类型

`extends` 约束声明的是"实现可以依赖什么能力"，不是"把值转换成约束类型"，更不是"凭空制造任意 T 的构造器"。这是 `invent` 报错的根源：调用方可能选 `T = {id:string; title:string}`，它满足 `{id:string}` 约束，但实现只造了 `{id:"A"}`，缺了调用方要求的 `title`。约束只保证实现能**读** `id`，不保证实现造出的对象就是每个可能的 T。`preserve` 之所以成立，是因为它返回的是调用方传进来的原值，那份结构天然完整。

泛型在运行时被擦除，`T` 不参与运行，不能用它自动判断网络内容。需要运行时验证时，应传入验证函数或 schema：类型参数负责表达关联，值级参数负责提供运行所需的信息。若算法要返回新形状，就声明真实的新形状，或让调用方提供能构造 T 的工厂，别用断言把缺字段风险推到执行时。

**对照实验**：钉住 getKey 精确返回、preserve 保留结构、invent 缺字段被拒。

```typescript
function assert(cond: boolean): void { if (!cond) throw new Error("assert"); }

function getKey<T, K extends keyof T>(obj: T, key: K): T[K] { return obj[key]; }
const order = { id: "A", amountCents: 1990 };
const amount = getKey(order, "amountCents"); // 返回类型精确推断为 number
assert(amount === 1990);
console.log(amount);
// @ts-expect-error "xxx" 不在 keyof T 中（类型层性质，tsc 编译期验证）
getKey(order, "xxx");

function preserve<T extends { id: string }>(input: T): T { return input; }
const withTitle = preserve({ id: "A", title: "Policy" });
console.log(withTitle.title);

function invent<T extends { id: string }>(): T {
  // @ts-expect-error T 可能还要求 title 等字段，约束不是构造器（类型层性质，tsc 编译期验证）
  return { id: "A" };
}
const missing = invent<{ id: string; title: string }>();
console.log(missing.title);
```

```text
1990
Policy
undefined
```

`getKey` 返回精确的 number；`preserve` 保留了 `title`；`invent` 的实现被 `@ts-expect-error` 标记（约束不是构造器），若用断言压过错误强行运行，`missing.title` 就是 undefined——缺字段风险落到了执行时。

**边界与常见误解**：显式写 `<string>` 是人工指定，不会把数字数组转成字符串。泛型不写约束时函数体无法安全访问任何字段。别为"通用"过早抽象，把业务规则不同的类型硬套一个泛型。[泛型机制](https://www.typescriptlang.org/docs/handbook/2/generics.html)

**对应基础知识**：对应本章深入精讲〈对象、泛型与接口契约〉（TS03 · 2.2 泛型把类型当参数、2.5 约束与运行时校验对照、3.1 泛型编译后擦除）；`keyof` 与工具类型见 TS03 · 2.3。


### 深入精讲：对象、泛型与接口契约

<!-- lesson-begin: typescript-book-03 -->

#### TS03 · 1. 学习目标与前置知识

能用`interface`和`type`写清接口需要哪些字段、返回什么数据；多个类型共享同一种操作时，再用泛型保留它们之间的关系。随后学习`keyof`和工具类型，判断哪些重复值得消除。前置：第1–2章。

**本章从这里开始：** 后端有分页、搜索结果、错误响应和多种资源；如果每种资源都复制一遍分页字段，改一个字段就要改十几处。哪些部分应该泛型化，哪些应该保持具体？

#### TS03 · 2. 基础知识讲解

##### TS03 · 2.1 `interface` 与 `type`

```ts
interface Citation {
  readonly sourceId: string;
  readonly quote: string;
}

type Answer = {
  answer: string;
  citations: Citation[];
  needsReview: boolean;
};
```

两者都能描述对象形状，也都能被类 `implements`；`interface` 独有声明合并，适合确实需要合并的公共契约。`type` 还能表达联合、交叉、映射和条件类型。同一形状选一种，不要为了“看起来像 Java”到处建 interface。

`readonly` 是编译期约束：不能通过该类型重新赋值字段，但对象仍可能被其他引用修改；数组用 `readonly string[]` 才阻止 `push`。

##### TS03 · 2.2 泛型：把类型当参数

分页结构对多种资源都一样：

```ts
type Page<T> = {
  items: T[];
  nextCursor: string | null;
};

type CitationPage = Page<Citation>;
type AnswerPage = Page<Answer>;

function firstOrNull<T>(items: readonly T[]): T | null {
  const first = items[0];
  return first === undefined ? null : first;
}
```

`T` 是类型参数，调用时由实参推断。`readonly T[]` 接受普通数组和只读数组，不修改输入。泛型的目标是“同一操作对多种类型成立”，不是“让代码看起来高级”。

约束用 `extends`：

```ts
type HasId = { id: string };

function indexById<T extends HasId>(items: readonly T[]): Map<string, T> {
  const result = new Map<string, T>();
  for (const item of items) {
    if (result.has(item.id)) throw new Error(`重复 id: ${item.id}`);
    result.set(item.id, item);
  }
  return result;
}
```

`T extends HasId` 保证能读 `item.id`；返回值保留具体类型，不会退化成 `HasId`。

调用形式有两种：让编译器推断，或显式提供类型参数。下面第一次调用保留实参推断出的具体对象类型，第二次调用保留显式指定的 `{ id: string; title: string }` 类型；两者都不会退化成只有 `id` 的 `HasId`。

```ts
const byId = indexById([{ id: "A1", answer: "20%", extra: true }]);
const explicit = indexById<{ id: string; title: string }>([
  { id: "D1", title: "合同" },
]);
console.log(byId.get("A1"));
console.log(explicit.get("D1"));
```

**预期输出**：

```text
{ id: 'A1', answer: '20%', extra: true }
{ id: 'D1', title: '合同' }
```

边界：`indexById([{ id: "A1" }, { id: "A1" }])` 在第二次遇到重复 id 时抛出 `重复 id: A1`；空数组返回空 `Map`。若写 `indexById([{ title: "缺少 id" }])`，`tsc` 会报参数不满足 `HasId`。约束只在编译期检查，见 2.5 的运行时对照。

##### TS03 · 2.3 `keyof` 与工具类型

`keyof T` 是 T 的键的联合：

```ts
type AnswerKeys = keyof Answer; // "answer" | "citations" | "needsReview"

function pick<T, K extends keyof T>(value: T, keys: readonly K[]): Pick<T, K> {
  const result = {} as Pick<T, K>;
  for (const key of keys) result[key] = value[key];
  return result;
}

const answer: Answer = {
  answer: "预付款比例不得超过20%。",
  citations: [{ sourceId: "policy-a", quote: "不得超过20%" }],
  needsReview: false,
};

const summary = pick(answer, ["answer", "needsReview"]);
```

`Pick<T, K>`、`Omit<T, K>`、`Partial<T>`、`Required<T>`、`Record<K, V>` 是常用工具类型。它们只在类型层工作，不复制运行时值。

`Record<string, unknown>` 适合“键未知的对象”；`Record<string, Citation>` 表示每个值都必须是 Citation。不要用 `object` 当“任意对象”，它不能安全读取属性；用 `Record<string, unknown>` 或具体接口。

`Pick<SearchHit, 'sourceId' | 'version'>` 描述需要的两个字段。若把完整命中对象传给日志，序列化仍可能带上 `text` 原文。需要限定记录内容时，在边界显式构造 `{ sourceId, version }`，用序列化后的键检查是否产生了额外字段。

##### TS03 · 2.4 函数类型与回调

```ts
type ModelCall = (prompt: string, signal?: AbortSignal) => Promise<string>;

async function generateText(call: ModelCall, prompt: string, signal: AbortSignal): Promise<string> {
  const text = await call(prompt, signal);
  if (!text.trim()) throw new Error("模型返回空文本");
  return text;
}
```

函数类型要写清参数、返回值和可选参数；`Promise<string>` 表示异步结果。回调参数用 `unknown` 接收外部错误，不要假设 `Error`。

##### TS03 · 2.5 泛型约束与运行时校验对照

`T extends HasId` 回答的是“调用方传进来的静态类型有没有 id”，不是“网络返回值此刻真的有 id”。二者不能互相替代。

```ts
type User = { id: string; displayName: string };

function idLabel<T extends { id: string }>(value: T): string {
  return `${value.id}`;
}

function isUser(value: unknown): value is User {
  return typeof value === "object" && value !== null &&
    "id" in value && typeof value.id === "string" &&
    "displayName" in value && typeof value.displayName === "string";
}

const raw: unknown = JSON.parse('{"id":42,"displayName":"小林"}');
console.log(isUser(raw)); // false
if (isUser(raw)) console.log(idLabel(raw));
```

**预期输出**只有 `false`。如果把 `raw as User` 后再调用 `idLabel`，编译会通过，函数会输出 `42`，类型契约已经被破坏。正确的边界调用是 `if (isUser(raw)) idLabel(raw)`，失败分支返回错误或重试，而不是继续读取字段。

| 机制 | 检查时机 | 能保证 | 不能保证 |
| --- | --- | --- | --- |
| `T extends HasId` | 编译期 | 泛型代码可以读 `id` | 外部值不是伪造的 |
| `isUser(raw)` | 运行时 | 两个字段的类型符合 `User` | 用户是否真实存在、是否获授权 |
| `raw as User` | 不检查 | 只改变编译期看法 | 任何运行时事实 |

编译过程：`pnpm exec tsc --noEmit` 成功时无输出；`idLabel({ displayName: "小林" })` 应产生缺少 `id` 的类型错误。常见错误是为了让校验器返回 `true` 而删掉字段判断，或把 `Map<string, T>` 的键当作运行时已验证的 id。

##### TS03 · 2.6 显式类型参数不能代替实参检查

```ts
function first<T>(items: readonly T[]): T | undefined {
  return items[0];
}

const inferred = first(["A", "B"]); // string | undefined
const explicit = first<string>(["A", "B"]);
// first<string>([1]); // 编译错误：number 不能赋给 string
```

推断写法让编译器从 `["A", "B"]` 得出 `string`；显式写 `<string>` 是人工指定，并不会把数字数组转成字符串。`noUncheckedIndexedAccess` 下两者都含 `undefined`，所以返回类型不能只写 `T`。**预期输出**：`console.log(first([]))` 为 `undefined`，`console.log(inferred)` 为 `A`。

常见错误：给本来可推断的函数到处写尖括号；或以为 `Page<Citation>` 会在运行时创建数组并检查每个元素。类型实参和真实值仍是两件事。

#### TS03 · 3. 原理讲解与推导

##### TS03 · 3.1 泛型在编译后被擦除

`Page<T>` 不会生成运行时类；`T` 只参与检查。运行时无法判断 `items` 是不是 `Citation[]`，因此分页数据从网络进入时仍要逐项校验。

##### TS03 · 3.2 契约应表达“谁负责什么”

一个 API 类型至少说明：

- 必填与可选字段；
- 字段的单位和含义（`amountCents` 而不是 `amount`）；
- 错误形状（错误码、消息、可重试标记）；
- 版本与来源（`version`、`sourceId`）。

类型名和字段名是契约的一部分，不要用 `data`、`info`、`result` 掩盖业务含义。

##### TS03 · 3.3 抽象的边界

如果两个类型只是字段名不同、行为完全一致，可以用泛型；如果业务规则不同，先保留具体类型。过早泛型会让错误信息变长、调用方需要写更多类型参数。判断标准：抽象后是否减少了重复，同时没有隐藏业务差异。

##### TS03 · 泛型为何比一个大联合更精确

若输入为一种文档，返回该文档的第一个字段值，可以用键 K 与返回类型 T[K] 保留对应关系。把返回值笼统写成 string 或 number 的联合，会让读取金额的人也被迫处理字符串。泛型的价值在于描述两个位置之间的约束，单纯给类型换个名字不会增加信息。

#### TS03 · 4. 示例与逐步走查

下面为 DocPilot 的搜索与错误响应建模：

```ts
// Page<T> 复用 2.2 的定义，避免同一形状声明两次。
type SearchHit = {
  chunkId: string;
  sourceId: string;
  version: string;
  title: string;
  text: string;
  start: number;
  end: number;
};

type ApiError = {
  code: "unauthorized" | "invalid_input" | "timeout" | "internal";
  message: string;
  retryable: boolean;
};

type ApiResult<T> =
  | { ok: true; data: T }
  | { ok: false; error: ApiError };

function unwrap<T>(result: ApiResult<T>): T {
  if (result.ok) return result.data;
  throw new Error(`${result.error.code}: ${result.error.message}`);
}

function mergePages<T>(pages: readonly Page<T>[]): T[] {
  return pages.flatMap((page) => page.items);
}
```

逐步解释：

1. `SearchHit` 把来源、版本、标题、原文片段和偏移都写进契约，前端不能只拿一段文本；UI 的 `quote` 是 `text` 的展示名，不是后端字段。
2. `Page<T>` 让搜索结果和文档列表复用分页，不复制 `items/nextCursor`。
3. `ApiError.code` 用字面量联合，UI 可以按错误码分支；`retryable` 是业务判断，不由 HTTP 状态码单独推断。
4. `unwrap` 把失败转成异常，调用方要决定是否捕获；也可以让调用方直接分支，不强迫抛异常。

尝试给 `ApiError` 增加 `"forbidden"`，观察哪些 `switch` 需要补分支；再给 `SearchHit` 增加 `page: number | null`，确认所有构造点都收到编译提醒。

#### TS03 · 5. 练习

##### TS03 · 练习一：跟写

为 `Document`、`Citation`、`Answer` 写类型，字段名与 Python 后端契约一致；金额用 `amountCents`，日期用 ISO 字符串，不用 `Date` 作为网络类型。

##### TS03 · 练习二：改造

把 `unwrap` 改成 `Result<T, E>` 风格，不抛异常；调用方必须处理 `ok: false`。比较两种风格在 UI 层的差异。

##### TS03 · 练习三：独立

实现 `groupBy<T, K extends string>(items: readonly T[], key: (item: T) => K): Map<K, T[]>`。要求空输入返回空 `Map`，不修改输入；说明为什么不用 `Record<K, T[]>`：`K` 是联合时，空对象 `{}` 不满足“每个键都存在”的完整 `Record`，而 `Map` 可以自然表达“没有这个键”。

#### TS03 · 6. 验收与自测

**行为验收：** 泛型函数保留具体返回类型；错误码联合能驱动分支；字段单位在类型名中可见；`readonly` 不被误当运行时冻结。

**原理验收：** 能解释类型参数擦除、`keyof` 和工具类型的作用；能说出一个“不该泛型化”的例子。

##### TS03 · 6.1 先预测，再查看解释

`function first<T>(items: T[]): T { return items[0]; }` 在 `noUncheckedIndexedAccess` 下为什么不能通过？

<details>
<summary>完成预测后查看解释</summary>

`items[0]` 的类型是 `T | undefined`，空数组时没有元素。返回类型写 `T` 会丢掉 `undefined`。应返回 `T | undefined`，或先检查长度并抛错，让“空输入”成为显式契约。

</details>

#### TS03 · 7. 面试问答与参考回答

**问：`interface` 和 `type` 怎么选？**

需要联合、交叉、映射或条件类型时用 `type`；需要声明合并时用 `interface`。两者都能被类实现；同一项目对同一形状保留一种来源，避免两份定义漂移。

**问：泛型解决了什么问题？**

它让同一操作对多种类型成立，同时保留具体类型信息，减少复制和 `any`。泛型不适合掩盖业务差异；如果不同资源的规则不同，应先写具体类型。

**问：`readonly` 能防止运行时修改吗？**

不能。它只约束通过该类型的编译期赋值；对象仍可能被其他引用修改。运行时不可变需要 `Object.freeze` 或复制，且要承担相应代价。

#### TS03 · 8. 本章小结与参考

##### TS03 · 8.1 一页知识地图

**本章主问题：** 分页、搜索结果和错误响应形状相似又不相同，怎样只写一份契约，又不把业务差异藏进泛型？

**一条主线：**

```text
具体字段形状 → 泛型参数（Page<T>、ApiResult<T>）→ extends 约束 + keyof/工具类型派生 → 编译期契约
```

**三个关键词：** 泛型、契约、派生。泛型把类型当参数复用形状，契约写清字段单位、版本与错误码，`keyof` 和工具类型从既有类型派生而不复制。

**最容易错：**

- 泛型不写 `extends` 约束，函数体里无法安全访问任何字段。
- 为“通用”过早抽象，把业务规则不同的两种类型硬套一个泛型。
- 用 `data`、`info`、`result` 命名，把金额单位、版本和来源藏起来。
- 以为 `Page<T>` 会生成运行时校验，或把 `readonly` 当运行时冻结。

**与前后章：** 上一章的判别联合给出状态形状；下一章要把这些契约变成可执行校验器，让失败带字段路径和可重试标记。

**学完应能：**

- 用 `Page<T>`、`ApiResult<T>` 给搜索和错误响应建模，不复制 `items/nextCursor`；
- 写 `mergePages<T>` 与 `groupBy<T, K extends string>`，返回类型保留具体元素；
- 判断一个形状该泛型化还是保留具体类型，并说出理由；
- 解释 `interface`/`type` 的选择、`keyof`、工具类型和 `readonly` 在编译期做什么、运行时不做什么。

##### TS03 · 8.2 参考与后续学习

参考：[Generics](https://www.typescriptlang.org/docs/handbook/2/generics.html)、[Utility Types](https://www.typescriptlang.org/docs/handbook/utility-types.html)、[Object Types](https://www.typescriptlang.org/docs/handbook/2/objects.html)。

<!-- lesson-end -->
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
### 原理深挖 9 · 函数重载：多组调用签名与单一实现

**问题**：上面写了两个 `function fn(...)` 签名再加一个实现，为什么调用者只能看到前两个、看不到 `fn(x: any)` 那个？如果传进去的是 `string | number` 联合，明明每个成员都有对应重载，为什么还报错？

**机制推导**：重载把"调用契约"和"实现"分开。前面若干条**重载签名**是对外公开的合法调用形式，检查器按实参自上而下匹配第一条适用的签名，据此确定返回类型；最后那条**实现签名**必须兼容所有重载，但它对调用者**不可见**，不能拿来直接调用。运行时只有一份实现，由它自己判断值的形态并返回适当结果——重载签名不会生成多份函数，也不会在运行时帮你分派。

由此推出联合实参的困惑：匹配是"整个实参类型能否赋给某条签名的参数"，不是"逐个成员分别匹配"。`string | number` 既不能整体赋给 `string` 参数、也不能整体赋给 `number` 参数，于是没有一条重载适用，即便每个成员单独看都有对应签名。遇到这种错误，先考虑接口是否本就该用联合参数配联合结果，或改用泛型/判别联合表达关联。

还要记住重载只描述合法调用，**不核对实现体是否兑现承诺**。实现可以写 `return x` 却声称返回数组，编译器只看实现签名是否兼容重载，不深入验证每条分支的真实返回。返回类型关联简单时，泛型或判别联合往往比重载更清楚；仅在确实需要多组调用关系时才用重载，避免签名列表与真实逻辑逐渐分离。

**对照实验**：钉住重载匹配、实现签名不可见、联合实参不匹配、实现可违背承诺。

```typescript
function wrap(x: string): string[];
function wrap(x: number): number[];
function wrap(x: string | number): (string | number)[] { return [x]; }

console.log(JSON.stringify(wrap("hi")));
console.log(JSON.stringify(wrap(42)));

// @ts-expect-error 实现签名对调用者不可见，boolean 不匹配任何重载（类型层性质，tsc 编译期验证）
wrap(true);
const sn: string | number = "a";
// @ts-expect-error 联合实参没有对应的重载签名
wrap(sn);

// 实现可以违背重载承诺，编译器不核对实现体
function liar(x: string): string[];
function liar(x: number): number[];
function liar(x: any): any { return x; }
const lied = liar("hi");          // 编译器认为这是 string[]
console.log(typeof lied, Array.isArray(lied));
```

```text
["hi"]
[42]
string false
```

`wrap("hi")` 匹配第一条返回 `["hi"]`；`wrap(true)` 和 `wrap(sn)` 被 `@ts-expect-error` 标记（boolean 无重载、联合实参整体不匹配）；`liar("hi")` 编译期是 `string[]`，运行时 `typeof` 却是 string、`Array.isArray` 为 false，证明实现违背了承诺。

**边界与常见误解**：实现签名不算公开重载，别指望调用者能用它。重载不验证远端请求、不强制分支正确。签名越多越难维护，简单关联优先用泛型。

**对应基础知识**：见原理深挖 8（泛型保留输入输出关联，是重载的常见替代）；函数类型与回调写法见本章深入精讲 TS03 · 2.4。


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
### 原理深挖 10 · 条件类型：分发行为与 infer 提取

**问题**：上面 `ToArray<string | number>` 得到 `string[] | number[]` 而不是 `(string|number)[]`，为什么联合会被"拆开"？`infer R` 又是怎么从函数类型里"抓"出返回类型的，它读的是真实值吗？

#### 把分发条件类型展开成两次判断

**机制推导**：条件类型 `T extends U ? X : Y` 是**类型层面**的关系选择，不在运行时执行任何 if。关键在**分发**：当被检查的位置是**裸类型参数** T 且代入的是联合时，编译器先把联合拆成各成员，分别求值再合并结果。所以 `Each<string | number>` 等于 `Each<string> | Each<number>` = `"text" | "other"`。把 T 包进元组 `[T] extends [string]` 就关闭了分发——此时检查的是"整个联合能否赋给 string"，`string | number` 不能，于是整体得 `"other"`。这就是"逐成员选择"与"整体判断"的区别。

`infer` 是在条件为真的分支里**声明一个待推断的类型变量**，从满足指定结构的类型中提取组成部分：`T extends (...args:any[]) => infer R ? R : never` 匹配函数结构并抓出返回类型，`T extends readonly (infer U)[] ? U : never` 抓出数组元素。它操作的是类型，不是读取真实数组里的某个值。匹配失败走 `never` 分支，`never` 在联合里不贡献正常成员，这正是 `Exclude` 等工具类型"筛掉"成员的原理。

设计复杂类型时，先手算单个输入，再手算联合、空分支（`never`）与不匹配输入，避免递归表达式变成无人能解释的黑盒。类型运算有编译成本和可读性边界，别只为省几行声明而无限嵌套。

**对照实验**：钉住分发 vs 整体、infer 提取、never 分支。

```typescript
type Eq<A, B> = [A] extends [B] ? ([B] extends [A] ? true : false) : false;
function assertType<T extends true>(): void {}

type Each<T> = T extends string ? "text" : "other";
type Whole<T> = [T] extends [string] ? "text" : "other";

// 类型层性质，tsc 编译期验证：分发 vs 整体
assertType<Eq<Each<string | number>, "text" | "other">>();
assertType<Eq<Whole<string | number>, "other">>();

type Item<T> = T extends readonly (infer U)[] ? U : never;
assertType<Eq<Item<readonly number[]>, number>>();
assertType<Eq<Item<string>, never>>();

type Ret<T> = T extends (...args: any[]) => infer R ? R : never;
assertType<Eq<Ret<() => string>, string>>();

// 运行时可验证的部分：条件类型不产生任何运行时代码
const item: Item<number[]> = 3;
console.log(item);
```

```text
3
```

`Each` 分发得 `"text" | "other"`、`Whole` 整体判断得 `"other"`、`Item<string>` 匹配失败得 never，都是类型层性质（`tsc` 验证）；运行时只有 `item` 输出 3，证明条件类型本身不产生代码。

**边界与常见误解**：分发只发生在裸类型参数位置，包元组即关闭。`infer` 抓的是类型不是值。递归条件类型要有终止条件，否则类型死循环。[条件类型与 infer](https://www.typescriptlang.org/docs/handbook/2/conditional-types.html)

**对应基础知识**：见原理深挖 12（映射类型常与条件类型组合）；工具类型 `Exclude`/`Extract`/`ReturnType` 见本章深入精讲 TS03 · 2.3；联合与 never 见原理深挖 5。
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
### 原理深挖 11 · 模板字面量类型：字符串形态的笛卡尔积

**问题**：上面 `` type Greet = `Hello, ${string}!` `` 把字符串模板写进了类型，它和运行时的模板字符串是一回事吗？`ExtractParam<'/:userId/post/:postId'>` 能"解析"出参数名，那收到一个真实 URL 字符串时它会自动校验吗？

**机制推导**：模板字面量类型把**字符串形态的组合提升到类型层**。`` `${Resource}:${Action}` `` 里若 Resource 是 `user | order`、Action 是 `created | deleted`，编译器按**笛卡尔积**展开成四个具体字面量的联合。它描述的是"合法字符串集合"，由组成部分推导而来，和运行时模板字符串（求值产生一个字符串）完全不同——类型层不产生任何运行时代码，也不会自动解析或校验收到的字符串。

联合在多个位置组合时成员数会相乘：两个位置各 n、m 个成员就产生 n×m 个。这适合受控协议里的有限命名关系，但超大组合会让检查变慢、错误信息难读。`Uppercase`/`Capitalize` 等内置大小写工具、以及配合 `infer` 的递归提取（如路由参数），都是在类型层对字符串形态做运算。

关键边界：从外部文本进入时，仍要检查实际形态与业务允许集合。用断言把任意字符串标成事件名会绕过保护——`"user:updated" as EventName` 编译通过，值却原样是非法字符串。若需要解析后得到资源与动作，应让解析函数返回经过验证的结构，而不是只承诺一个好看的字符串类型。

**对照实验**：钉住笛卡尔积、断言绕过、运行时解析须自写。

```typescript
type Eq<A, B> = [A] extends [B] ? ([B] extends [A] ? true : false) : false;
function assertType<T extends true>(): void {}

type Resource = "user" | "order";
type Action = "created" | "deleted";
type EventName = `${Resource}:${Action}`;

// 类型层性质，tsc 编译期验证：笛卡尔积 2×2=4
assertType<Eq<EventName, "user:created" | "user:deleted" | "order:created" | "order:deleted">>();

const ok: EventName = "user:created";
// @ts-expect-error "user:updated" 不在组合集合里
const bad: EventName = "user:updated";

// 断言绕过检查，值原样通过
const forged = "user:updated" as EventName;
console.log(forged);

// 运行时解析要自己写，并校验业务允许集合
function parseEvent(s: string): { resource: Resource; action: Action } | null {
  const [r, a] = s.split(":");
  if ((r === "user" || r === "order") && (a === "created" || a === "deleted")) {
    return { resource: r, action: a };
  }
  return null;
}
console.log(JSON.stringify(parseEvent("order:deleted")));
console.log(parseEvent("user:updated"));
```

```text
user:updated
{"resource":"order","action":"deleted"}
null
```

`EventName` 展开成四个合法组合（类型层性质）；`forged` 用断言把非法的 `user:updated` 原样放行；`parseEvent` 在运行时真正校验，合法返回结构、非法返回 null。

**边界与常见误解**：模板字面量类型不做运行时解析，`infer` 提取的是类型不是真实子串。组合爆炸会拖慢编译。断言能骗过编译器，外部字符串必须运行时校验。

**对应基础知识**：见原理深挖 10（条件类型分发与 infer，路由参数提取依赖它）；字面量联合见原理深挖 5；运行时解析与校验见原理深挖 6。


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
### 原理深挖 12 · 映射类型：按键变换与浅层工具类型

**问题**：上面 `MyPartial<T> = { [K in keyof T]?: T[K] }` 一行就把所有字段变可选，`[K in keyof T]` 到底在遍历什么？`Omit<User,'pwd'>` 号称"排除 pwd"，那把真实对象传出去时 pwd 会被删掉吗？`Partial` 会让嵌套对象也逐层可选吗？

**机制推导**：映射类型按**属性键**生成新约束。`keyof T` 取得 T 所有键组成的联合，`[K in keyof T]` 逐键遍历，`T[K]` 取该键对应的值类型；在遍历中可以给每个属性加 `?`（可选）、`readonly`（只读），或用 `as` 子句**重映射键名**（如把 `name` 改成 `getName`）。它改变的是检查器看到的结构，**不会实际复制对象或修改属性描述符**——运行时没有任何代码生成。

`Partial`/`Readonly`/`Pick`/`Omit` 都是这些运算的常用组合，且通常是**浅层**的：`Partial<T>` 只让顶层字段可选，嵌套对象不会自动逐层变可选；`Readonly<T>` 也只锁顶层，不能据此认为内部数组在运行时被冻结。要深层效果得自己写递归映射（见本周练习 `DeepReadonly`）。

由此推出安全要点：`Pick`/`Omit` 不会替你从真实网络对象删除字段。`Omit<User,'pwd'>` 只在类型层去掉 pwd，把一个含 pwd 的宽对象赋给它（经变量绕过多余属性检查）后，`JSON.stringify` 照样输出 pwd。部分更新模型尤其要区分"缺字段"与"显式清空"，别把完整模型套上 Partial 就承诺所有组合都合法。静态结构变换之后，运行时仍要按相同协议构造、校验、应用数据。

**对照实验**：钉住 Omit 类型层去键、运行时不删字段、Partial 浅层、键重映射。

```typescript
type Eq<A, B> = [A] extends [B] ? ([B] extends [A] ? true : false) : false;
function assertType<T extends true>(): void {}

type User = { id: number; name: string; pwd: string };
type MyPartial<T> = { [K in keyof T]?: T[K] };
type PublicUser = Omit<User, "pwd">;

// 类型层性质，tsc 编译期验证：Omit 在类型层去掉 pwd
assertType<Eq<keyof PublicUser, "id" | "name">>();

// @ts-expect-error 新鲜字面量里的 pwd 被拒绝
const leak: PublicUser = { id: 1, name: "tom", pwd: "x" };

// 但 Omit 不会从真实对象删字段
const full = { id: 1, name: "tom", pwd: "x" };
const assigned: PublicUser = full;   // 宽赋窄：变量绕过多余属性检查
console.log(JSON.stringify(assigned));
console.log("pwd" in assigned);

// Partial 只作用顶层（类型层性质，tsc 编译期验证）
type Nested = { profile: { name: string } };
assertType<Eq<MyPartial<Nested>["profile"], { name: string } | undefined>>();

// 键重映射：as 子句改写键名
type Getters<T> = { [K in keyof T as `get${Capitalize<string & K>}`]: () => T[K] };
assertType<Eq<keyof Getters<{ name: string }>, "getName">>();
const g: Getters<{ name: string }> = { getName: () => "tom" };
console.log(g.getName());
```

```text
{"id":1,"name":"tom","pwd":"x"}
true
tom
```

`assigned` 类型是 `PublicUser` 却仍序列化出 pwd、`"pwd" in assigned` 为 true，证明 Omit 不删运行时字段；`MyPartial<Nested>["profile"]` 仍是完整对象（只顶层可选）；`Getters` 把键 `name` 重映射成 `getName`。

**边界与常见误解**：映射类型不复制对象、不改属性描述符。`Partial`/`Readonly` 是浅层，深层要递归。`Omit` 不去运行时字段，出站要显式重建。[映射类型](https://www.typescriptlang.org/docs/handbook/2/mapped-types.html)

**对应基础知识**：见本章深入精讲 TS03 · 2.3（`keyof` 与工具类型）；条件类型与键重映射的配合见原理深挖 10；模板字面量键名见原理深挖 11。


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
### 原理深挖 13 · 装饰器：类定义期的方法替换与契约保全

**问题**：上面 `@log` 贴在方法上就能在调用前打印日志，它是什么时候执行的——每次调用，还是类定义时？为什么包装器里少写一个 `return`，日志看着正常、方法却"坏"了？TS 5 的新装饰器和旧 `experimentalDecorators` 能混用吗？

**机制推导**：装饰器是**类定义期**的转换，不是"调用前加一段函数"。以旧模型的方法装饰器为例，它接收 `(target, key, descriptor)`，在类定义时执行一次，通过改写 `descriptor.value` 把原方法替换成包装器；此后每次调用走的都是这个包装器。现代（Stage 3）装饰器接收被装饰值与上下文，按协议返回替代方法或登记初始化行为，参数模型、支持能力、元数据配合都与旧版不同，两套不能混用。

包装器的责任是**保全原方法契约**：保留 `this`（用 `function` 而非箭头函数、`orig.apply(this, args)`）、保留参数、保留返回值，以及异步和异常语义。若丢掉 `return`，原方法的返回值就被吞成 undefined；若把拒绝的 Promise 变成正常 undefined，即使日志打印成功，调用方拿到的结果已经错了。多个装饰器的应用与初始化次序还要按实际标准核对。

由此推出实践要点：用某框架前先确认它要哪种装饰器模型和构建配置，再看生成后的 JavaScript 与最小运行例。"当前编译器认识这个语法"不等于"所有旧装饰器库都兼容"。装饰器是少数会生成运行时代码的 TS 语法，和原理深挖 1 的"纯擦除"恰成对照。

**对照实验**：用旧模型（`experimentalDecorators: true`，与上面示例一致）对比"保全返回值"与"丢掉返回值"。

```typescript
function assert(cond: boolean): void { if (!cond) throw new Error("assert"); }

// 正确的包装器：保留 this、参数、返回值
function log(target: any, key: string, desc: PropertyDescriptor) {
  const orig = desc.value;
  desc.value = function (this: any, ...args: any[]) {
    console.log(`call ${key}`);
    return orig.apply(this, args);
  };
}

// 错误的包装器：丢掉返回值
function broken(target: any, key: string, desc: PropertyDescriptor) {
  const orig = desc.value;
  desc.value = function (this: any, ...args: any[]) {
    console.log(`call ${key}`);
    orig.apply(this, args); // 没有 return
  };
}

class Api {
  @log
  get(id: number) { return { id }; }

  @broken
  lost(id: number) { return { id }; }
}

const api = new Api();
const good = api.get(7);
assert(good.id === 7);
console.log(JSON.stringify(good));
const bad = api.lost(7);
console.log(bad);
```

```text
call get
{"id":7}
call lost
undefined
```

`@log` 保全返回值，`get(7)` 拿到 `{id:7}`；`@broken` 少了 `return`，`lost(7)` 日志照常打印却返回 undefined——契约已被破坏。两次 `call` 日志都在调用时出现，但替换发生在类定义期。

**边界与常见误解**：箭头函数包装器会丢 `this`。异步方法要保留 Promise 链，别把拒绝吞成正常值。新旧装饰器模型参数不同，不能混用；旧模型需 `experimentalDecorators: true`。[两套模型的区别](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-0.html)

**对应基础知识**：见原理深挖 1（类型擦除——装饰器恰是少数生成运行时代码的语法）；类方法与 `this` 的运行时机制在 JS 篇 W04〈原型与继承〉、W02〈函数与 this〉展开。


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
### 原理深挖 14 · 综合：静态契约、运行时校验与状态一致

**问题**：上面 `pick<T, K extends keyof T>` 把泛型、约束、工具类型串了起来，可一个真实项目里"类型都对了"为什么界面还会显示过期结果？静态契约、运行时校验、界面状态这三层该怎么对齐？

**机制推导**：综合项目要让三层保持**同一语义**。第一层静态契约：外部响应先作为 `unknown` 进入，经校验器构成可用模型（原理深挖 6、8）；第二层运行时校验：坏 JSON、超时、空结果在边界被拦住并分类（原理深挖 1）；第三层界面状态：用带判别字段的联合表示加载、成功、失败，避免"有错误却仍显示旧成功结果"的模糊组合（原理深挖 5）。三层缺一层，类型正确也不等于程序正确。

关键推导在**请求交错**：多个请求并发时，先发的请求可能后返回。若不加辨别地把任何结果写进状态，旧响应就会覆盖新结果——这是类型完全正确、运行时却出错的典型。解法是为每次请求分配标识或版本，应用结果前核对它仍属于当前操作；不属于就丢弃。取消旧请求能减少无用工作，但取消本身不能证明旧结果永远不会被处理，核对标识才是那道闸。

最后要同时核对两类证据：**编译错误样本**（不兼容调用被拒绝，如 `pick(u,['xxx'])`）和**运行失败样本**（坏 JSON、超时、空结果、旧响应被正确处理）。两类合在一起，才把"有类型的代码"推进为"边界清楚的程序"。

**对照实验**：钉住"过期响应被丢弃、当前响应被应用"。

```typescript
function assert(cond: boolean): void { if (!cond) throw new Error("assert"); }

type State =
  | { kind: "loading"; requestId: number }
  | { kind: "success"; requestId: number; data: string }
  | { kind: "error"; requestId: number; message: string };

// 应用结果前核对请求标识，过期响应丢弃
function applyResult(state: State, requestId: number, data: string): State {
  if (requestId !== state.requestId) return state;
  return { kind: "success", requestId, data };
}

let state: State = { kind: "loading", requestId: 1 };
state = { kind: "loading", requestId: 2 };   // 用户发起新请求
state = applyResult(state, 1, "旧结果");     // 请求 1 迟到
assert(state.kind === "loading");
console.log(state.kind);
state = applyResult(state, 2, "新结果");
assert(state.kind === "success" && state.data === "新结果");
console.log(JSON.stringify(state));
```

```text
loading
{"kind":"success","requestId":2,"data":"新结果"}
```

请求 1 的结果迟到时 `requestId` 不匹配当前 2，被丢弃，状态仍是 loading；请求 2 的结果匹配，才进入 success。判别联合让每个状态只带自己的字段，`assert` 钉住了这两步。

**边界与常见误解**：取消旧请求不等于旧结果不会被处理，仍要核对标识。类型正确不保证时序正确。别把三层混成一个模糊判断：边界校验、状态判别、业务授权各管一段。

**对应基础知识**：对应本章深入精讲〈运行时校验与错误边界〉（TS04 · 2.3 错误分类与可重试性）；判别联合与状态建模见原理深挖 5；泛型契约见原理深挖 8；边界擦除见原理深挖 1。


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
