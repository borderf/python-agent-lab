# 28 JavaScript 语法与类型

> JavaScript 与浏览器　·　主课　·　本课焦点：保持旧消息不被改写

**建议节奏**：约 2.5 小时（含本课验收与原理复盘）。「工程实践 / 核心进阶」是主线要求掌握的实践与进阶知识，不要当作可选项跳过；「加练 / 选做实战」与折叠的「补充阅读 / 原课自测清单 / 阶段小结存档」可留到第二轮。

**运行环境别纠结**：本课与后面 JS 原理练习大多可用 Node 22 原生 `.mjs` 直接运行（自带 ES Module、`fetch`、`AbortController` 和 `node --test`），不需要先装构建工具。读代码时留意“不可变更新”只浅拷贝一层的边界：`{...obj}` 只复制顶层属性，嵌套的数组或对象仍是同一引用，这正是本课共享引用练习要抓的问题。

> 本课目标：把 JS 当 Python 的"远房表哥"看待——长得像但脾气怪。会写第一行 JS、理解 7 种原始类型、看懂 `==` 的坑、能用数组对象模板字符串写小程序。

## 一段简史（5 分钟读懂）

- **1995**：Brendan Eich 用 10 天写出 JS（最初叫 Mocha → LiveScript → JavaScript，蹭 Java 热度）
- **2009 ES5**：严格模式 / JSON / Array.map 等
- **2015 ES6 (ES2015)**：里程碑！`let/const` / 箭头函数 / class / Promise / 模板字符串
- **2017 async/await**
- **2020+ ES2020-2024**：可选链 `?.`、空值合并 `??`、顶层 await、`#` 私有字段……
- **现状**：每年 6 月发新版本，本教程基于 ES2024+

> 类比：Python 也有 2→3 的大跨越，JS 的 ES5→ES6 类似。本教程**只教 ES6+**，老语法（var、function 表达式继承）只在"为什么不用"时提及。

## 1. 运行环境：浏览器 vs Node.js

| 维度 | 浏览器 | Node.js |
|------|--------|---------|
| 用途 | 操控网页 DOM | 写后端、命令行工具 |
| 全局对象 | `window` | `global` / `globalThis` |
| 输入输出 | `alert/console.log/prompt` | `console.log` + `process.stdin` |
| 模块 | ES Module `<script type=module>` | CommonJS `require` 或 ESM |
| 文件 IO | 没有（沙盒） | 有 `fs` 模块 |

> 类比：Python 只有一个解释器，JS 有"两个家"。同一段 `console.log(1+1)` 两边都能跑，但 `document.body` 只在浏览器有，`fs.readFile` 只在 Node 有。

## 2. 三种"第一个 JS 程序"

### 方式 A：浏览器 Console（最快）
打开 Chrome → F12 → Console 选项卡 → 输入：

```javascript
console.log('Hello, JS!');  // 输出: Hello, JS!
1 + 1                       // 直接显示 2
```

### 方式 B：HTML 文件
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

### 方式 C：Node.js
新建 `hello.js`：

```javascript
console.log('Hello from Node');
console.log(`Node 版本: ${process.version}`);
```

终端运行：`node hello.js`

## 3. 变量声明：`const` 优先，`let` 次之，`var` 禁用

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

## 4. 7 种原始类型（Primitive Types）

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

### `null` vs `undefined` 的微妙区别

```javascript
let a;            // 声明没赋值 → undefined
let b = null;     // 主动表示"空" → null
console.log(a == b);   // true  （宽松相等，特例）
console.log(a === b);  // false （严格相等，类型不同）
```

约定：函数没返回值 → `undefined`；你想表达"故意为空" → `null`。

## 5. 隐式转换：JS 头号坑

JS 会偷偷做类型转换，这是 Python 不会做的（Python `'1' + 1` 直接报错，JS 给你 `'11'`）。

```javascript
'5' + 3        // '53'   字符串拼接
'5' - 3        // 2      减法触发转数字
true + 1       // 2      true→1
[] + []        // ''     空数组转空字符串
[] + {}        // '[object Object]'
```

### 经典坑题：`[] == ![]` 为什么是 `true`？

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

## 6. `===` 严格相等（必背）

```javascript
1 === '1'       // false  类型不同
1 === 1         // true
NaN === NaN     // false  ⚠️ NaN 不等于自己！用 Number.isNaN(x) 检测
0 === -0        // true
```

## 7. 模板字符串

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

## 8. 数组（Array）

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

## 9. 对象字面量 `{}`（≈ Python dict）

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

### 原理 · 原始值、引用与不可变更新

JS 的原始类型（string、number、boolean、undefined、null、symbol、bigint）按值赋值；对象和数组赋值时复制的是**引用地址**。

```javascript
const a = {tags: ["vpn"]};
const b = a;
b.tags.push("network");
// a.tags 也变成了 ["vpn", "network"]，因为是同一个数组
```

React 状态更新依赖浅层引用比较（`Object.is`）判断是否重渲染。直接 `state.items.push(x)` 改的是原数组，引用没变，React 可能认为状态没变而跳过渲染。不可变更新要创建新容器（浅拷贝 `[...items, x]` 或 `structuredClone` 深拷贝），同时保持未改动子对象引用不变，让 `memo` 能省掉无关组件重渲染。

## 10. JSON

```javascript
const obj = { name: 'Tom', tags: ['a', 'b'] };
const str = JSON.stringify(obj);   // '{"name":"Tom","tags":["a","b"]}'
const back = JSON.parse(str);      // 还原对象
```

> JSON 不允许：单引号、尾随逗号、注释、function、undefined。

## 11. 严格模式 `'use strict'`

文件首行加上 `'use strict';` 或用 ES Module（自动严格）。变量必须声明、`this` 不再指 window 等，少踩坑。

## 12. 本课练习

### 练习 1：温度转换
```javascript
function c2f(c) {
  return c * 9 / 5 + 32;
}
console.log(c2f(0));   // 32
console.log(c2f(100)); // 212
```

### 练习 2：判断闰年
```javascript
const isLeap = y => (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
console.log(isLeap(2024));  // true
console.log(isLeap(1900));  // false
```

### 练习 3：迷你计算器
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

### 练习 4：ASCII 抽象画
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

<details>
<summary>原课自测清单（选做）</summary>

- [ ] 在浏览器 Console、HTML、Node 三种方式各跑过一段 JS
- [ ] 能说清 `const/let/var` 区别，并解释为什么禁用 `var`
- [ ] 能默写 7 种原始类型
- [ ] 看到 `==` 立即换成 `===`
- [ ] 拆解过 `[] == ![]` 的转换过程
- [ ] 熟练用模板字符串、数组方法、对象字面量

</details>

## 常见错误

1. **`var` 提升**：`console.log(x); var x = 1;` 不报错却得 `undefined`——禁用即可
2. **`typeof null === 'object'`**：判 null 用 `x === null`
3. **`NaN === NaN` 是 false**：用 `Number.isNaN(x)`
4. **数组判断**：`typeof [] === 'object'`，应使用 `Array.isArray(x)`
5. **JSON 不能含函数和 undefined**

<details>
<summary>补充阅读（选做）</summary>

- MDN：https://developer.mozilla.org/zh-CN/docs/Web/JavaScript
- 现代 JavaScript 教程：https://zh.javascript.info/
- 阮一峰 ES6 入门：https://es6.ruanyifeng.com/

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
