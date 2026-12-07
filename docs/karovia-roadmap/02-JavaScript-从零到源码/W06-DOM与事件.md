# W06 - DOM 与事件 🌳

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W06-DOM%E4%B8%8E%E4%BA%8B%E4%BB%B6.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

> 💡 **本周目标**：让 JavaScript 真正能"操控网页"——点按钮、改文字、加元素、监听用户行为。这是前端的"灵魂"。

---

## 原理主线（先读这里）

本章 6 个原理深挖按 3 个阶段递进，后一阶段复用前一阶段的结论；每个深挖末尾标明承接与下一步。

| 阶段 | 回答的问题 | 深挖（阅读顺序） |
| --- | --- | --- |
| 1 DOM 对象模型 | HTML 怎样变成可操作的对象？查询拿到的是什么？ | [DOM 树：HTML 被解析成活的对象模型](#原理深挖-1--dom-树html-被解析成活的对象模型) → [查询结果：动态集合与静态快照](#原理深挖-2--查询结果动态集合与静态快照) |
| 2 事件与传播 | 监听器怎样登记与移除？一次点击怎样走完整棵树？ | [事件绑定：监听器登记表与两个 target](#原理深挖-3--事件绑定监听器登记表与两个-target) → [事件流：传播路径在派发时确定与委托](#原理深挖-4--事件流传播路径在派发时确定与委托) |
| 3 性能与调度 | 高频调用与逐帧渲染怎样控制代价？ | [防抖与节流：闭包持有的定时器与时间戳](#原理深挖-5--防抖与节流闭包持有的定时器与时间戳) → [帧调度：rAF 与布局的代价](#原理深挖-6--帧调度raf-与布局的代价) |

阶段 2 的委托复用阶段 1 的树结构与引用规则；阶段 3 的防抖/节流与 rAF 都建立在事件派发与帧节奏之上。时间紧沿主线读，查具体问题直接跳对应深挖。

---

## 🌍 一、DOM 是什么？

**DOM（Document Object Model）** = 把 HTML 这棵"树"翻译成 JS 能操作的对象。

> 📖 **类比**：HTML 像一栋房子的设计图，DOM 就是这栋房子的"3D 模型"。你用 JS 在模型上敲敲打打，浏览器把变化"重新渲染"成你看到的页面。

```html
<html>
  <body>
    <h1>标题</h1>
    <p class="msg">你好</p>
  </body>
</html>
```

对应的 DOM 树：

```
document
└── html
    └── body
        ├── h1 ("标题")
        └── p.msg ("你好")
```

### BOM = 浏览器对象模型

| 对象 | 作用 | 例子 |
|---|---|---|
| `window` | 顶层对象（全局） | `window.alert()` |
| `location` | 当前 URL | `location.href` |
| `navigator` | 浏览器信息 | `navigator.userAgent` |
| `history` | 历史记录 | `history.back()` |
| `screen` | 屏幕信息 | `screen.width` |

---

<!-- course-supplement: 🌍 一、DOM 是什么？ -->
### 原理深挖 1 · DOM 树：HTML 被解析成活的对象模型

**问题**：HTML 只是一段文本，为什么 `querySelector` 能拿到"元素"、改它就能改页面？DOM 树、源码、屏幕像素三者是什么关系？

**机制推导**：浏览器把 HTML 字节分词、建树，产出节点对象组成的文档树：标签成为元素节点，文字成为文本节点，父子关系用对象引用记录。`querySelector` 拿到的是树中节点对象的引用而非文本副本，改 `textContent` 改的是对象本身，其他指向同一节点的引用同步看到新值——与 JS 对象共享规则一致。树有硬约束：一个节点同一时刻只有一个位置，`appendChild` 已挂接的节点会先从旧父摘下再挂接，是"移动"不是"复制"；被移除的节点若仍被变量持有，就脱离文档、不再渲染，但对象还活着。DOM 也不是最终画面：它与 CSSOM 合成渲染树，经布局、绘制才产生像素，修改只是标"脏"，重渲染按帧批量进行（深挖 6 展开）。所以"查看源代码"是服务器发来的输入快照，"检查元素"才是运行中的 DOM，两者可以完全不同。

**对照实验**：用纯对象模拟节点与 `appendChild`，验证"引用共享"与"移动不复制"。这是机制模拟，浏览器 API 行为以 MDN 为准。

```javascript
// 机制模拟：用纯 JS 对象模拟 DOM 节点与树操作，浏览器 API 行为以 MDN 为准
const assert = require('node:assert');

function createElement(tagName) {
  return { tagName, children: [], parentNode: null, textContent: '' };
}
function appendChild(parent, child) {
  if (child.parentNode) {
    const siblings = child.parentNode.children;
    siblings.splice(siblings.indexOf(child), 1); // 节点在树中只有一个位置：先脱离旧父
  }
  child.parentNode = parent;
  parent.children.push(child);
  return child;
}

const body = createElement('body');
const h1 = createElement('h1');
h1.textContent = '标题';
const p = createElement('p');
p.textContent = '你好';
appendChild(body, h1);
appendChild(body, p);

const alias = body.children[1]; // 查询拿到的是同一个对象的引用
alias.textContent = '改了';
console.log(p.textContent);
assert.strictEqual(alias, p);

const div = createElement('div');
appendChild(div, p); // 移动 = 脱离 + 挂接，不是复制
console.log(body.children.length, div.children.length, p.parentNode === div);
assert.equal(body.children.length, 1);
assert.strictEqual(p.parentNode, div);
```

```text
改了
1 1 true
```

通过 `alias` 改文字 `p` 立刻看到，证明是同一对象；`p` 挂到 `div` 后 `body` 只剩 1 个孩子，证明移动先脱离旧父。

**边界与常见误解**：DOM 是跨语言接口标准，`document` 是树入口而 `window` 是浏览器全局对象，分属不同层面。解析器容错：会补 `tbody`、修正错嵌套，树结构可能与源码字面不同，勿拿源码缩进推断父子关系。

**对应基础知识**：本节"DOM 是什么"的树图与 BOM 表格是对象模型的静态对照；对象引用与共享规则见 [W01-语法与类型](W01-语法与类型.md)；按帧重渲染的代价在深挖 6 与 [W10-V8引擎与性能优化](W10-V8引擎与性能优化.md) 展开。下一步：深挖 2 解释查询集合为什么分动态与静态。

<!-- /course-supplement -->

## 🔍 二、选择元素

```javascript
// 1. 单个：getElementById（最快）
const el = document.getElementById('app');

// 2. 单个 CSS 选择器
const btn = document.querySelector('.btn-primary');

// 3. 多个 CSS 选择器（返回 NodeList）
const items = document.querySelectorAll('.item');
items.forEach(it => console.log(it));

// 4. 老 API（很少用了）
document.getElementsByClassName('item');  // HTMLCollection（动态）
document.getElementsByTagName('div');
```

> ⚠️ **HTMLCollection vs NodeList**：前者是"动态"（DOM 变它也变），后者是"静态快照"。优先用 `querySelectorAll`。

---

<!-- course-supplement: 🔍 二、选择元素 -->
### 原理深挖 2 · 查询结果：动态集合与静态快照

**问题**：都返回"一堆元素"，为什么 DOM 变化后 `querySelectorAll` 的结果不变、`getElementsByClassName` 的跟着变？循环删除为什么会"删一半就停"？

**机制推导**：差别在结果里存的是什么。静态 NodeList 存查询结果本身：调用那一刻遍历一次树，把命中节点的引用复制进列表，此后与树再无关系；动态 HTMLCollection 存查询条件加根节点，每次访问 `length` 或下标都重新过滤——一个是"照片"，一个是"实时监控"。成本随之不同：动态集合不占列表内存，但每次访问可能重走子树，循环里反复读 `length` 有隐藏开销；快照占一个数组换稳定迭代。快照里仍是节点引用：新增节点不进列表，改节点内容照样反映到页面——与深挖 1 同一条引用规则。删除 bug 是"索引前进"撞上"集合收缩"：正向删第 i 个时集合立刻缩短、后元素前移补位，i 仍加 1，补位者被跳过，三个只删两个。解法由机制直推：静态快照、倒序遍历，或固定删第 0 个直到为空。

**对照实验**：用 getter 模拟"每次访问重新查询"，用 `filter` 新数组模拟快照，再复现删除 bug。这是机制模拟，浏览器 API 行为以 MDN 为准。

```javascript
// 机制模拟：用 getter 模拟动态集合、用数组副本模拟静态快照，浏览器 API 行为以 MDN 为准
const assert = require('node:assert');

const items = [{ cls: 'item' }, { cls: 'item' }];
function querySelectorAll(list, cls) {
  return list.filter(el => el.cls === cls); // filter 生成新数组：查询时刻的快照
}
function getElementsByClassName(list, cls) {
  return {
    get length() { return list.filter(el => el.cls === cls).length; }, // 每次访问都重新查询
    item(i) { return list.filter(el => el.cls === cls)[i]; },
  };
}

const snapshot = querySelectorAll(items, 'item');
const live = getElementsByClassName(items, 'item');
console.log(snapshot.length, live.length);
items.push({ cls: 'item' }); // DOM 变了
console.log(snapshot.length, live.length);
assert.equal(snapshot.length, 2);
assert.equal(live.length, 3);

// 经典 bug：正向遍历动态集合边删边移，索引会"跳过"元素
const box = [{ cls: 'x' }, { cls: 'x' }, { cls: 'x' }];
const liveX = getElementsByClassName(box, 'x');
for (let i = 0; i < liveX.length; i++) {
  box.splice(box.indexOf(liveX.item(i)), 1);
}
console.log(box.length); // 剩 1 个，而不是 0
assert.equal(box.length, 1);
```

```text
2 2
2 3
1
```

新增后快照仍 2、动态集合变 3；删除循环结束还剩 1 个，正是索引跳过补位者的结果。

**边界与常见误解**：动态性不按 API 新旧判断：`childNodes` 就是动态集合，以文档 live/static 标注为准。快照只是名单固定，节点仍可变；持续感知变化用第九节 MutationObserver，别轮询长度。

**对应基础知识**：本节"HTMLCollection vs NodeList"警告框是结论版；节点引用与树操作承接深挖 1；`filter`、`for...of` 背后的迭代器与数组方法见 [W07-ES6进阶特性](W07-ES6进阶特性.md)。下一步：深挖 3 看监听器怎样登记。

<!-- /course-supplement -->

## ✏️ 三、增删改查

### 创建 + 插入

```javascript
const div = document.createElement('div');
div.textContent = '我是新元素';
div.className = 'box';

document.body.appendChild(div);              // 追加到末尾
document.body.insertBefore(div, firstChild); // 插入到指定位置前
parent.replaceChild(newNode, oldNode);       // 替换
parent.removeChild(oldNode);                 // 删除

// 现代 API（更好用）
parent.append(div, '文本节点');   // 可一次插入多个 + 字符串
parent.prepend(div);             // 插到开头
oldNode.replaceWith(newNode);    // 替换自己
oldNode.remove();                // 删除自己
```

### 修改属性

```javascript
// classList（推荐）
el.classList.add('active');
el.classList.remove('hidden');
el.classList.toggle('open');
el.classList.contains('active');  // true/false

// dataset（自定义 data-* 属性）
// HTML: <div data-user-id="42" data-role="admin"></div>
el.dataset.userId;   // "42"  注意 camelCase
el.dataset.role;     // "admin"

// style（行内样式）
el.style.color = 'red';
el.style.backgroundColor = '#fff';

// 属性
el.setAttribute('aria-hidden', 'true');
el.getAttribute('href');
el.removeAttribute('disabled');
```

### 文本 vs HTML

| 属性 | 行为 | 安全性 |
|---|---|---|
| `textContent` | 纯文本（保留所有空白） | ✅ 安全 |
| `innerText` | 纯文本（受 CSS 影响，会触发重排） | ✅ 安全 |
| `innerHTML` | **解析 HTML** | ⚠️ XSS 风险 |

```javascript
el.textContent = '<b>你好</b>';   // 显示字面量 <b>你好</b>
el.innerHTML = '<b>你好</b>';     // 显示加粗的 你好

// 用户输入永远不要直接 innerHTML！
el.innerHTML = userInput;  // ❌ XSS！
el.textContent = userInput; // ✅
```

---

## 🎯 四、事件 = 用户与页面的对话

### 基本绑定

```javascript
const btn = document.querySelector('#btn');

function handleClick(e) {
  console.log('点了！', e);
}

btn.addEventListener('click', handleClick);
btn.removeEventListener('click', handleClick); // 注意：函数引用必须一致

// 第三个参数
btn.addEventListener('click', handler, {
  once: true,      // 只触发一次自动移除
  capture: true,   // 捕获阶段触发
  passive: true,   // 承诺不调 preventDefault（滚动优化）
});
```

### 事件对象 event

```javascript
btn.addEventListener('click', (e) => {
  e.target;         // 真正被点击的元素
  e.currentTarget;  // 绑定监听器的元素（= btn）
  e.type;           // "click"
  e.clientX, e.clientY;  // 鼠标坐标
  e.preventDefault();    // 阻止默认行为（如表单提交、链接跳转）
  e.stopPropagation();   // 阻止冒泡
});
```

> 📖 **target vs currentTarget**：你点 `<button><span>OK</span></button>` 的 span，`target` 是 span，`currentTarget` 是 button（事件实际绑在 button 上）。

---

<!-- course-supplement: 🎯 四、事件 = 用户与页面的对话 -->
### 原理深挖 3 · 事件绑定：监听器登记表与两个 target

**问题**：`removeEventListener` 传一个"长得一样"的函数为什么移不掉？点按钮里的 span，`e.target` 是 span 而 `e.currentTarget` 是 button——事件对象在描述谁？

**机制推导**：`addEventListener` 是往节点的监听器登记表追加记录：类型、回调引用、捕获标志及 once/passive 选项。登记的是引用不是函数文本，移除按"类型 + 引用 + 捕获标志"匹配；箭头函数每次求值都新建对象，引用不同自然匹配不上——与 `===` 比较两个内容相同的对象不相等是同一身份问题。事件对象是每次派发新建的上下文：`target` 派发时固定为实际命中的最深层节点，全程不变；`currentTarget` 动态指向"正在执行监听器的节点"，冒泡到 button 时换成 button。委托里用 target 找"谁被点了"、currentTarget 找"绑在谁身上"。选项也作用于登记表：`once` 首次触发后自动移除；`capture` 决定记录在哪个阶段被消费（深挖 4）；`passive` 承诺不调 preventDefault，浏览器不必等回调就能滚动。注册与派发两阶段独立，绑了不触发、移了还触发由此解释。

**对照实验**：用数组模拟登记表验证引用匹配，再模拟派发时两个 target 的赋值。这是机制模拟，浏览器 API 行为以 MDN 为准。

```javascript
// 机制模拟：用纯对象模拟监听器登记表与事件对象，浏览器 API 行为以 MDN 为准
const assert = require('node:assert');

function makeNode(name) { return { name, listeners: [] }; }
function addEventListener(node, type, fn, capture = false) {
  node.listeners.push({ type, fn, capture }); // 登记的是"函数引用"
}
function removeEventListener(node, type, fn, capture = false) {
  const i = node.listeners.findIndex(
    l => l.type === type && l.fn === fn && l.capture === capture);
  if (i !== -1) node.listeners.splice(i, 1);
}

const btn = makeNode('button');
const span = makeNode('span'); // 真正被点到的子元素
const handler = e => console.log(`currentTarget=${e.currentTarget.name} target=${e.target.name}`);
addEventListener(btn, 'click', handler);
removeEventListener(btn, 'click', e => console.log('never')); // 新箭头函数：引用不同，移不掉
console.log(btn.listeners.length);
assert.equal(btn.listeners.length, 1);

// 派发：target 固定为 span，currentTarget 指向正在执行监听器的节点
const event = { type: 'click', target: span, currentTarget: null };
for (const l of btn.listeners) {
  if (l.type === event.type) {
    event.currentTarget = btn;
    l.fn(event);
  }
}
removeEventListener(btn, 'click', handler); // 同一引用，移除成功
console.log(btn.listeners.length);
assert.equal(btn.listeners.length, 0);
```

```text
1
currentTarget=button target=span
0
```

新箭头函数移除失败，登记表仍 1 条；派发时 target 固定 span、currentTarget 是 button；原引用移除后归零。

**边界与常见误解**：要能移除就保存同一函数引用（具名函数或变量接住），内联箭头函数可改用 AbortController 的 signal 统一解绑。`passive` 只影响默认行为调度，不会让回调执行更快；target 可能是按钮里的子元素，别假设它就是绑定元素。

**对应基础知识**：本节"基本绑定"与"事件对象 event"两小节是 API 对照；函数引用与身份比较见 [W01-语法与类型](W01-语法与类型.md) 和 [W02-函数与this](W02-函数与this.md)。下一步：深挖 4 看登记表怎样沿传播路径被消费。

<!-- /course-supplement -->

## 🌊 五、事件流：捕获 → 目标 → 冒泡

```
        ┌──────────┐
   ⬇ 捕获     window
        │  document
        │  body
        │  div.outer
        │  button     ← 目标阶段
        │  div.outer
        │  body
        │  document
   ⬆ 冒泡     window
        └──────────┘
```

```javascript
outer.addEventListener('click', () => console.log('外层捕获'), true);  // 捕获
outer.addEventListener('click', () => console.log('外层冒泡'));        // 冒泡
inner.addEventListener('click', () => console.log('内层'));

// 点 inner 输出顺序：外层捕获 → 内层 → 外层冒泡
```

### 事件委托（必学）

> 💡 **核心思想**：把监听器绑在父元素上，通过 `e.target` 判断真正被点的子元素。

```javascript
// ❌ 笨办法：每个 li 都绑监听器（100 个就 100 个）
document.querySelectorAll('li').forEach(li => {
  li.addEventListener('click', () => { /* ... */ });
});

// ✅ 委托：父元素一个监听器搞定，新增 li 自动生效
ul.addEventListener('click', (e) => {
  if (e.target.tagName === 'LI') {
    console.log('点了', e.target.textContent);
  }
  // 更精准：matches
  if (e.target.matches('li.deletable')) {
    e.target.remove();
  }
});
```

**优点**：性能好、动态元素自动响应、内存占用低。

---

<!-- course-supplement: 🌊 五、事件流：捕获 → 目标 → 冒泡 -->
### 原理深挖 4 · 事件流：传播路径在派发时确定与委托

**问题**：点一次按钮，为什么 body、document 的监听器也触发？捕获冒泡先后由什么决定？委托只绑一个父级监听器，为什么管得住上千个子元素、包括新增的？

**机制推导**：派发那一刻先确定传播路径——从 window/document 到目标节点的节点链；路径是派发时刻的快照，处理器中途把节点移出树也按原路径走完。随后三段执行：捕获从根走向目标的父亲，只触发 capture 监听器；目标阶段在目标节点上按注册顺序触发两类监听器，不分捕获冒泡；冒泡从父亲走回根，只触发非 capture。所以"外层捕获 → 内层 → 外层冒泡"由路径方向与阶段决定，与绑定先后无关。`stopPropagation` 置"停"标志：后续节点不再收到事件，同一节点剩余监听器仍执行；`preventDefault` 取消默认行为（跳转、提交），不影响传播——两开关作用于不同环节。委托是"冒泡 + target"的直接应用：后代点击都冒泡到父级，唯一监听器用 `e.target`（或向上 `closest`）识别命中者；路径派发时才计算，新增子节点天然落在路径上，无需重绑，千个 li 从千条记录变一条，成本与内存 O(n)→O(1)；代价是处理器自己匹配，且留意不冒泡的事件。

**对照实验**：手写 dispatch 模拟三阶段顺序、stopPropagation 与委托的向上匹配。这是机制模拟，浏览器 API 行为以 MDN 为准。

```javascript
// 机制模拟：手写 dispatch 模拟捕获/目标/冒泡顺序与委托匹配，浏览器 API 行为以 MDN 为准
const assert = require('node:assert');

function node(name, parent = null) {
  const n = { name, parent, children: [], listeners: [] };
  if (parent) parent.children.push(n);
  return n;
}
function on(n, type, fn, capture = false) { n.listeners.push({ type, fn, capture }); }

function dispatch(target, type) {
  const path = [];
  for (let n = target; n; n = n.parent) path.unshift(n); // 传播路径在派发时刻确定
  const ancestors = path.slice(0, -1);
  const event = {
    type, target, currentTarget: null, stopped: false,
    stopPropagation() { this.stopped = true; },
  };
  function invoke(n, phase) {
    event.currentTarget = n;
    for (const l of n.listeners) {
      if (l.type !== type) continue;
      // 目标节点不分捕获/冒泡，按注册顺序触发
      if (n !== target && (phase === 'capture') !== l.capture) continue;
      l.fn(event);
      if (event.stopped) return;
    }
  }
  for (const n of ancestors) { invoke(n, 'capture'); if (event.stopped) return; }
  invoke(target, 'target'); if (event.stopped) return;
  for (const n of [...ancestors].reverse()) { invoke(n, 'bubble'); if (event.stopped) return; }
}

const body = node('body');
const ul = node('ul', body);
const li = node('li', ul);
const order = [];
on(body, 'click', () => order.push('body捕获'), true);
on(ul, 'click', () => order.push('ul捕获'), true);
on(li, 'click', () => order.push('li冒泡'));       // 先注册
on(li, 'click', () => order.push('li捕获'), true); // 后注册：目标阶段按注册顺序
on(ul, 'click', () => order.push('ul冒泡'));
on(body, 'click', () => order.push('body冒泡'));
dispatch(li, 'click');
console.log(order.join(' → '));
assert.deepEqual(order, ['body捕获', 'ul捕获', 'li冒泡', 'li捕获', 'ul冒泡', 'body冒泡']);

// stopPropagation：路径上后续节点不再收到事件
const order2 = [];
const outer = node('outer');
const inner = node('inner', outer);
on(outer, 'click', () => order2.push('outer冒泡'));
on(inner, 'click', e => { order2.push('inner'); e.stopPropagation(); });
dispatch(inner, 'click');
console.log(order2.join(' → '));
assert.deepEqual(order2, ['inner']);

// 委托：ul 只绑一个监听器，从 target 向上找 li（模拟 closest）
const list = node('ul');
on(list, 'click', e => {
  for (let n = e.target; n && n !== e.currentTarget.parent; n = n.parent) {
    if (n.name === 'li') { console.log('委托命中:', n.text); break; }
  }
});
const liA = node('li', list); liA.text = '旧任务';
const spanA = node('span', liA);
dispatch(spanA, 'click'); // 点 li 里的 span 也能命中 li
const liB = node('li', list); liB.text = '新任务'; // 绑定之后才新增
dispatch(liB, 'click'); // 无需重新绑定，自动生效
```

```text
body捕获 → ul捕获 → li冒泡 → li捕获 → ul冒泡 → body冒泡
inner
委托命中: 旧任务
委托命中: 新任务
```

首行验证三阶段顺序：目标节点先注册的冒泡监听器先执行；次行验证 stopPropagation 截断后续节点；后两行验证委托命中 span 背后的 li，新增 li 自动生效。

**边界与常见误解**：focus/blur、mouseenter/mouseleave 不冒泡（focusin/focusout 冒泡）；目标阶段谁先执行看注册顺序，不是捕获优先。委托时 target 可能是 li 里的 span，判 `tagName === 'LI'` 会漏，用 `closest` 向上找。

**对应基础知识**：本节传播示意图与"事件委托（必学）"是结论版；两个 target 的赋值承接深挖 3，向上匹配与深挖 1 的树遍历同构；第十节 TodoList 是完整应用。下一步：深挖 5 控制高频调用成本。

<!-- /course-supplement -->

## 🖱️ 六、拖拽实战

```javascript
const box = document.querySelector('.draggable');
let offsetX, offsetY, dragging = false;

box.addEventListener('mousedown', (e) => {
  dragging = true;
  offsetX = e.clientX - box.offsetLeft;
  offsetY = e.clientY - box.offsetTop;
});

document.addEventListener('mousemove', (e) => {
  if (!dragging) return;
  box.style.left = (e.clientX - offsetX) + 'px';
  box.style.top = (e.clientY - offsetY) + 'px';
});

document.addEventListener('mouseup', () => dragging = false);
```

> ⚠️ `mousemove` 必须绑在 `document` 上（否则鼠标移出 box 就丢失）。

---

## ⏱️ 七、防抖 vs 节流（手写）

### 防抖（debounce）：只执行最后一次

> 📖 **场景**：搜索框输入完毕再请求、窗口 resize 完成才计算。

```javascript
function debounce(fn, delay = 300) {
  let timer;
  return function (...args) {
    clearTimeout(timer);
    timer = setTimeout(() => fn.apply(this, args), delay);
  };
}

const search = debounce((kw) => fetch(`/api?q=${kw}`), 500);
input.addEventListener('input', (e) => search(e.target.value));
```

### 节流（throttle）：固定频率执行

> 📖 **场景**：滚动加载更多、按钮防连点。

```javascript
function throttle(fn, delay = 300) {
  let last = 0;
  return function (...args) {
    const now = Date.now();
    if (now - last >= delay) {
      last = now;
      fn.apply(this, args);
    }
  };
}
```

| 对比 | 防抖 | 节流 |
|---|---|---|
| 触发 | 停止后才执行 | 固定间隔执行 |
| 场景 | 输入搜索、resize | 滚动、拖拽 |

---

<!-- course-supplement: ⏱️ 七、防抖 vs 节流（手写） -->
### 原理深挖 5 · 防抖与节流：闭包持有的定时器与时间戳

**问题**：防抖和节流都让高频调用少执行，为什么防抖只留最后一次、节流留均匀一串？timer 和 last 存在哪里，多次调用为什么不互相覆盖？

**机制推导**：状态都由闭包持有：`debounce` 的局部变量 `timer` 被返回函数引用，函数活着它就活着（作用域链规则）。每次调用先 `clearTimeout` 再设新的：间隔小于 delay 定时器就不断推倒重来，直到安静期满最后一次回调才落地——语义是"等你安静下来"，中间调用彻底丢弃。`throttle` 持有上次执行的时间戳 `last`，比较 `now - last >= delay`，满足就执行并刷新，每个 delay 窗口至多一次；首次调用 `Date.now()` 远大于 0 立即执行，即前缘触发。判据不同：防抖看"距上次调用多久"，节流看"距上次执行多久"；前者执行被调用不断推迟，后者节奏锚定自己的历史、与调用密度无关。选型：搜索联想用防抖，只有最终输入有意义；滚动上报用节流，中间过程也有价值。手写节流丢窗口内最后一次调用，练习补后缘：定时器在窗口末尾补一次，需协调 last 与 timer——参考答案复杂度的来源。

**对照实验**：真实定时器慢且不稳定，用手拨时钟与定时器队列替代 `setTimeout`/`Date.now`，逐毫秒验证执行序列。这是机制模拟，浏览器 API 行为以 MDN 为准。

```javascript
// 机制模拟：用手拨时钟与定时器队列驱动防抖/节流，浏览器 API 行为以 MDN 为准
const assert = require('node:assert');

let now = 0, seq = 0;
const timers = new Map();
function setTimeout(fn, delay) { const id = ++seq; timers.set(id, { at: now + delay, fn }); return id; }
function clearTimeout(id) { timers.delete(id); }
function tick(ms) { // 推进时钟，按到期时间先后触发定时器
  const end = now + ms;
  for (;;) {
    let best = null;
    for (const [id, t] of timers) {
      if (t.at <= end && (best === null || t.at < best.at || (t.at === best.at && id < best.id))) {
        best = { id, at: t.at, fn: t.fn };
      }
    }
    if (!best) break;
    timers.delete(best.id);
    now = best.at;
    best.fn();
  }
  now = end;
}

function debounce(fn, delay) {
  let timer; // 闭包持有唯一的定时器 id
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}
const calls = [];
const search = debounce(kw => calls.push(kw), 300);
search('h');   tick(100);
search('he');  tick(100);
search('hel'); tick(300); // 安静满 300ms 才真正执行
console.log(calls.join(','));
assert.deepEqual(calls, ['hel']);

function throttle(fn, delay) {
  let last = 0; // 闭包持有上次执行的时间戳
  return (...args) => {
    if (now - last >= delay) { last = now; fn(...args); }
  };
}
now = 1000; // 模拟 Date.now() 远大于 0，首次调用落在前缘
const moves = [];
const onMove = throttle(x => moves.push(x), 200);
onMove(1); tick(50);  // t=1000 执行
onMove(2); tick(50);  // t=1050 丢弃
onMove(3); tick(100); // t=1100 丢弃
onMove(4);            // t=1200 执行
console.log(moves.join(','));
assert.deepEqual(moves, [1, 4]);
```

```text
hel
1,4
```

防抖三次调用只落地 `hel`；节流 200ms 窗口内只执行第 1、4 次，2、3 丢弃不补。

**边界与常见误解**：防抖不是"延迟后必执行"，持续输入会让它永不触发，需 maxWait 兜底；节流也不排队，丢弃的调用不补回。两者都要用 `apply` 保留 this 与参数；timer/last 每实例各一份，两次 `debounce` 互不干扰。

**对应基础知识**：本节两个手写实现与对比表是 API 对照；闭包持状态见 [W03-闭包与作用域](W03-闭包与作用域.md)，`setTimeout` 宏任务调度见 [W05-异步与事件循环](W05-异步与事件循环.md)；前缘+后缘变体见本节"参考答案（节流前缘+后缘）"。下一步：深挖 6 看渲染怎样按帧结算。

<!-- /course-supplement -->

## 🎬 八、动画利器 requestAnimationFrame

```javascript
function animate() {
  box.style.left = (parseFloat(box.style.left || 0) + 1) + 'px';
  if (parseFloat(box.style.left) < 500) {
    requestAnimationFrame(animate);
  }
}
requestAnimationFrame(animate);
```

> 💡 **优势**：浏览器在下一帧绘制前执行（约 60fps），省电、流畅；标签页隐藏会自动暂停。

---

<!-- course-supplement: 🎬 八、动画利器 requestAnimationFrame -->
### 原理深挖 6 · 帧调度：rAF 与布局的代价

**问题**：`requestAnimationFrame`（rAF）和 `setTimeout(fn, 16)` 都约 16ms 一次，为什么前者流畅省电、后者可能掉帧？"循环里改样式再读位置"为什么卡？

**机制推导**：渲染按帧进行：60Hz 每帧约 16.7ms，依次"JS 回调 → 样式计算 → 布局 → 绘制 → 合成"，布局代价与受影响节点数成正比。写样式不立即触发这些步骤，只标"脏"，帧边界统一结算——一帧连写三次 left 也只布局一次。但读几何打破批处理：`offsetTop`、`getBoundingClientRect` 必须返回准确值，有脏标记就被迫立即布局（强制重排）；"写-读-写-读"让每次读都强制一次布局，一帧一次变一帧 N 次，即布局抖动。解法：批量读、批量写，或缓存读值复用。rAF 语义是"下一帧渲染前执行回调"，与帧节奏天然对齐：回调跑完正好赶上本帧布局绘制；新注册的回调进入再下一帧，避免同帧死循环。标签页隐藏时 rAF 暂停，setTimeout 只降频仍唤醒——省电差异所在；`setTimeout(fn, 16)` 也不保证对齐帧边界，可能落在绘制之后白等一帧。

**对照实验**：用计数器模拟"写只标脏、帧末统一布局"，对比批量写与写读交替的布局次数，再验证 rAF 逐帧注册。这是机制模拟，浏览器 API 行为以 MDN 为准。

```javascript
// 机制模拟：用计数器模拟"写只标脏、绘制前统一布局"，浏览器 API 行为以 MDN 为准
const assert = require('node:assert');

let layouts = 0, paints = 0, dirty = false;
const style = { left: 0, top: 0 };
function write(k, v) { style[k] = v; dirty = true; } // 写样式：只标脏，不立即布局
function readTop() { // 读几何：有脏标记就被迫立即布局（强制重排）
  if (dirty) { layouts++; dirty = false; }
  return style.top;
}
const rafQueue = [];
function requestAnimationFrame(fn) { rafQueue.push(fn); }
function frame() { // 一帧：先跑 rAF 回调，再统一布局 + 绘制
  const cbs = rafQueue.splice(0); // 回调里新注册的回调进入下一帧
  for (const fn of cbs) fn();
  if (dirty) { layouts++; dirty = false; }
  paints++;
}

// 场景 A：一帧内写三次，合并成一次布局
requestAnimationFrame(() => { write('left', 10); write('left', 20); write('left', 30); });
frame();
console.log(layouts, paints);
assert.equal(layouts, 1); assert.equal(paints, 1);

// 场景 B：写-读交替，每次读都强制布局（布局抖动）
requestAnimationFrame(() => {
  write('top', 10); readTop();
  write('top', 20); readTop();
  write('top', 30); readTop();
});
frame();
console.log(layouts, paints);
assert.equal(layouts, 4); assert.equal(paints, 2);

// 场景 C：回调里注册自己，进入下一帧而不是本帧死循环
let steps = 0;
function animate() {
  steps++;
  if (steps < 3) requestAnimationFrame(animate);
}
requestAnimationFrame(animate);
frame(); frame(); frame();
console.log(steps);
assert.equal(steps, 3);
```

```text
1 1
4 2
3
```

场景 A 一帧三写只布局 1 次；场景 B 三次读各强制一次布局，共 4 次布局 2 次绘制；场景 C 三帧各一步，自注册不挤进同一帧。

**边界与常见误解**：rAF 时间戳是帧开始时间而非 `Date.now()`，动画进度用相邻时间戳差；高刷屏帧间隔更短，速度按时间差不按帧数。transform/opacity 可走合成器跳过布局绘制，这是动画优先用它们的原因。

**对应基础知识**：本节动画示例与"优势"提示是入口；脏标记的对象树承接深挖 1；事件循环与时机见 [W05-异步与事件循环](W05-异步与事件循环.md)，渲染管线与性能度量在 [W10-V8引擎与性能优化](W10-V8引擎与性能优化.md) 深入；第九节三大 Observer 同是"合适时机统一通知"的批处理。

<!-- /course-supplement -->

## 👀 九、三大 Observer

```javascript
// 1. 元素是否进入视口（图片懒加载、无限滚动）
const io = new IntersectionObserver((entries) => {
  entries.forEach(e => {
    if (e.isIntersecting) console.log('进入视口', e.target);
  });
});
io.observe(document.querySelector('.lazy'));

// 2. 元素尺寸变化
new ResizeObserver(entries => { /* ... */ }).observe(el);

// 3. DOM 变化（属性、子节点）
new MutationObserver(records => { /* ... */ })
  .observe(el, { childList: true, attributes: true, subtree: true });
```

---

## 🏋️ 十、综合实战：TodoList（事件委托版）

```html
<input id="input" placeholder="输入任务" />
<button id="add">添加</button>
<ul id="list"></ul>
```

```javascript
const list = document.querySelector('#list');
const input = document.querySelector('#input');

document.querySelector('#add').addEventListener('click', () => {
  if (!input.value.trim()) return;
  const li = document.createElement('li');
  li.innerHTML = `<span>${input.value}</span> <button class="del">删除</button>`;
  list.append(li);
  input.value = '';
});

// 一个监听器搞定所有 li 的删除（事件委托）
list.addEventListener('click', (e) => {
  if (e.target.matches('.del')) {
    e.target.parentElement.remove();
  }
});
```

---

## 📝 本周练习

1. 实现 `debounce` + `throttle`，并写出"前缘 + 后缘"两种触发模式。
2. 实现可拖拽 div（边界限制：不能拖出窗口）。
3. 用 `IntersectionObserver` 实现图片懒加载。
4. 长列表虚拟滚动：1 万条数据，只渲染可视区域 + buffer。
5. TodoList 升级：本地存储、编辑、过滤完成项。

### 参考答案（节流前缘+后缘）

```javascript
function throttle(fn, delay, { leading = true, trailing = true } = {}) {
  let last = 0, timer;
  return function (...args) {
    const now = Date.now();
    if (!last && !leading) last = now;
    const remain = delay - (now - last);
    if (remain <= 0) {
      clearTimeout(timer); timer = null;
      last = now;
      fn.apply(this, args);
    } else if (!timer && trailing) {
      timer = setTimeout(() => {
        last = leading ? Date.now() : 0;
        timer = null;
        fn.apply(this, args);
      }, remain);
    }
  };
}
```

---

## ✅ 自测 Checklist

- [ ] 能解释 `target` 与 `currentTarget` 的区别
- [ ] 知道事件流三阶段
- [ ] 会用事件委托优化大量子元素
- [ ] 手写防抖、节流
- [ ] 知道 `innerHTML` 的 XSS 风险
- [ ] 用过 IntersectionObserver

---

## 🐛 常见错误

| 现象 | 原因 |
|---|---|
| `removeEventListener` 移不掉 | 传入的函数引用不一致（箭头函数每次都新建） |
| 拖拽抖动 | 没在 document 上监听 mousemove |
| innerHTML 注入脚本 | 未转义用户输入 |
| 滚动卡顿 | 没用 passive: true 或没节流 |
| forEach NodeList 不行 | 老浏览器；用 `Array.from(nodeList)` |

---

## 📚 资源

- MDN [DOM 文档](https://developer.mozilla.org/zh-CN/docs/Web/API/Document_Object_Model)
- [JavaScript.info DOM 章节](https://zh.javascript.info/document)
- 张鑫旭《现代 Web 布局》

> 🎯 **下周预告**：W07 ES6+ 进阶——Symbol、Proxy、Generator、Map/Set、可选链……Vue 3 响应式的底层就在这里！
