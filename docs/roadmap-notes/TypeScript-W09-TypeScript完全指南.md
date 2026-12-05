---
companionSource: docs/karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md
---

# W09-TypeScript完全指南 原理伴读

[基础课](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md) · [伴读目录](index.md)

按原课的标题和顺序展开。先用对应小节解释操作为何成立，再沿深读链接进入进阶教材。供应方接口的文档核对日期为 2026-12-05，具体可用性以实际模型与配置验证。

## ❓ 一、为什么需要 TypeScript？

**编译检查能提前排除哪些情况**

将外部 JSON 声明成 User 并不会插入验证代码。检查器在有契约的程序内部传播类型，生成的 JavaScript 继续按运行时对象执行。getName(null) 的潜在问题可在 strictNullChecks 下发现，但任意网络值、竞态或错误金额公式仍需边界验证与行为测试。

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-一为什么需要-typescript) · [继续系统精读](../typescript-book/01-类型只在编译期.md#3-原理讲解与推导)

## ⚙️ 二、安装 + tsconfig.json

**编译目标与模块解析分别影响哪里**

target 决定语法降级范围，lib 决定可见 API 声明，不会自动给旧浏览器安装这些 API。module 决定输出的模块形态，moduleResolution 决定编译器怎样找导入。paths 别名只解决类型解析时不代表 Node 也认识同样路径，要使运行宿主或打包器遵守同一映射。

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-二安装--tsconfigjson) · [继续系统精读](../typescript-book/07-模块构建与工程化.md#3-原理讲解与推导)

## 🧱 三、基础类型

**基础类型如何区分未知和任意**

unknown 要先检查再操作，any 允许大范围跳过检查。number 包含 NaN 与无穷，整数和金额范围仍需运行时约束。数组下标可能越界，noUncheckedIndexedAccess 将缺值风险反映到读取类型。把 null 与 undefined 是否允许写进字段契约，别只依赖默认值碰巧可用。

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-三基础类型) · [继续系统精读](../typescript-book/01-类型只在编译期.md#3-原理讲解与推导)

## 🏷️ 四、枚举 enum

**枚举的运行时形态怎样影响接口**

普通 enum 通常生成运行时代码，数值枚举可有反向映射，字面量联合则只存在于类型分析。外部收到一个字符串仍要检查是否在允许集合。协议字段建议固定序列化值，成员改名或重排数值时要考虑已有数据库与调用者。

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-四枚举-enum) · [继续系统精读](../typescript-book/02-联合收窄与状态.md#3-原理讲解与推导)

## ➕ 五、联合 | 与交叉 &

**联合和交叉如何组合允许值**

A | B 允许任一成员，只有两边都支持的操作可直接使用。A & B 要同时满足两种约束，两个同名字段分别要求 string 与 number 就不可能提供普通有效值。先画每种成员允许的对象，再判断组合是否扩大还是缩小集合。

### 从可构造的值推导联合与交叉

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

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-五联合--与交叉-) · [继续系统精读](../typescript-book/02-联合收窄与状态.md#3-原理讲解与推导)

## 🔍 六、类型守卫（缩窄）

**收窄为什么依赖可达分支**

检查 kind === "done" 后，编译器保留满足字面量条件的成员。提前 return 会让对应成员无法到达后续代码；重新赋值又改变此处的流类型。自定义 x is User 是程序员的承诺，错误实现也能误导检查器，所以验证器要用坏样本独立核对。

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-六类型守卫缩窄) · [继续系统精读](../typescript-book/02-联合收窄与状态.md#3-原理讲解与推导)

## 📐 七、interface vs type

**结构类型怎样判断兼容性**

一个值只要具备目标需要的结构，通常可赋给对应接口。对象字面量的额外属性检查更严格，并非任意对象都禁止附加字段。interface 可声明合并，type 可表示联合等表达式。选择应依据扩展与组合需求，真实接口字段仍由运行时契约约束。

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-七interface-vs-type) · [继续系统精读](../typescript-book/03-对象泛型与契约.md#3-原理讲解与推导)

## 🧬 八、泛型 Generics（核心！）

**泛型如何保留两个位置的对应**

`identity<T>(x:T):T` 让返回类型沿实参流转。若写成 unknown 输入和 unknown 输出，信息会丢失。约束 `T extends {id:string}` 允许函数安全读 id，却不允许凭空构造任意 T。函数若自己返回 `{id:"A"}`，无法保证调用者原本还要求哪些额外字段。

### 约束为什么不能让实现构造任意子类型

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

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-八泛型-generics核心) · [继续系统精读](../typescript-book/03-对象泛型与契约.md#3-原理讲解与推导)

## 📞 九、函数重载

**重载签名与实现为何要一起核验**

调用点按公开重载推断参数和返回值，实现签名必须能接住所有公开组合。运行时仍是同一个函数体，需要按实参检查分支。只有几个重载并不自动让实现知道该执行哪个分支，使用联合变量调用时还要确认有合适的签名覆盖它。

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-九函数重载) · [继续系统精读](../typescript-book/03-对象泛型与契约.md#3-原理讲解与推导)

## 🤯 十、条件类型 + infer

**条件类型在哪一步分发**

T extends U ? X : Y 在 T 是裸类型参数时对联合逐项分发。对 string | number 分别判断后再合并，和一次判断整个联合不同。用 [T] extends [U] 包起来可以抑制分发。infer 提取被匹配结构中的类型，失败分支应明确给 never 或其他结果。

### 把分发条件类型展开成两次判断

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

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-十条件类型--infer) · [继续系统精读](../typescript-book/03-对象泛型与契约.md#3-原理讲解与推导)

## 📝 十一、模板字面量类型

**模板类型怎样描述字符串集合**

类型层模板如 `event:${Name}` 能描述允许的拼接形式，输入字符串仍需解析。两个包含多个成员的联合相拼会形成组合，成员数按组合增长。外部协议最好验证完整字符串和分隔符转义，避免把有类型的本地生成器误当所有外部输入的保证。

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-十一模板字面量类型) · [继续系统精读](../typescript-book/03-对象泛型与契约.md#3-原理讲解与推导)

## 🔧 十二、Mapped Types + 内置工具类型

**映射类型怎样按键改变约束**

Partial 把字段变可选，Readonly 限制类型层的赋值，均不会深冻结运行对象。keyof 得到可用键的联合，T[K] 将该键和取值类型连起来。部分更新还要定义 undefined、null 和缺字段的不同含义，不能用 Partial 自动确定业务语义。

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-十二mapped-types--内置工具类型) · [继续系统精读](../typescript-book/03-对象泛型与契约.md#3-原理讲解与推导)

## 🎀 十三、装饰器（实验性 → Stage 3）

**装饰器模型为何要明确是哪一套**

TypeScript 的较新标准装饰器和 experimentalDecorators 旧模型有不同签名、初始化与元数据兼容性。库要求哪一套必须按配置与其版本核对。标准装饰器可以通过上下文安排初始化器，不能把旧 emitDecoratorMetadata 的行为套过来。[TypeScript 装饰器版本说明](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-0.html#decorators)

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-十三装饰器实验性--stage-3) · [继续系统精读](../typescript-book/07-模块构建与工程化.md#3-原理讲解与推导)

## 🏋️ 十四、综合实战

**全栈类型怎样穿过实际网络边界**

把后端固定响应样本交给前端解析器，先验证 unknown 再转成内部类型。让一个字段缺失、日期过期、响应乱序，分别核对验证、业务和状态更新。共享声明减少重复，但两端一起写错仍需独立样本发现。

[回看基础课本节](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md#-十四综合实战) · [继续系统精读](../typescript-book/18-部署与Capstone.md#3-原理讲解与推导)
