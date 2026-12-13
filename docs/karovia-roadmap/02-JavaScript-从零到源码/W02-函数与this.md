---
courseOwned: true
---

# Day38.1 · 函数调用与 this

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 方法单独拿出来，为什么找不到原对象？

把同一个函数交给按钮去调用，它还能记得原来属于谁吗？先看 `query.label()`。点号左边是 `query`，所以这次调用里的 `this` 就是它。

```js
const query = {
  word: "差旅",
  label() { return this.word }
}
const show = query.label.bind(query)
console.log(query.label(), show())
console.log(query.label.call({ word: "采购" }))
```

前两次输出“差旅”，最后一次输出“采购”。普通函数调用时，`obj.fn()` 把点号左边的对象作为 `this`。`call` 为这一次调用指定对象，`bind` 返回一个固定接收者的新函数。

写 `const fn = query.label` 只取出了函数。严格模式下直接调用 `fn()`，这里的 `this` 是 `undefined`，读取 `word` 会报错。把方法传给事件处理器时尤其容易丢掉这个关系。

箭头函数沿用定义位置外层的 `this`。在方法内部写 `() => this.word` 可以保留本次调用的对象。

### 函数交给别人以后怎么调用

在上一个例子后面写一个负责打印标题的函数。它只知道要调用传进来的函数，不知道原来的对象。

```js
function printLabel(getLabel) {
  console.log(getLabel())
}
printLabel(query.label.bind(query))
printLabel(() => query.label())
```

两次都能打印“差旅”。第一次先生成一个已经绑定 `query` 的函数。第二次交给它一个箭头函数，等真正调用时才执行 `query.label()`，点号左边仍然有对象。

再试着直接传 `query.label`。函数内部执行的将是 `getLabel()`。普通脚本和严格模式下 `this` 的取值可能不同，但这次调用都没有指定 `query`。遇到这类问题，先找到带圆括号的那一行。

### 同一段函数，两次借用

```js
function label() { return this.name }
const firstBook = { name: "月亮", label }
const secondBook = { name: "星空", label }
const fixed = label.bind(firstBook)
console.log(firstBook.label(), secondBook.label())
console.log(fixed.call(secondBook), label.call(secondBook))
```

两行都显示“月亮 星空”。第一行看点号左边是谁。第二行的 `call` 只为这一次调用指定接收者，而 `fixed` 创建时已经绑定了第一本书。把普通函数直接交给按钮当回调时，书的对象不会随它一起传过去。可以先绑定，也可以传 `() => firstBook.label()`，让回调执行时再从对象上取方法。

### 课后练习

**试一试**　先创建 `show`，再把 `query.word` 改成“休假”，调用 `show()` 得到什么？

<details class="course-answer">
<summary>核对思路</summary>

得到“休假”。`bind` 固定了对象，函数执行时才读取这个对象当前的属性。

</details>

**独立练习**

让同一个方法分别读出“采购”和“差旅”。把方法作为回调传出前绑定对象，确认两次输出仍分别属于原对象。

<!-- /course-reading -->

<details class="course-reference">
<summary>深入阅读 · 为什么有的函数能先调用再定义、箭头函数里的 this 从哪里来等</summary>

<!-- course-material -->

<a id="原理深挖-1--函数是一等对象提升发生在执行之前"></a>

## 原理深挖 1 · 为什么有的函数能先调用再定义

<!-- course-supplement: 原理深挖 1 · 为什么有的函数能先调用再定义 -->
普通函数声明在进入作用域时就已完成初始化。把函数表达式赋给 `const f` 则要等赋值语句执行。两种写法之后都可以把函数作为参数传递，区别在于从什么时候开始能用。

先预测输出再运行，验证"声明已就绪、表达式在死区"，以及函数能被当作值传递。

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

提升不是"引擎偷偷挪代码"，函数体仍在调用时才执行。`var` 的函数表达式只提升名字不提升值，提前调用得到 TypeError 而非 ReferenceError。避免在 `if` 块内写函数声明，块级函数声明有历史兼容差异。TDZ 让"先用后定义"第一时间暴露，而不是悄悄拿到 undefined。
<!-- /course-supplement -->

<a id="原理深挖-2--箭头函数的词法-this定义时捕获调用时不改"></a>

## 原理深挖 2 · 箭头函数里的 this 从哪里来

<!-- course-supplement: 原理深挖 2 · 箭头函数里的 this 从哪里来 -->
普通方法里创建的箭头函数，使用外层方法这次调用时的 `this`。稍后把箭头函数交给定时器，它仍能找到原来的对象。用 `call` 给这个箭头函数指定另一个对象也不会改变这一点。

让外层函数以不同 this 执行，观察箭头捕获结果。再尝试 call 改写与 new 构造。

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

箭头不是"更好的普通函数"。对象字面量不构成作用域层，`obj = { fn: () => this.x }` 捕获的是外层 this，永远拿不到 obj。ESM 顶层 this 是 undefined，顶层箭头亦然。正确姿势：方法用普通函数写，方法内回调用箭头继承方法的 this。需要全部实参时用 `(...args) => {}`，不要找 arguments。
<!-- /course-supplement -->

<a id="原理深挖-3--参数绑定默认值只认-undefinedarguments-不是数组"></a>

## 原理深挖 3 · 默认值什么时候生效

<!-- course-supplement: 原理深挖 3 · 默认值什么时候生效 -->
参数写成 `n = 3`，省略它或显式传 `undefined` 都会采用 3。传 `null` 或 0 则保留原值。`arguments` 记录实际传入的参数，读取剩余参数时也可以用 `...rest` 直接拿到数组。

验证默认值触发边界、arguments 的类数组本质与严格模式下的独立性。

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

最常见误解是"传了假值就用默认值"——只有 undefined 算没传，想把 null 也当缺省要写 `name ?? '陌生人'`。默认值每次调用重新求值，`f(arr = [])` 不会像 Python 可变默认参数那样跨调用共享。箭头内访问 arguments 会找到外层的或直接报错，统一用剩余参数。转数组用 `[...arguments]`。
<!-- /course-supplement -->

<a id="原理深挖-4--this-在调用点确定绑定规则与优先级"></a>

## 原理深挖 4 · 普通函数里的 this 由谁决定

<!-- course-supplement: 原理深挖 4 · 普通函数里的 this 由谁决定 -->
`obj.f()` 把 obj 交给函数当作 `this`。把 f 取出来单独调用，在严格模式下通常得到 `undefined`。想显式指定这一次调用的对象，可以写 `f.call(obj)`。

验证方法提取丢失、严格/非严格装箱差异、构造返回对象覆盖、new 穿透 bind 四个反直觉行为。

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

别背"this 指向调用它的对象"——`fn()` 也是调用却没有对象，准确说是"指向调用点属性引用的 base"。装箱与全局替换只发生在非严格函数收到原始值/null 时，ESM 与 class 天然严格。new 绑定函数时预置参数仍生效。`setTimeout(obj.fn, 0)`、事件监听都是提取后丢失，修复靠 bind 或箭头包裹。
<!-- /course-supplement -->

<a id="原理深挖-5--bind-的不可变绑定内部槽位与闭包模拟的差距"></a>

## 原理深挖 5 · bind 为什么能固定调用对象

<!-- course-supplement: 原理深挖 5 · bind 为什么能固定调用对象 -->
`const g = f.bind(a, 1)` 创建了新函数，保存原函数、接收对象和预先填入的参数。普通调用 `g.call(b, 2)` 时，f 仍收到 a 和参数 1、2。若原函数可以构造，`new g()` 则使用新建的实例。

call 都改不了 this，new 让差距立现。验证 myCall 的挂载与清理。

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

手写版缺 new 穿透与原型链衔接。别误以为"闭包版能被 call 改写"，差距只在 new 与 name/length 等元信息。bind 预置参数是柯里化最小形态，参数 bind 在前、调用在后拼接。对箭头函数 bind 无效（第 2 节：没有 this 槽）。myCall 的 `ctx ?? globalThis` 只处理 null/undefined，传原始值需区分严格/非严格，是第 6 节装箱规则的延伸。
<!-- /course-supplement -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W02-%E5%87%BD%E6%95%B0%E4%B8%8Ethis.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
