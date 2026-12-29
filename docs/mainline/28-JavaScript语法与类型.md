# 28 JavaScript 语法与类型

> JavaScript 与浏览器　·　主课　·　本课焦点：保持旧消息不被改写　·　含验收约 3 小时

## 引子 · 用 const 保存草稿，为什么标题还能被改？

执行 `const a = {title:'VPN'}; const b = a; b.title = '邮箱'`。分别读 a 和 b 的标题，看看哪个名字换过指向。

**学到什么程度**　能预测表单值会走哪条转换路径。罕见的相等比较题可跳过。

**本课主线**　这一课的逻辑链是：JS 值分两类（原始值按值复制，对象按引用共享）→ 因为老代码兼容才有了宽松的隐式转换 → 所以日常统一用 const 与严格相等避开坑 → 数组和对象存进内存后，要用 JSON 这种文本格式在程序之间搬运。每一步都在解释上一步留下的麻烦。

## 第 1 步 · 先看哪个值发生了变化

**运行环境别纠结**：本课与后面 JS 原理练习大多可用 Node 22 原生 `.mjs` 直接运行（自带 ES Module、`fetch`、`AbortController` 和 `node --test`），不需要先装构建工具。读代码时留意“不可变更新”只浅拷贝一层的边界：`{...obj}` 只复制顶层属性，嵌套的数组或对象仍是同一引用，这正是本课共享引用练习要抓的问题。

### 运行环境：浏览器 vs Node.js

| 维度 | 浏览器 | Node.js |
|------|--------|---------|
| 用途 | 操控网页 DOM | 写后端、命令行工具 |
| 全局对象 | `window` | `global` / `globalThis` |
| 输入输出 | `alert/console.log/prompt` | `console.log` + `process.stdin` |
| 模块 | ES Module `<script type=module>` | CommonJS `require` 或 ESM |
| 文件 IO | 没有（沙盒） | 有 `fs` 模块 |

> 类比：Python 只有一个解释器，JS 有"两个家"。同一段 `console.log(1+1)` 两边都能跑，但 `document.body` 只在浏览器有，`fs.readFile` 只在 Node 有。

### 变量声明：`const` 优先，`let` 次之，`var` 禁用

```javascript
const PI = 3.14;       // 常量，不能再赋值
let count = 0;         // 可变变量
count = count + 1;     // OK
// PI = 3.15;          // ❌ TypeError

var oldStyle = '别用';  // ❌ 禁用：函数作用域 + 提升导致一堆坑
```

| 关键字 | 作用域 | 可重新赋值 | 提升 | 推荐 |
|--------|--------|-----------|------|------|
| `const` | 块级 `{}` | ❌（对象内部可改） | 有但 TDZ | ✅ 默认 |
| `let` | 块级 | ✅ | 有但 TDZ | ✅ 需要变 |
| `var` | 函数级 | ✅ | 提升为 undefined | ❌ |

> **类比 Python**：Python 没有 const，`PI = 3.14` 全靠自觉大写表示常量。JS 有真正的常量保护——`const` 锁住引用（但对象内部属性还能改，因为锁的是"门牌号"不是"屋里东西"）。

```javascript
const user = { name: 'Tom' };
user.name = 'Jerry';   // ✅ 改屋里的人
// user = { name: 'X' }; // ❌ 换门牌号，禁止
```

`{ ...draft }` 会逐个取出原稿的属性值，放进新的外层对象。`===` 比较两个对象时检查它们是否为同一份。先在纸上画两个外框，再猜应该画几个标签数组。

在同一个文件里运行下面的例子。第一行输出比较两个对象的身份，第二行输出比较它们内部的标签列表。
```js
const draft = { title: "VPN", tags: ["申请"] }
const copy = { ...draft }
copy.title = "邮箱"
copy.tags.push("草稿")
console.log(draft.title, copy === draft)
console.log(draft.tags, copy.tags === draft.tags)
```

<details>
<summary>按需展开 · 三种"第一个 JS 程序"</summary>

**方式 A：浏览器 Console（最快）**

打开 Chrome → F12 → Console 选项卡 → 输入：

```javascript
console.log('Hello, JS!');  // 输出: Hello, JS!
1 + 1                       // 直接显示 2
```


**方式 B：HTML 文件**

新建 `hello.html`：

```html
<!DOCTYPE html>
<html>
<body>
  <h1 id="title">未变</h1>
  <script>
    document.getElementById('title').textContent = 'JS 改了我！';
    console.log('页面加载完成');
  </script>
</body>
</html>
```

双击打开，标题会变成 "JS 改了我！"。


**方式 C：Node.js**

新建 `hello.js`：

```javascript
console.log('Hello from Node');
console.log(`Node 版本: ${process.version}`);
```

终端运行：`node hello.js`

</details>

## 第 2 步 · 复制外层以后，为什么还有一个 true

### 案例推演 · 先预测结果，再看演示

两个名字都指向原对象，改属性时无需重新赋值给任何名字。换成 `const b = {...a}` 从头做一次，两个标题就可以独立变化。若对象里还有标签数组，回想第 07 课的浅拷贝，先预测再试。

### 数组（Array）

JS 数组和 Python list 有两个容易踩的差异：`push`/`unshift` 返回的是**新长度数字**而非数组本身（链式调用容易拿错）；`slice(1, 3)` 只取索引 1 到 3 返回新数组、不改原数组，而 `splice(1, 2)` 是原地删掉下标 1 起的 2 个元素并把原数组改短。`map/filter/reduce` 都不改原数组，返回新结果。

```javascript
const arr = [1, 2, 3, 'mix', true];

arr.push(4);          // 末尾加 → [1,2,3,'mix',true,4]
arr.pop();            // 末尾删
arr.unshift(0);       // 头部加
arr.shift();          // 头部删
arr.slice(1, 3);      // 截取 [2,3]，不改原数组
arr.splice(1, 2);     // 删除 index=1 起 2 个，改原数组

// 高阶函数（W02 详讲）
[1,2,3].map(x => x * 2);           // [2,4,6]
[1,2,3,4].filter(x => x % 2 === 0); // [2,4]
[1,2,3].reduce((a, b) => a + b, 0); // 6
```

> 类比 Python list：`append/pop/insert/del/[1:3]` 一一对应。`map/filter` 类似 Python 的列表推导和 `filter()`。

### 对象字面量 `{}`（≈ Python dict）

`user.name` 点号写法简单，`user['age']` 方括号适合键名在变量里或含连字符时。`delete user.age` 是把键彻底删掉（`'age' in user` 变 false），而 `user.age = undefined` 只是值空了、键还在。`Object.keys(user)` 返回自身可枚举键数组 `['name', 'greet', 'email']`——对象字面量里写的方法也会被列进去，纯数据对象别混放方法。

```javascript
const user = {
  name: 'Tom',
  age: 18,
  greet() { return `hi, ${this.name}`; },  // 方法简写
};

user.name;          // 'Tom'   点访问
user['age'];        // 18      键访问
user.email = 'x@y'; // 添加属性
delete user.age;    // 删除
'name' in user;     // true
Object.keys(user);  // ['name','greet','email']
```

### 原理精讲 · 原始值、引用与不可变更新

JS 的原始类型（string、number、boolean、undefined、null、symbol、bigint）按值赋值；对象和数组赋值时复制的是**引用地址**。

```javascript
const a = {tags: ["vpn"]};
const b = a;
b.tags.push("network");
// a.tags 也变成了 ["vpn", "network"]，因为是同一个数组
```

React 状态更新依赖浅层引用比较（`Object.is`）判断是否重渲染。直接 `state.items.push(x)` 改的是原数组，引用没变，React 可能认为状态没变而跳过渲染。不可变更新要创建新容器（浅拷贝 `[...items, x]` 或 `structuredClone` 深拷贝），同时保持未改动子对象引用不变，让 `memo` 能省掉无关组件重渲染。

用 `{ ...draft, tags: [...draft.tags] }` 重新构造副本。重跑整个文件，原稿的标签应该只剩“申请”。把“换掉属性”和“修改属性所指对象”分开看。

## 第 3 步 · 从输入框读来的值，和你想保存的一样吗

输入框里的 `"0"`、空字符串和数字 0，都可能让一次宽松比较产生误判。先在控制台打印值和 `typeof`，再决定何时转换。

### 7 种原始类型（Primitive Types）

```javascript
typeof 42              // 'number'    数字（整浮共用）
typeof 'hi'            // 'string'    字符串
typeof true            // 'boolean'   布尔
typeof undefined       // 'undefined' 未定义
typeof null            // 'object'    ⚠️ 历史 Bug！实际是 null 类型
typeof Symbol('x')     // 'symbol'    ES6 唯一标识
typeof 9007199254740993n // 'bigint'  大整数（末尾 n）
typeof {}              // 'object'    对象（非原始）
typeof []              // 'object'    数组也是 object
typeof function(){}    // 'function'  函数（特殊 object）
```

> **类比 Python**：Python 有 `int / float / str / bool / None / bytes...`，JS 把整数浮点统一为 `number`（`0.1 + 0.2 !== 0.3` 这个浮点坑两边都有）。`null` 类似 `None`，但 JS 还多一个 `undefined`（"我都没赋值过"）。

#### `null` vs `undefined` 的微妙区别

`undefined` 是语言默认产生的（变量未赋值、函数忘 return），`null` 是主动赋的“故意置空”。两行输出 `true` 和 `false` 的原因：`==` 宽松相等规范专门让 `null == undefined` 成立，`===` 严格相等不做类型转换所以为 false。日常统一用 `===`；真想同时挡住这两种空值，`x == null` 是少数被认可的简写。

```javascript
let a;            // 声明没赋值 → undefined
let b = null;     // 主动表示"空" → null
console.log(a == b);   // true  （宽松相等，特例）
console.log(a === b);  // false （严格相等，类型不同）
```

约定：函数没返回值 → `undefined`；你想表达"故意为空" → `null`。

### 隐式转换：JS 头号坑

JS 会偷偷做类型转换，这是 Python 不会做的（Python `'1' + 1` 直接报错，JS 给你 `'11'`）。

```javascript
'5' + 3        // '53'   字符串拼接
'5' - 3        // 2      减法触发转数字
true + 1       // 2      true→1
[] + []        // ''     空数组转空字符串
[] + {}        // '[object Object]'
```

#### 经典坑题：`[] == ![]` 为什么是 `true`？

```javascript
[] == ![]      // true ?!
```

拆解：
1. `![]` → `!true` → `false`（空数组转 boolean 为 true，取反 false）
2. 变成 `[] == false`
3. 宽松相等遇到 boolean，先转 number：`[] == 0`
4. `[]` 转 number：先 `toString()` → `''`，再 `Number('')` → `0`
5. `0 == 0` → `true`

> 教训：**永远用 `===`**，本教程从此告别 `==`。

### 机制串讲 · 隐式转换不用背：记住一条“先转原始值”的入口

JS 的坑多来自设计早期想对初学者宽容（比如表单 input 拿到的永远是字符串，直接相加却期望是数字），结果是 `+` 运算符被赋予了双重身份：两边只要有一边是字符串就做拼接，否则尝试转数字相加；而 `==` 在两边类型不同时会先尝试把对象转成原始值再比较。这就是为什么 `[] == ![]` 为 true：`![]` 先变成 `false`，左边 `[]` 转成原始值是空字符串 `""`，比较变成 `"" == 0`，最后两边都转成数字 0 等于 0——沿着规则推一遍，比把坑题背下来可靠得多。

理解这一点，变量声明与类型选择的建议就有了统一理由：日常用 `const` 减少重新赋值，用 `===` 拒绝类型自动转换，用 `Number()`/`String()` 显式转换（并检查转换结果是不是 NaN）替代隐式猜测。JS 类型系统的问题不在规则多，而在“规则在你没注意时自动执行”。

### `===` 严格相等

`NaN` 按 IEEE 754 标准不等于任何值包括它自己（`NaN === NaN` 是 false），判断它不能写 `x === NaN`，要用 `Number.isNaN(x)`（全局 `isNaN('abc')` 会先把参数转成数字再判，`Number('abc')` 是 NaN，容易误报 true）。另外 `0 === -0` 为 true，要区分正负零（`1/0` 与 `1/-0` 结果不同）用 `Object.is(0, -0)` 得到 false。

```javascript
1 === '1'       // false  类型不同
1 === 1         // true
NaN === NaN     // false  ⚠️ NaN 不等于自己！用 Number.isNaN(x) 检测
0 === -0        // true
```

### 模板字符串

模板字符串用反引号 `` ` `` 包起来（键盘左上角数字 1 左边的键，不是单引号），占位符写法是 `${}` 而不是 Python 的 `{name}`。`${}` 里可以放任意表达式——`${age + 1}` 会先算出 `19` 再拼成字符串，所以结果是“我叫 Tom，今年 19 岁”。第二个好处是原生支持多行：直接回车换行、缩进空格都会原样进字符串，写 HTML 模板片段很省事（注意别留多余前导空格影响排版）；字符串里若本身含反引号要用反斜杠转义 `` \` ``。

```javascript
const name = 'Tom', age = 18;
const s = `我叫 ${name}，今年 ${age + 1} 岁`;
// 多行无需 \n
const html = `
  <div>
    <p>${name}</p>
  </div>
`;
```

> 类比 Python f-string：`f'我叫 {name}'` ↔ `` `我叫 ${name}` ``。

### 严格模式 `'use strict'`

`'use strict'` 放在文件或函数体第一行生效，把静默错误变报错：不写 `let/const` 直接 `x = 5` 时，非严格模式会悄悄建全局变量污染 window，严格模式直接抛 ReferenceError；普通函数裸调用时 `this` 也变 `undefined` 而不再是 window。现在 ES Module（Vite 默认）代码自动开启严格模式，所以现代项目里很少手写这行。

文件首行加上 `'use strict';` 或用 ES Module（自动严格）。变量必须声明、`this` 不再指 window 等，少踩坑。

### 原理推演 · 空输入怎么变成了合法数字？

`Number('')` 和 `Number('  ')` 都是 0，`Number('0')` 也是 0。若先转换，再检查是否大于等于零，没填与明确填写零就无法区分。先检查原始字符串去掉空白后的长度，再转换并用 `Number.isFinite` 核对。重试次数还需检查整数和范围，与第 13 课的后端约定保持一致。

## 第 4 步 · 发给服务器的副本还保留什么

### JSON

`localStorage` 只能存字符串，所以存对象靠 `JSON.stringify`、读回靠 `JSON.parse`。JSON 标准键名必须双引号，单引号、尾随逗号、注释会直接 parse 报错；而对象属性值是 `undefined` 或函数时，`stringify` 会**悄悄丢掉这个键**（数组里的 `undefined` 则变 `null`）——接口联调发现“少字段”时先查值是不是 undefined。

```javascript
const obj = { name: 'Tom', tags: ['a', 'b'] };
const str = JSON.stringify(obj);   // '{"name":"Tom","tags":["a","b"]}'
const back = JSON.parse(str);      // 还原对象
```

> JSON 不允许：单引号、尾随逗号、注释、function、undefined。

### 机制串讲 · 原始值、引用值与 JSON 是“内存里的数据”和“文本数据”的分界

原始值（string、number、boolean、undefined、null、bigint、symbol）赋值或传参时复制的是值本身，`let b = a` 之后改 b 不影响 a；对象和数组赋值时复制的是引用，两个变量指向堆上同一个对象——这一点和 Python 的可变/不可变完全对应。`const` 只锁定变量里的那个引用不变（不能让它改指向别的对象），不锁住对象里面的属性，所以 `const u = {}; u.x = 1` 合法。

JSON 则是把这种内存对象转成纯文本交换格式的协议：它只认识对象、数组、字符串、数字、布尔和 null，不认识 undefined、函数、Symbol，也不保留类实例的原型方法——`JSON.stringify` 会静默丢掉 undefined 属性和函数，Date 变成字符串，解析回来就是普通对象。这就是为什么从后端 API 拿到的 JSON 要重新包一层类实例或做校验（第 38 课 Zod 会接棒），以及深拷贝用 `structuredClone` 比 `JSON.parse(JSON.stringify(x))` 更稳（后者走 JSON 会丢类型）。

对原稿做一次 JSON 往返，重新比较标签数组的身份。这个例子能工作，再给对象加一个值为 undefined 的字段，检查它能否原样回来。

### 本课练习

#### 练习 1：温度转换

公式是 `华氏度 = 摄氏度 × 9/5 + 32`，按运算优先级先算左边的乘除。两个测试点选得非常好：冰点和沸点——`c2f(0)` 得 `32`，`c2f(100)` 算 `100*9/5=180` 加 `32` 得 `212`，一眼验证公式没写反。注意函数体里的 `return` 不能省：如果改成只写一行表达式不带 `return`，函数默认返回 `undefined`，打印出来就是 undefined。

```javascript
function c2f(c) {
  return c * 9 / 5 + 32;
}
console.log(c2f(0));   // 32
console.log(c2f(100)); // 212
```

#### 练习 2：判断闰年

闰年规则“四年一闰，百年不闰，四百年再闰”直接译成布尔表达式：括号内 `&&` 挡住 1900 这类普通世纪年，右边 `|| y % 400 === 0` 再把 2000 捞回来（`&&` 优先级高于 `||`，加括号更直观）。箭头函数只写一个表达式时自动返回它，无需 `return`；验证可用 2024（true）、1900（false）、2000（true）三个边界年。

```javascript
const isLeap = y => (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
console.log(isLeap(2024));  // true
console.log(isLeap(1900));  // false
```

#### 练习 3：迷你计算器

用对象存箭头函数当映射表，代替长 `switch`，通过 `ops[op]` 按键取出函数调用。除法里 `y === 0 ? NaN : x / y` 特意避免 JS 原生 `10/0` 不报错返回 `Infinity` 污染数据。末尾 `ops[op]?.(a, b) ?? '不支持的运算符'`：`?.(` 在键不存在时不调用返回 undefined，`??` 把它换成提示；`??` 只认 null/undefined，算出 `0`（如 `2-2`）不会被误替换。

```javascript
function calc(a, op, b) {
  const ops = {
    '+': (x, y) => x + y,
    '-': (x, y) => x - y,
    '*': (x, y) => x * y,
    '/': (x, y) => y === 0 ? NaN : x / y,
  };
  return ops[op]?.(a, b) ?? '不支持的运算符';
}
console.log(calc(3, '+', 4)); // 7
console.log(calc(10, '/', 0)); // NaN
```

#### 练习 4：ASCII 抽象画

`for` 括号里三段分号隔开：初始化 `let i = 1`、每轮开始前判断的继续条件 `i <= 5`、每轮结束后执行的 `i++`。循环体里的 `'*'.repeat(i)` 是字符串自带方法，生成由 `i` 个 `*` 组成的新字符串（不修改原字符串本身），所以依次打印 1 到 5 个星号。`console.log` 每次自动换行，形成五行的图案。小提醒：`repeat` 的参数不能是负数或非整数向下取整后的负数（如 `-1` 会抛 RangeError）。

```javascript
for (let i = 1; i <= 5; i++) {
  console.log('*'.repeat(i));
}
// *
// **
// ***
// ****
// *****
```

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 一段简史（5 分钟读懂）（用到再查）</summary>

- **1995**：Brendan Eich 用 10 天写出 JS（最初叫 Mocha → LiveScript → JavaScript，蹭 Java 热度）
- **2009 ES5**：严格模式 / JSON / Array.map 等
- **2015 ES6 (ES2015)**：里程碑！`let/const` / 箭头函数 / class / Promise / 模板字符串
- **2017 async/await**
- **2020+ ES2020-2024**：可选链 `?.`、空值合并 `??`、顶层 await、`#` 私有字段……
- **现状**：每年 6 月发新版本，本教程基于 ES2024+

> 类比：Python 也有 2→3 的大跨越，JS 的 ES5→ES6 类似。本教程**只教 ES6+**，老语法（var、function 表达式继承）只在"为什么不用"时提及。

</details>

<details>
<summary>速查 · 常见错误（用到再查）</summary>

1. **`var` 提升**：`console.log(x); var x = 1;` 不报错却得 `undefined`——禁用即可
2. **`typeof null === 'object'`**：判 null 用 `x === null`
3. **`NaN === NaN` 是 false**：用 `Number.isNaN(x)`
4. **数组判断**：`typeof [] === 'object'`，应使用 `Array.isArray(x)`
5. **JSON 不能含函数和 undefined**

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 本课目标：把 JS 当 Python 的"远房表哥"看待——长得像但脾气怪。会写第一行 JS、理解 7 种原始类型、看懂 `==` 的坑、能用数组对象模板字符串写小程序。

**资源**

- MDN：https://developer.mozilla.org/zh-CN/docs/Web/JavaScript
- 现代 JavaScript 教程：https://zh.javascript.info/
- 阮一峰 ES6 入门：https://es6.ruanyifeng.com/

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · const 声明的对象为什么还能改**

`const u = {name: 'a'}; u.name = 'b'` 合法吗？`u = {}` 呢？

**自测 2 · 为什么一律用 ===**

说出 `[] == false` 的结果和原因，并说明为什么业务代码禁用 ==。

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. const 声明的对象为什么还能改**

- 直觉：const 约束的是绑定不能重新赋值，不是对象内容不可变；对象属性仍然可改。
- 卡点：以为 const 等于深冻结；需要不可变要 Object.freeze（浅冻结）或每次生成新对象。

**2. 为什么一律用 ===**

- 直觉：== 会先做类型转换再比较，规则复杂且反直觉（空串 == 0、null == undefined）；=== 不做转换。
- 卡点：NaN 与任何值都不相等，包括自己；判断用 Number.isNaN。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 原始值（string/number/boolean/null/undefined/symbol/bigint）按值复制且不可变；对象/数组/函数按**引用**共享，修改属性会影响所有引用者。
- `==` 会做隐式类型转换（`'' == 0`、`null == undefined` 为真），业务代码统一用 `===`；`NaN !== NaN`，判断用 `Number.isNaN`；`typeof null === 'object'` 是历史遗留坑。
- `const` 只禁止重新绑定，不冻结对象内容；要不可变更新用展开运算符/`Object.freeze`/结构共享（React 状态更新依赖这一点）。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**周末 Checklist**

- [ ] 在浏览器 Console、HTML、Node 三种方式各跑过一段 JS
- [ ] 能说清 `const/let/var` 区别，并解释为什么禁用 `var`
- [ ] 能默写 7 种原始类型
- [ ] 看到 `==` 立即换成 `===`
- [ ] 拆解过 `[] == ![]` 的转换过程
- [ ] 熟练用模板字符串、数组方法、对象字面量

</details>

## 本课验收

给对象 `{tags:['vpn']}` 做一次浅拷贝，再向新对象的数组追加元素。观察旧对象后重新实现，要求旧标签不变。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

直接展开 `{...obj}` 只复制最外层属性引用，里面的数组仍然共享。保存为 `copy.mjs` 运行。

```javascript
import assert from "node:assert/strict"

const a = { tags: ["vpn"] }
const shallow = { ...a }
shallow.tags.push("network")
assert.deepEqual(a.tags, ["vpn", "network"]) // 旧对象也被污染了

const b = { ...a, tags: [...a.tags] } // 对引用类型的字段单独拷贝一层
b.tags.push("office")
assert.deepEqual(a.tags, ["vpn", "network"])
assert.deepEqual(b.tags, ["vpn", "network", "office"])

// 再深一层（对象数组/嵌套对象）时，手写展开也容易漏；纯 JSON 数据可用 structuredClone
const deep = { meta: { owner: "u1" } }
const deepCopy = structuredClone(deep)
deepCopy.meta.owner = "u2"
assert.equal(deep.meta.owner, "u1")
console.log("浅拷贝数组隔离与 structuredClone 验证通过")
```

注意 `structuredClone` 不能克隆函数、`class` 原型方法或 DOM 节点，带方法的类实例优先用显式工厂/`clone()` 方法表达拷贝边界。

</details>

---

原作者 Karovia · [W01-语法与类型](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W01-%E8%AF%AD%E6%B3%95%E4%B8%8E%E7%B1%BB%E5%9E%8B.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./27-K8s与监控.md)　·　[主线目录](./index.md)　·　[下一课 · 29 函数与this →](./29-函数与this.md)
