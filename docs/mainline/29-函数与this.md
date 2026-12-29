# 29 函数与this

> JavaScript 与浏览器　·　主课　·　本课焦点：传递回调时保留调用者　·　含验收约 2.5 小时

## 引子 · 直接点客户端的方法能查到数据，把方法交给按钮却出错了。

如果 `client.ask()` 里面读了 `this.url`，把它拆成 `const ask = client.ask; ask()` 会保留哪个调用者？

**学到什么程度**　分清普通调用、方法调用和箭头函数。手写完整 bind 可以后学。

**本课主线**　前半段函数写法、参数和解构都在说“函数是值，可以传来传去”；后半段的 this 恰恰是这个特点的副作用——函数一旦被单独拿出来调用，原来所属的对象就丢了。学完这一课你应该能用“调用点是谁”统一解释所有 this 现象，而不是背五种口诀。

## 第 1 步 · 取出一个方法，和调用它有什么区别

`client.ask` 取到函数，`client.ask()` 当场调用它。先对照 Python 里取出的实例方法，猜猜 JavaScript 会不会也替你记住原来的对象。
```js
const client = { url: "/ask", ask() { return this.url } }
const ask = client.ask
console.log(client.ask())
console.log(ask === client.ask)
```
两次拿到的是同一个函数。把最后一行换成 `console.log(ask())`，在 .mjs 文件中观察报错。既然函数没换，调用时少了谁？

### 函数声明 vs 函数表达式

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

<details>
<summary>按需展开 · 默认参数 + 剩余参数</summary>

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

</details>

<details>
<summary>按需展开 · 解构赋值</summary>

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

</details>

## 第 2 步 · 把一次调用拆成函数和接收者

### 案例推演 · 先预测结果，再看演示

看调用时点号左边是谁。普通方法被单独取出后，严格模式下独立调用的 this 是 undefined。把 `() => client.ask()` 交给按钮，回调执行时仍然明确通过 client 调用，就能取回原地址。

### `this` 的 5 种绑定（JS 最大坑）

> Python 的 `self` 必须显式写在第一个参数；JS 的 `this` 是隐式的，调用方式决定 `this` 指向。

#### 规则 1：默认绑定（普通调用）

普通函数裸调用 `show()`（前面没有 `对象.`、没有 `new`、没有 `call`）属于默认绑定，此时 `this` 只看当前是不是严格模式：非严格模式下兜底指向全局对象（浏览器 `window` / Node `global`），严格模式或 ES Module 里是 `undefined`。真正容易出事故的是在函数里写 `this.count = 1`：非严格模式下你以为操作某个对象，实际悄悄在 `window` 上挂了全局属性，污染全局还不报错。

```javascript
function show() { console.log(this); }
show();
// 严格模式 → undefined
// 非严格 → window / global
```

#### 规则 2：隐式绑定（作为方法调用）

判断 `this` 看调用那一行不看定义处：`user.hi()` 点号左边是 user，`this` 就是 user。但 `const fn = user.hi` 只拷走了函数对象、不记住原主人；再执行 `fn()` 前面没有点号，走默认绑定——严格模式下 `this` 是 `undefined`，访问 `this.name` 直接抛 TypeError。想把方法当回调传又保住 this，写成 `() => user.hi()` 或 `user.hi.bind(user)`。

```javascript
const user = {
  name: 'Tom',
  hi() { console.log(this.name); }
};
user.hi();        // 'Tom'   this = user
const fn = user.hi;
fn();             // this 丢了！非严格模式打印 undefined；严格模式（如 .mjs）抛 TypeError
```

#### 规则 3：显式绑定（call / apply / bind）

三者都显式指定 `this`：`call` 逐个传参、`apply` 传参数数组（A 记 Array），两者都**立即执行**原函数。`bind` 不执行，而是返回一个把 `this` 永久锁成 `tom` 的新函数；`bind(tom, '北京')` 里多传的 `'北京'` 会预填第一个参数，等后面调 `bound('写代码')` 再把剩余参数拼上一起执行。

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

#### 规则 4：new 绑定

`new User('Tom')` 走固定四步：建空对象 → 原型指向 `User.prototype` → 函数内 `this` 指向它并执行 `this.name = name` → 默认返回这个新对象。两个反直觉点：构造函数里若显式 `return` 了一个对象，new 会返回你 return 的那个对象而非刚建的那个；`new` 优先级极高，连 `bind` 提前绑好的 `this` 都能覆盖。

```javascript
function User(name) { this.name = name; }
const u = new User('Tom');
// new 自动：1) 创建空对象  2) this 指向它  3) 执行函数体  4) 返回它
console.log(u.name); // 'Tom'
```

#### 规则 5：箭头函数（继承外层）

箭头函数没有自己的 `this`，在代码定义那一刻就继承外层作用域的 `this`，之后怎么调都改不了。`fn1` 是普通函数，`obj.fn1()` 让它内部 `this` 等于 `obj`，里面返回的箭头函数继承这个 `this` 所以得 `'Tom'`；而 `fn2` 本身是箭头函数，定义在对象字面量里时外层作用域是全局/模块（严格模式 `this` 为 undefined），故 `obj.fn2()` 取不到 name。

```javascript
const obj = {
  name: 'Tom',
  fn1: function() { return () => this.name; },  // 箭头继承 fn1 的 this
  fn2: () => this.name,                          // 箭头继承"定义时"外层
};
obj.fn1()();    // 'Tom'  内层箭头继承外层 fn1 的 this（=obj）
obj.fn2();      // undefined  fn2 的外层是全局，没有 name
```

#### 优先级：new > 显式 > 隐式 > 默认

绑定优先级从高到低：`new` ＞ 显式（`bind`/`call`/`apply`）＞ 隐式（`obj.fn()`）＞ 默认（裸调用 `fn()`），排前面的赢。比如 `obj.fn.bind({x:1})()` 中 bind 压过左边的 obj；`new (User.bind({}))()` 中 new 又压过 bind。唯一例外是箭头函数：不参与这套优先级，`call`/`bind`/`new` 都改不了它的 `this`。


## 第 3 步 · 注册回调时，到底固定了什么

### 箭头函数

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

### 高阶函数三剑客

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

### 机制串讲 · 参数与解构是“怎么把值递给函数”，JS 默认参数每次调用才算

把函数作为参数传递时，先弄清它在何时创建。函数声明会被整体提升（执行前就能调用），函数表达式存在变量里所以受变量声明规则约束；箭头函数省掉了 `function` 关键字、写法紧凑，更重要的是它自己不创建 this（后面讲）。默认参数和剩余参数让函数接口有弹性，解构赋值让函数能直接从对象参数里挑需要的字段，减少 `opts.a`、`opts.b` 的重复书写。

这里有一个和 Python 对照特别值得记的原理差异：Python 的默认参数在函数定义时只求值一次（所以可变默认列表会累积），JS 的默认参数表达式是在每次调用且该参数为 undefined 时重新求值的——`function f(x = Date.now())` 每次调用拿到的是当时的新时间，默认写 `{}` 或 `[]` 也不会跨调用共享同一个数组。高阶函数 map/filter/reduce 之所以在 JS 里天天用，是因为函数值传参没有额外仪式；它们的共同点是接收回调并决定“怎么遍历、怎么把结果收起来”，reduce 只是把“累加器 + 当前项”合并这一步抽象出来。

### 原理推演 · 箭头函数究竟在哪一刻取得接收者？

在对象的普通方法 `make(){ return () => this.url }` 中创建箭头函数。用 `const read = client.make()` 得到它，再用 `read.call(other)` 调用，读到的仍是 client 的地址。箭头函数沿定义时所在的作用域找 this，call 无法替换这个绑定。若随后修改 client.url，回调会读到新值，保存的并非旧网址字符串。

对比 `client.ask.bind(client)` 和 `() => client.ask()`。注册后把 client.ask 换成一个新函数。前者仍持有原函数，后者等按钮被点时才读取属性。

### 手写 `myBind`（面试高频）

`myBind` 把原函数存进闭包 `fn`，调用时用 `fn.apply(ctx, [...preArgs, ...laterArgs])` 拼参数并指定 `this`（简化版未处理被 new 调用的情形）。`myCall` 把函数临时挂到 `ctx` 的 `Symbol()` 键上，借 `ctx[key](...)` 隐式绑定让 `this` 变成 `ctx`，执行完 `delete` 并返回结果；用 Symbol 当键是防止覆盖 `ctx` 已有属性。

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

### 机制串讲 · this 只看调用现场：谁点号前面的对象在调用它

新手背五种 this 绑定老混，是因为把定义位置和调用位置搞反了。普通函数里的 this 不看函数写在哪、也不看函数在哪定义，只看这一次函数是怎么被调用的：直接 `fn()` 是默认绑定（严格模式下 undefined）；`obj.fn()` 是隐式绑定，点号左边的 obj 就是 this；`fn.call(obj)` / `apply` 是显式指定 this；`new Fn()` 强制创建新对象当 this。箭头函数不参与这套规则，它没有自己的 this，而是像普通变量一样沿作用域链用定义处外层的 this。

优先级也不用死记：显式绑定和 bind 强行指定，肯定优先于点号左边的隐式对象；new 绑定又排在显式绑定之上（`new (fn.bind(obj))()` 里预设的 obj 不生效）。唯一的例外是返回值：构造函数若显式返回一个对象，`new` 表达式的结果就是那个对象，而不是它新建的实例；返回原始值则仍用新建实例。把 `const f = obj.m; f()` 里的函数拿出来看——赋值之后 f 就是一个普通函数，调用它的语句里没有 obj 点号，所以隐式绑定丢失，this 退回默认。写 `myBind` 时做的三件事（生成新函数、记录预设的 this 和参数、返回时用 apply 调用原函数）恰好就是把这条调用现场规则用代码实现一遍。

把两种回调各调用一次，记录是哪一个改用了新逻辑。需要固定旧行为还是读取新行为，决定你选哪种写法。

### 实战练习

#### 练习 1：手写 EventEmitter（Node 同款）

核心是 `事件名 → 回调数组` 字典：`this.events[name] ??= []` 在数组不存在时才建空数组再 push，支持同一事件订阅多个回调；`emit` 遍历数组把 `...args` 逐个传给回调，所以打印 `收到 hello`。坑在 `off`：它靠函数引用相等过滤数组，若 `on` 时写匿名箭头、 `off` 时写另一个新箭头是删不掉的——必须先把回调存进变量，注册和解绑传同一个变量。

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

#### 练习 2：this 谜题

四行依次输出 `10`、`undefined`、`undefined`、`99`：`obj.fn()` 隐式绑定读到 10；`obj.arrow()` 是箭头函数不认点号，继承外层 `this` 取不到 x；`f()` 裸调用退回默认绑定同样取不到；`call({x:99})` 显式指定 this 得 99。再试 `obj.arrow.call({x:99})` 仍是 undefined，箭头函数连 call 都改不了 this。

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

#### 练习 3：链式调用计算器

链式原理就一句话：每个中间方法干完活 `return this` 返回实例自身，下一环点号才能接着调。`new Calc(10)` 经 `.add(5)`（15）→ `.sub(3)`（12）→ `.mul(2)`（24），最后 `.result()` 返回普通数字 24 结束链条。任意一环漏写 `return this` 会返回 `undefined`，下一步再调方法立刻报 `Cannot read properties of undefined`。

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

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 立即执行函数 IIFE（用到再查）</summary>

```javascript
(function() {
  console.log('我立即执行');
})();

(() => console.log('箭头版 IIFE'))();
```

历史用途：模块化（在没有模块系统的时代，靠 IIFE 隔离作用域）。今天用 ES Module 就行。

</details>

<details>
<summary>速查 · 常见错误（用到再查）</summary>

1. **回调里 this 丢失**：`btn.onclick = obj.handle` → 用 `obj.handle.bind(obj)` 或箭头包裹
2. **箭头函数当方法**：`obj = { fn: () => this.x }` 永远拿不到 obj
3. **箭头函数当构造器**：`new (() => {})()` 直接报错
4. **`forEach` 不能 break**：用 `for...of` 或 `some/every`

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 本课目标：把 JS 函数玩明白。重点是 `this` 的 5 种绑定（这是 JS 区别于 Python 的最大坑），以及箭头函数为何不绑 this。结束时你应该能手写 `myCall / myApply / myBind`。

**资源**

- 你不知道的 JavaScript（上卷）第 2 部分 this
- MDN this：https://developer.mozilla.org/zh-CN/docs/Web/JavaScript/Reference/Operators/this

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · this 由谁决定**

为什么 `const f = obj.method; f()` 里 this 不是 obj？给出两种修复。

**自测 2 · bind 与 call、apply 的区别**

手写 myBind 时，为什么返回函数里要用 apply 而不是直接调用？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. this 由谁决定**

- 直觉：普通函数的 this 由调用方式决定：默认绑定、隐式绑定（obj.fn()）、显式绑定（call/apply/bind）、new 绑定；箭头函数没有自己的 this，取定义处外层。
- 卡点：把方法当回调传出去（setTimeout(obj.method)）会丢失隐式绑定。

**2. bind 与 call、apply 的区别**

- 直觉：call 和 apply 立即调用并指定 this；bind 返回一个永久绑定 this 的新函数，可稍后调用。
- 卡点：bind 之后再 call 改不了 this；bind 还能预置参数。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- `this` 由**调用方式**决定（默认绑定、隐式方法调用、显式 `call/apply/bind`、`new` 绑定），箭头函数没有自己的 `this`，它捕获外层词法作用域。
- 函数声明会提升（hoisted），函数表达式/箭头函数赋给 `const` 不提升；回调里用普通函数时 `this` 可能丢失（如 `setTimeout(obj.method, 0)`），用箭头函数或 `bind` 固定。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**周末 Checklist**

- [ ] 能默写箭头函数 5 大特性
- [ ] 看到任意函数能立即说出 `this` 指向
- [ ] 手写过 `myBind` 至少一次（不看答案）
- [ ] 能用 `map/filter/reduce` 链式处理数据
- [ ] 理解解构 + 默认参数 + 剩余参数

</details>

## 本课验收

给查询对象写一个读取 `this.name` 的方法，把它单独作为回调传递。用绑定或箭头函数修复，解释两种方式分别从哪里取对象。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

在 `.mjs`（ES 模块默认严格模式）里，普通函数被单独取出调用时 `this` 是 `undefined`。保存为 `this.mjs` 运行。

```javascript
import assert from "node:assert/strict"

const query = {
  name: "VPN-制度",
  getName() {
    return this.name // 非严格模式会 fallback 到全局对象再得 undefined，严格模式直接抛 TypeError
  }
}

const detached = query.getName
assert.throws(() => detached(), TypeError)

// 修法一：bind 在创建新函数时锁死 this；借给别的对象调用也不会变
const bound = detached.bind(query)
assert.equal(bound(), "VPN-制度")
const other = { name: "工单系统", getName: query.getName }
assert.equal(other.getName(), "工单系统")
assert.equal(bound.call(other), "VPN-制度") // bind 后 this 已固定，call 改不动

// 修法二：箭头函数包装，按定义时的词法作用域找到 query 再调用；重新赋值 query 指向新对象时行为不同
let target = query
const arrow = () => target.getName()
assert.equal(arrow(), "VPN-制度")
target = { name: "另一个对象", getName: query.getName }
assert.equal(arrow(), "另一个对象") // 箭头包装每次读当前变量 target
assert.equal(bound(), "VPN-制度")    // bind 锁的是创建那一刻的 query 对象
console.log("裸调用报错、bind 固定引用、箭头包装取当前词法变量，三者区别验证通过")
```

一句话记法：`this` 看“**调用点前面的点是谁**”（`obj.m()` 的 `obj`）；`bind` 把调用点的对象焊死；箭头函数没有自己的 `this`，它的内部 `this` 取外层函数/作用域的 `this`，上面用普通箭头包了一层普通调用，等价于每次执行 `target.getName()`。

</details>

---

原作者 Karovia · [W02-函数与this](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W02-%E5%87%BD%E6%95%B0%E4%B8%8Ethis.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./28-JavaScript语法与类型.md)　·　[主线目录](./index.md)　·　[下一课 · 30 闭包与作用域 →](./30-闭包与作用域.md)
