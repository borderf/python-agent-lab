# W02 - 函数与 this

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W02-%E5%87%BD%E6%95%B0%E4%B8%8Ethis.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

> 本周目标：把 JS 函数玩明白。重点是 `this` 的 5 种绑定（这是 JS 区别于 Python 的最大坑），以及箭头函数为何不绑 this。结束时你应该能手写 `myCall / myApply / myBind`。

## 原理主线（先读这里）

本章 5 个原理深挖按 3 个阶段递进：先回答"函数是什么"，再回答"调用时 this 和参数怎么定"，最后把绑定固化下来。

| 阶段 | 回答的问题 | 深挖（建议阅读顺序） |
| --- | --- | --- |
| 1 函数是什么 | 为什么声明能先用后写，函数为什么能当值传？ | [函数是一等对象：提升发生在执行之前](#原理深挖-1--函数是一等对象提升发生在执行之前) |
| 2 调用时的绑定 | this 和参数由谁、在哪一刻决定？ | [箭头函数的词法 this：定义时捕获，调用时不改](#原理深挖-2--箭头函数的词法-this定义时捕获调用时不改) → [参数绑定：默认值只认 undefined，arguments 不是数组](#原理深挖-3--参数绑定默认值只认-undefinedarguments-不是数组) → [this 在调用点确定：绑定规则与优先级](#原理深挖-4--this-在调用点确定绑定规则与优先级) |
| 3 固化绑定 | 怎样把 this 与参数永久钉住？ | [bind 的不可变绑定：内部槽位与闭包模拟的差距](#原理深挖-5--bind-的不可变绑定内部槽位与闭包模拟的差距) |

深挖 2 放在深挖 4 之前读：先认识"定义时捕获"这个例外，再看 this 的五条调用规则，才能理解箭头函数为什么不受它们约束。深挖 3 与深挖 4 回答同一个问题——调用时到底绑定了什么；深挖 5 把两者一起固化，是本章结论的落点。

---

## 1. 函数声明 vs 函数表达式

```javascript
// 声明式：会被"提升"到顶部
function add(a, b) { return a + b; }
console.log(add(1, 2)); // 即使写在前面也能调用

// 表达式：不提升
const sub = function(a, b) { return a - b; };
// console.log(sub(1, 2)); 写在 const 前会报 ReferenceError
```

| 形式 | 提升 | 推荐场景 |
|------|------|---------|
| 声明 `function f(){}` | 整个提升 | 顶层工具函数 |
| 表达式 `const f = function(){}` | 不提升 | 大多数情况 |
| 箭头 `const f = () => {}` | 不提升 | 短小函数、回调 |

> **类比 Python**：Python 的 `def f():` 必须先定义后调用，类似 JS 的"表达式"。JS 的"声明式提升"是独有的小坑。

<!-- course-supplement: 1. 函数声明 vs 函数表达式 -->
### 原理深挖 1 · 函数是一等对象：提升发生在执行之前

**问题**：表格里声明式"整个提升"、表达式"不提升"，可 `add(1, 2)` 写在定义之前为什么能跑通，`const sub` 提前调用却报 ReferenceError？差别发生在哪个阶段？

**机制推导**：JS 引擎处理脚本分两个阶段。先是编译与实例化：扫描整段代码，为作用域登记所有绑定——函数声明在这一步就把"名字 → 完整函数对象"登记完毕；`const`/`let` 的名字也登记，但标记为"未初始化"，要等执行阶段跑到那一行才赋值。之后才逐行执行。所以提升不是把代码搬到文件顶部，而是**绑定在作用域初始化时就已就绪**：执行第一行时 `add` 已可调用，`sub` 还在暂时性死区（TDZ），访问即抛 ReferenceError。

再深一层：函数是**一等对象**，和数字一样可以存进变量、塞进数组、当参数传递、当返回值交出，甚至挂自定义属性。声明与表达式的区别只在"名字何时绑定到函数对象"，函数对象本身没有区别。正因函数是值，`fns = { add, sub }` 与 `arr.map(f => f(6, 2))` 才成立。推荐场景由此而来：顶层工具函数用声明式，任何位置可调；其余用 `const` + 表达式，绑定晚、不可重赋值，阅读顺序与执行顺序一致。

**对照实验**：先预测输出再运行，验证"声明已就绪、表达式在死区"，以及函数能被当作值传递。

```javascript
import assert from 'node:assert/strict';

console.log(hoisted(1, 2));            // 声明在执行前已绑定
function hoisted(a, b) { return a + b; }

try {
  later(1, 2);                         // const 绑定还在暂时性死区
} catch (e) {
  console.log(e.name);
}
const later = function (a, b) { return a - b; };

hoisted.tag = '工具函数';               // 函数是对象，能挂属性
assert.equal(hoisted.tag, '工具函数');
const fns = { add: hoisted, sub: later };
assert.equal(fns.add(10, 4), 14);
assert.deepEqual([hoisted, later].map(f => f(6, 2)), [8, 4]);
console.log(fns.sub(10, 4));
```

```text
3
ReferenceError
6
```

第一行证明声明式函数定义前就能调用；ReferenceError 证明 const 绑定在赋值行之前不可访问；最后证明函数可像普通值一样存储、遍历、调用。

**边界与常见误解**：提升不是"引擎偷偷挪代码"，函数体仍在调用时才执行。`var` 的函数表达式只提升名字不提升值，提前调用得到 TypeError 而非 ReferenceError。避免在 `if` 块内写函数声明，块级函数声明有历史兼容差异。TDZ 让"先用后定义"第一时间暴露，而不是悄悄拿到 undefined。

**对应基础知识**：本节表格与 Python 类比是入口；第 2 节「箭头函数」同走表达式路径，第 5 节「高阶函数三剑客」把函数当参数正是"一等对象"的应用。W03「闭包与作用域」讲作用域链与绑定保存，W08「模块系统与工程化」的顶层执行顺序建立在同一套两阶段模型上。Python 的 `def` 执行到才绑定，没有提升，这正是上文类比的差异。下一步深挖 2 看箭头函数怎样改变 this 的归属。

<!-- /course-supplement -->

## 2. 箭头函数

```javascript
const add = (a, b) => a + b;            // 单表达式自动 return
const square = x => x * x;              // 单参数可省括号
const log = () => console.log('hi');    // 无参数必须写 ()
const make = x => ({ value: x });       // 返回对象字面量要套 ()
```

箭头函数 vs 普通函数 5 大区别：
1. **没有自己的 `this`**（继承外层）
2. **没有 `arguments`**（用 `...args` 替代）
3. **不能用作构造函数**（`new` 会报错）
4. **没有 `prototype`**
5. **不能 `yield`**（不能写 generator）

<!-- course-supplement: 2. 箭头函数 -->
### 原理深挖 2 · 箭头函数的词法 this：定义时捕获，调用时不改

**问题**：5 大区别里"没有自己的 this"最抽象。普通函数的 this 由调用方式决定（第 6 节展开），箭头的 this 由什么决定？为什么提取出来、甚至用 `call` 强行指定都改不了？

**机制推导**：普通函数每次被调用，引擎都新建执行上下文，按调用形式现场计算 this 填入。箭头函数**不创建自己的 this 绑定**：函数体里的 this 像普通变量一样沿作用域链向外找，直到最近一层拥有 this 的外层函数。它在**外层函数执行的那一刻**被捕获，之后固定不变。

由此推出连锁结论。外层函数每执行一次就产生新的 this 环境，同一段箭头代码在不同次执行中捕获不同 this——"词法"指定义时的执行环境，不是源码位置。call/apply/bind 的原理是替换"本次调用的 this 绑定"，箭头没有这个槽位，thisArg 被直接忽略。new 需要 [[Construct]] 内部方法与 prototype，箭头皆无，故抛 TypeError；arguments 也是普通函数调用时才创建的局部对象，箭头同样没有。五条区别不是零散记忆点，而是同一设计决策的连锁结果：箭头被刻意做成"轻量、词法绑定"的函数，把 this 控制权交给外层。

**对照实验**：让外层函数以不同 this 执行，观察箭头捕获结果；再尝试 call 改写与 new 构造。

```javascript
import assert from 'node:assert/strict';

function makeReader() {
  return () => this && this.tag;      // 箭头在 makeReader 执行时捕获 this
}
const locked = makeReader.call({ tag: 'A' });
assert.equal(locked(), 'A');
assert.equal(locked.call({ tag: 'B' }), 'A');   // call 改不了箭头的 this
const fn = makeReader.call({ tag: 'C' });       // 提取后依然指向捕获时的对象
assert.equal(fn(), 'C');
const plain = makeReader();                     // 严格模式普通调用 this=undefined
assert.equal(plain(), undefined);

assert.equal('prototype' in function () {}, true);
assert.equal('prototype' in (() => {}), false);
try {
  new (() => {})();
} catch (e) {
  console.log('new 箭头函数:', e.name);
}
console.log(locked(), fn(), plain());
```

```text
new 箭头函数: TypeError
A C undefined
```

`locked.call({tag:'B'})` 仍返回 `'A'`，证明显式绑定对箭头无效；`plain()` 返回 undefined，证明捕获的就是外层调用时的 this；TypeError 证明箭头不能当构造函数。

**边界与常见误解**：箭头不是"更好的普通函数"。对象字面量不构成作用域层，`obj = { fn: () => this.x }` 捕获的是外层 this，永远拿不到 obj；ESM 顶层 this 是 undefined，顶层箭头亦然。正确姿势：方法用普通函数写，方法内回调用箭头继承方法的 this。需要全部实参时用 `(...args) => {}`，不要找 arguments。

**对应基础知识**：本节 5 大区别清单是结论，本块给出统一成因；第 6 节「this 的 5 种绑定」规则 5 与第 9 节练习 2 的 this 谜题都依赖"定义时捕获"模型；第 3 节剩余参数是 arguments 的替代品。W03「闭包与作用域」的作用域链正是箭头捕获 this 的查找机制；W06「DOM 与事件」回调 this 丢失的修复方案建立在此。承接深挖 1 的一等对象；下一步深挖 3 解释调用时参数怎样绑定。

<!-- /course-supplement -->

## 3. 默认参数 + 剩余参数

```javascript
function greet(name = '陌生人', greeting = '你好') {
  return `${greeting}, ${name}!`;
}
greet();                  // '你好, 陌生人!'
greet('Tom');             // '你好, Tom!'

// 剩余参数：把"剩下的"打包成数组
function sum(...nums) {
  return nums.reduce((a, b) => a + b, 0);
}
sum(1, 2, 3, 4);          // 10
```

> 类比 Python：`def greet(name='陌生人')` 一样，`*args` ↔ `...nums`。

<!-- course-supplement: 3. 默认参数 + 剩余参数 -->
### 原理深挖 3 · 参数绑定：默认值只认 undefined，arguments 不是数组

**问题**：`greet()` 拿到默认值"陌生人"，那 `greet(null)`、`greet(0)`、`greet('')` 呢？arguments 和 `...nums` 都能收集实参，是同一东西的两种写法，还是两套机制？

**机制推导**：调用时引擎按参数表从左到右绑定实参。默认值的触发条件被精确定义为**实参严格等于 undefined**（含根本没传）。null、0、''、false 都是有意义的值，照单全收。Python 常拿 None 当"没传"的哨兵，JS 把"没传"与"传了 null"分得更严。默认值表达式每次调用才求值，且可引用左边已绑定的参数，故 `function f(a, b = a * 2)` 合法。

arguments 是普通函数（非箭头）调用时自动创建的**类数组对象**：有 length 和下标，没有数组方法，`Array.isArray` 为 false。历史包袱：非严格模式下它与命名参数联动，改 `arguments[0]` 会同步改参数；严格模式切断联动。ESM 与 class 天然严格，现代代码里 arguments 永远独立。

剩余参数 `...nums` 把"未被前面参数认领的实参"打包成**真正的数组**，天然支持 reduce/map 等全部数组方法，必须放参数表最后。它就是 arguments 的官方替代品。

**对照实验**：钉住默认值触发边界、arguments 的类数组本质与严格模式下的独立性。

```javascript
import assert from 'node:assert/strict';

function greet(name = '陌生人', greeting = '你好') {
  return `${greeting}, ${name}!`;
}
assert.equal(greet(undefined, '嗨'), '嗨, 陌生人!');
assert.equal(greet(null), '你好, null!');      // null 不触发默认值
assert.equal(greet(''), '你好, !');            // 空串也不触发

function probe(a) {
  return { n: arguments.length, isArr: Array.isArray(arguments) };
}
assert.deepEqual(probe(1, 2, 3), { n: 3, isArr: false });

function mutate(a) {
  a = 99;
  return [a, arguments[0]];                    // 严格模式：互不联动
}
assert.deepEqual(mutate(1), [99, 1]);

function sum(...nums) { return nums.reduce((x, y) => x + y, 0); }
assert.equal(sum(1, 2, 3, 4), 10);
assert.equal(sum(), 0);                        // 剩余参数可以是空数组

function pair(a, b = a * 2) { return [a, b]; } // 默认值引用前面的参数
assert.deepEqual(pair(5), [5, 10]);
console.log(greet(null), probe(1, 2, 3).n, sum());
```

```text
你好, null! 3 0
```

`greet(null)` 输出 `你好, null!` 证明 null 不触发默认值；`mutate(1)` 得到 `[99, 1]` 证明严格模式下参数与 arguments 已解耦；`sum()` 得 0 证明剩余参数兜底为空数组。

**边界与常见误解**：最常见误解是"传了假值就用默认值"——只有 undefined 算没传，想把 null 也当缺省要写 `name ?? '陌生人'`。默认值每次调用重新求值，`f(arr = [])` 不会像 Python 可变默认参数那样跨调用共享。箭头内访问 arguments 会找到外层的或直接报错，统一用剩余参数；转数组用 `[...arguments]`。

**对应基础知识**：本节代码与 `*args` ↔ `...nums` 类比是入口；第 2 节「箭头函数」区别 2 指出箭头没有 arguments；第 4 节「解构赋值」参数解构的默认值遵循同一条"只认 undefined"规则；第 5 节 reduce 的用法在 sum 中再现。W09「TypeScript 完全指南」会加类型标注，规则不变。承接深挖 2 的调用模型；下一步深挖 4 把 this 的五条规则统一到调用点。

<!-- /course-supplement -->

## 4. 解构赋值

```javascript
// 数组解构
const [a, b, c] = [1, 2, 3];
const [first, ...rest] = [1, 2, 3, 4];   // first=1, rest=[2,3,4]
const [x = 10] = [];                      // 默认值 x=10

// 对象解构
const { name, age } = { name: 'Tom', age: 18 };
const { name: n2 } = { name: 'Tom' };     // 重命名 n2='Tom'
const { city = '未知' } = {};              // 默认值

// 函数参数直接解构
function showUser({ name, age = 0 }) {
  console.log(name, age);
}
showUser({ name: 'Tom' });    // Tom 0
```

> 类比 Python：`a, b, c = [1,2,3]` 类似数组解构。对象解构 Python 没有，是 JS 的便利之一。

## 5. 高阶函数三剑客

"高阶函数"= 接受函数为参数，或返回函数。

```javascript
const nums = [1, 2, 3, 4, 5];

// map：一对一变换
nums.map(x => x * 2);                   // [2,4,6,8,10]

// filter：筛选
nums.filter(x => x % 2 === 0);          // [2,4]

// reduce：累积成单值
nums.reduce((acc, x) => acc + x, 0);    // 15

// 链式
const result = nums
  .filter(x => x > 2)        // [3,4,5]
  .map(x => x * 10)          // [30,40,50]
  .reduce((a, b) => a + b);  // 120
```

> 类比 Python：`map/filter/reduce` 概念一致，但 Python 更推荐列表推导 `[x*2 for x in nums]`。JS 没有列表推导，链式 API 是首选。

## 6. `this` 的 5 种绑定（JS 最大坑）

> Python 的 `self` 必须显式写在第一个参数；JS 的 `this` 是隐式的，调用方式决定 `this` 指向。

### 规则 1：默认绑定（普通调用）
```javascript
function show() { console.log(this); }
show();
// 严格模式 → undefined
// 非严格 → window / global
```

### 规则 2：隐式绑定（作为方法调用）
```javascript
const user = {
  name: 'Tom',
  hi() { console.log(this.name); }
};
user.hi();        // 'Tom'   this = user
const fn = user.hi;
fn();             // undefined  this 丢了！
```

### 规则 3：显式绑定（call / apply / bind）
```javascript
function intro(city, hobby) {
  console.log(`${this.name} 来自 ${city}，喜欢 ${hobby}`);
}
const tom = { name: 'Tom' };

intro.call(tom, '北京', '写代码');         // 参数挨个传
intro.apply(tom, ['北京', '写代码']);      // 参数装数组
const bound = intro.bind(tom, '北京');     // 返回新函数，this 锁死
bound('写代码');                            // 后续可继续传参
```

| 方法 | 立即调用 | 参数形式 | 返回 |
|------|---------|---------|------|
| `call` | ✅ | 逐个 | 调用结果 |
| `apply` | ✅ | 数组 | 调用结果 |
| `bind` | ❌ | 逐个 | 新函数 |

### 规则 4：new 绑定
```javascript
function User(name) { this.name = name; }
const u = new User('Tom');
// new 自动：1) 创建空对象  2) this 指向它  3) 执行函数体  4) 返回它
console.log(u.name); // 'Tom'
```

### 规则 5：箭头函数（继承外层）
```javascript
const obj = {
  name: 'Tom',
  fn1: function() { return () => this.name; },  // 箭头继承 fn1 的 this
  fn2: () => this.name,                          // 箭头继承"定义时"外层
};
obj.fn1()();    // 'Tom'  内层箭头继承外层 fn1 的 this（=obj）
obj.fn2();      // undefined  fn2 的外层是全局，没有 name
```

### 优先级：new > 显式 > 隐式 > 默认

<!-- course-supplement: 6. `this` 的 5 种绑定（JS 最大坑） -->
### 原理深挖 4 · this 在调用点确定：绑定规则与优先级

**问题**：同一个 `hi`，`user.hi()` 拿到 `'Tom'`，提取成 `fn()` 就丢 this；bind 锁死 this，new 为什么还能抢走？五条规则背后有没有统一判定模型？

**机制推导**：统一模型：**this 不属于函数定义，而属于每一次调用**。引擎按引用的获取方式判定：`user.hi()` 是属性引用，引擎记下 base 对象 user，调用时填进本次执行上下文的 this 槽——隐式绑定。`const fn = user.hi` 只取出函数值，base 在赋值时丢弃，`fn()` 走默认绑定：严格填 undefined，非严格填全局对象。this 丢失是引用信息在传递中自然脱落。

call/apply 直接把 thisArg 塞进 this 槽；非严格函数把原始值装箱、把 null/undefined 换成全局对象，严格模式原样保留。new 创建新对象并接好原型链，填进 this 槽执行函数体，默认返回它——**函数体显式返回对象时会覆盖新对象**，返回原始值则被忽略。箭头没有 this 槽，五条规则全部失效（第 2 节）。

优先级可推导：new 穿透绑定函数，丢弃绑定的 this（预置参数仍生效）；显式压过隐式，隐式压过默认。判断 this 题只需四问：是不是 new → 有没有 call/apply/bind → 调用点有没有 base → 严格与否。

**对照实验**：钉住方法提取丢失、严格/非严格装箱差异、构造返回对象覆盖、new 穿透 bind 四个反直觉行为。

```javascript
import assert from 'node:assert/strict';

const user = { name: 'Tom', hi() { return this && this.name; } };
assert.equal(user.hi(), 'Tom');
const stolen = user.hi;
assert.equal(stolen(), undefined);             // 提取后 base 丢失 → 默认绑定

function showThis() { return this; }
assert.equal(showThis(), undefined);           // ESM 严格模式：不替换成全局
assert.equal(showThis.call(42), 42);           // 严格模式：原始值不装箱

const sloppy = Function('return this');        // Function 构造的函数默认非严格
assert.equal(typeof sloppy.call(42), 'object'); // 非严格：42 被装箱成 Number
assert.equal(sloppy.call(null), globalThis);    // 非严格：null 被换成全局对象

function Weird() { this.tag = 'instance'; return { tag: 'plain' }; }
assert.equal(new Weird().tag, 'plain');        // 返回对象覆盖新实例
function Normal() { this.tag = 'instance'; return 42; }
assert.equal(new Normal().tag, 'instance');    // 返回原始值被忽略

function Ctx(tag) { this.tag = tag; }
const target = { tag: 'bound' };
const Bound = Ctx.bind(target);
Bound('X');
assert.equal(target.tag, 'X');                 // 普通调用：this 锁死为 target
assert.equal(new Bound('N').tag, 'N');         // new 穿透 bind，用新对象
console.log(stolen(), new Weird().tag, new Bound('N').tag);
```

```text
undefined plain N
```

`stolen()` 输出 undefined 复现规则 2 的丢失；`new Weird()` 拿到 `'plain'` 证明返回对象会覆盖实例；`new Bound('N')` 拿到 `'N'` 证明 new 的优先级高于 bind。

**边界与常见误解**：别背"this 指向调用它的对象"——`fn()` 也是调用却没有对象，准确说是"指向调用点属性引用的 base"。装箱与全局替换只发生在非严格函数收到原始值/null 时，ESM 与 class 天然严格。new 绑定函数时预置参数仍生效。`setTimeout(obj.fn, 0)`、事件监听都是提取后丢失，修复靠 bind 或箭头包裹。

**对应基础知识**：本节规则 1–5 是结论层，本块给出调用点模型；第 2 节解释规则 5 为何独立；第 7 节「手写 myBind」用闭包模拟显式绑定；第 9 节练习 2 的 this 谜题可用"四问"逐行判定。W04「原型与继承」展开 new 的原型链接，W05「异步与事件循环」回调 this 丢失是同一机制的延时版本。承接深挖 2–3 的调用模型；下一步深挖 5 用闭包固化 this 与参数。

<!-- /course-supplement -->

## 7. 手写 `myBind`（面试高频）

```javascript
Function.prototype.myBind = function(ctx, ...preArgs) {
  const fn = this;                       // this 是要 bind 的原函数
  return function(...laterArgs) {
    return fn.apply(ctx, [...preArgs, ...laterArgs]);
  };
};

function intro(city, hobby) {
  return `${this.name}@${city}-${hobby}`;
}
const bound = intro.myBind({ name: 'Tom' }, '北京');
bound('写代码');   // 'Tom@北京-写代码'
```

`myCall / myApply` 类似（思路：把函数挂到 ctx 上调用，再删掉）：

```javascript
Function.prototype.myCall = function(ctx, ...args) {
  ctx = ctx ?? globalThis;
  const key = Symbol();
  ctx[key] = this;
  const result = ctx[key](...args);
  delete ctx[key];
  return result;
};
```

<!-- course-supplement: 7. 手写 `myBind`（面试高频） -->
### 原理深挖 5 · bind 的不可变绑定：内部槽位与闭包模拟的差距

**问题**：上面的 `myBind` 用闭包 + apply"实现"了 bind。原生 bind 特殊在哪？差距何时暴露？

**机制推导**：原生 bind 返回的是**绑定函数**，内部三槽位：[[BoundThis]] 存 this、[[BoundArgs]] 存预置参数、[[TargetFunction]] 存原函数。调用时引擎无视 thisArg，取 [[BoundThis]]、拼接参数转发原函数；再 bind 只是包一层，内层槽位先生效。**不可变性来自槽位读取顺序，而非运行时检查**。new 时引擎穿透到 [[TargetFunction]] 走 new 流程——第 6 节"new > 显式"的底层实现。

手写版用闭包模拟：把 ctx 与 preArgs 存进闭包，返回普通函数，调用时 `fn.apply(ctx, ...)` 转发。闭包版的 this 同样改不了——它不读自己的 this 槽，call 的 thisArg 被无视，与原生一致。真正的差距在 new：原生版被穿透，用原函数构造实例、接好原型链；手写版 new 出来的是包装函数的实例，值仍写进闭包里的 ctx——新实例空，原型链没接上。

myCall 反向利用隐式绑定：把函数临时挂成 ctx 的属性，用 `ctx[key](...)` 制造"有 base 的调用"让引擎填 this，用完删掉；Symbol 作键避免属性冲突。显式绑定因此能用"隐式绑定 + 闭包"两块积木搭出。

**对照实验**：call 都改不了 this，new 让差距立现；验证 myCall 的挂载与清理。

```javascript
import assert from 'node:assert/strict';

function intro(city, hobby) { return `${this.name}@${city}-${hobby}`; }
const tom = { name: 'Tom' };
const bound = intro.bind(tom, '北京');
assert.equal(bound('写代码'), 'Tom@北京-写代码');
assert.equal(bound.call({ name: 'Jerry' }, '上海'), 'Tom@北京-上海'); // call 改不了
const rebound = bound.bind({ name: 'Jerry' });
assert.equal(rebound('画画'), 'Tom@北京-画画');                       // 再 bind 也改不了

Function.prototype.myBind = function (ctx, ...preArgs) {
  const fn = this;
  return function (...laterArgs) {
    return fn.apply(ctx, [...preArgs, ...laterArgs]);
  };
};
const mine = intro.myBind(tom, '北京');
assert.equal(mine('写代码'), bound('写代码'));
assert.equal(mine.call({ name: 'Jerry' }, '画画'), 'Tom@北京-画画'); // 闭包版同样改不了

function Ctx(tag) { this.tag = tag; }
const ctxObj = { tag: 'bound' };
const NativeBound = Ctx.bind(ctxObj);
const MineBound = Ctx.myBind(ctxObj);
const n = new NativeBound('N');
assert.equal(n.tag, 'N');                    // new 穿透 bind，写入新实例
assert.equal(n instanceof Ctx, true);        // 原型链接回原函数
const m = new MineBound('M');
assert.equal(m.tag, undefined);              // 新实例是空的
assert.equal(m instanceof Ctx, false);       // 原型链也没接上
assert.equal(ctxObj.tag, 'M');               // 值写进了闭包里的 ctx

Function.prototype.myCall = function (ctx, ...args) {
  ctx = ctx ?? globalThis;
  const key = Symbol();
  ctx[key] = this;
  const result = ctx[key](...args);
  delete ctx[key];
  return result;
};
assert.equal(intro.myCall(tom, '北京', '写代码'), 'Tom@北京-写代码');
assert.equal(Object.getOwnPropertySymbols(tom).length, 0);            // 临时属性已清理
console.log(bound('写代码'));
console.log(new NativeBound('N').tag, new MineBound('M').tag);
```

```text
Tom@北京-写代码
N undefined
```

普通调用一致；new 后原生版拿到 `'N'`，手写版新实例却是 undefined——值写进闭包里的旧对象。

**边界与常见误解**：手写版缺 new 穿透与原型链衔接；别误以为"闭包版能被 call 改写"，差距只在 new 与 name/length 等元信息。bind 预置参数是柯里化最小形态，参数 bind 在前、调用在后拼接。对箭头函数 bind 无效（第 2 节：没有 this 槽）。myCall 的 `ctx ?? globalThis` 只处理 null/undefined，传原始值需区分严格/非严格，是第 6 节装箱规则的延伸。

**对应基础知识**：本节 myBind/myCall 是实验对象；第 6 节提供调用点模型与 new 穿透规则，第 2 节解释箭头为何免疫 bind。闭包保存 ctx/preArgs 的机制在 W03「闭包与作用域」展开；W05、W06 的 `obj.handle.bind(obj)` 修复复用本块结论。承接深挖 4 的绑定规则；主线至此：一等对象 → 词法 this → 参数 → 调用点 → bind 固化。

<!-- /course-supplement -->

## 8. 立即执行函数 IIFE

```javascript
(function() {
  console.log('我立即执行');
})();

(() => console.log('箭头版 IIFE'))();
```

历史用途：模块化（在没有模块系统的时代，靠 IIFE 隔离作用域）。今天用 ES Module 就行。

## 9. 实战练习

### 练习 1：手写 EventEmitter（Node 同款）
```javascript
class EventEmitter {
  constructor() { this.events = {}; }
  on(name, fn) {
    (this.events[name] ??= []).push(fn);
  }
  emit(name, ...args) {
    (this.events[name] || []).forEach(fn => fn(...args));
  }
  off(name, fn) {
    if (!this.events[name]) return;
    this.events[name] = this.events[name].filter(f => f !== fn);
  }
}
const bus = new EventEmitter();
bus.on('msg', x => console.log('收到', x));
bus.emit('msg', 'hello');   // 收到 hello
```

### 练习 2：this 谜题
```javascript
const obj = {
  x: 10,
  fn: function() { return this.x; },
  arrow: () => this.x,
};
console.log(obj.fn());                    // 10
console.log(obj.arrow());                 // undefined（this 指全局）
const f = obj.fn;
console.log(f());                          // undefined（默认绑定）
console.log(obj.fn.call({ x: 99 }));       // 99
```

### 练习 3：链式调用计算器
```javascript
class Calc {
  constructor(v = 0) { this.v = v; }
  add(x) { this.v += x; return this; }
  sub(x) { this.v -= x; return this; }
  mul(x) { this.v *= x; return this; }
  result() { return this.v; }
}
new Calc(10).add(5).sub(3).mul(2).result(); // 24
```

## 周末 Checklist

- [ ] 能默写箭头函数 5 大特性
- [ ] 看到任意函数能立即说出 `this` 指向
- [ ] 手写过 `myBind` 至少一次（不看答案）
- [ ] 能用 `map/filter/reduce` 链式处理数据
- [ ] 理解解构 + 默认参数 + 剩余参数

## 常见错误

1. **回调里 this 丢失**：`btn.onclick = obj.handle` → 用 `obj.handle.bind(obj)` 或箭头包裹
2. **箭头函数当方法**：`obj = { fn: () => this.x }` 永远拿不到 obj
3. **箭头函数当构造器**：`new (() => {})()` 直接报错
4. **`forEach` 不能 break**：用 `for...of` 或 `some/every`

## 资源

- 你不知道的 JavaScript（上卷）第 2 部分 this
- MDN this：https://developer.mozilla.org/zh-CN/docs/Web/JavaScript/Reference/Operators/this
