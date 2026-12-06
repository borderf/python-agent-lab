# W06 - DOM 与事件 🌳

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W06-DOM%E4%B8%8E%E4%BA%8B%E4%BB%B6.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

> 💡 **本周目标**：让 JavaScript 真正能"操控网页"——点按钮、改文字、加元素、监听用户行为。这是前端的"灵魂"。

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

**问题**：HTML 文件只是一段文本，为什么 `document.querySelector` 能拿到一个"元素"，改它的属性就能改页面？DOM 树、HTML 源码、屏幕上的像素，三者到底是什么关系？

**机制推导**：浏览器拿到 HTML 字节后，解析器做分词与建树，产出一棵由节点对象组成的文档树：每个标签成为元素节点，每段文字成为文本节点，父子关系用对象引用记录。DOM 就是这棵暴露给 JS 的对象树——`querySelector` 拿到的不是文本副本，而是树中节点对象的引用。所以改 `textContent` 改的是对象本身，其他指向同一节点的引用看到的也是新值，这与 JS 里对象共享的规则完全一致。

树结构有一条硬约束：一个节点同一时刻只有一个树中位置。把已挂接的节点 `appendChild` 到新父节点，浏览器会先把它从旧父节点摘下再挂接，是"移动"而不是"复制"。由此可推导：`parentNode` 永远指向唯一父亲；被移除的节点对象若仍被 JS 变量持有，就成为一个脱离文档的节点，不再参与页面渲染，但对象本身还活着。

DOM 也不是最终画面。浏览器把 DOM 与 CSSOM 合成渲染树，再经布局、绘制才产生像素（本章第八节展开）。修改 DOM 只是把相关区域标记为"脏"，真正的重渲染按帧批量进行。这也解释了为什么 JS 改完页面后"查看源代码"看到的仍是服务器发来的原始文本，而"检查元素"看到的是当前 DOM——源码是输入快照，DOM 是运行中的模型，两者可以完全不同。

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

通过 `alias` 改文字，`p` 立刻看到，证明两者是同一对象；把 `p` 挂到 `div` 后，`body` 只剩 1 个孩子，证明移动会先脱离旧父节点。

**边界与常见误解**：DOM 是跨语言的接口标准，不是 JS 专属，其他语言也能通过绑定操作同一棵树。`document` 是树的入口，`window` 是浏览器全局对象，两者属于不同层面（BOM 表格列的是后者）。解析器是容错的：会自动补 `tbody`、修正错嵌套的标签，所以树结构可能与源码字面结构不同，不要拿源码缩进推断父子关系。节点 API 细节以 MDN 的 DOM 文档为准。

**对应基础知识**：本节"DOM 是什么"的树图与 BOM 表格是本块对象模型的静态对照；对象引用与共享规则见 [W01-语法与类型](W01-语法与类型.md)；机制推导里"按帧重渲染"的代价在本章第八节的原理深挖 6 与 [W10-V8引擎与性能优化](W10-V8引擎与性能优化.md) 继续展开。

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

**问题**：`querySelectorAll` 和 `getElementsByClassName` 都返回"一堆元素"，为什么 DOM 变化后前者不变、后者跟着变？为什么用循环删除元素时会出现"删了一半就停"的经典 bug？

**机制推导**：差别在于返回结果里存的是什么。静态 NodeList 存的是查询结果本身：调用那一刻遍历一次树，把命中节点的引用复制进一个列表，之后列表与树再无关系——树增删节点，列表不增不减。动态 HTMLCollection 存的是查询条件（标签名、类名）加一个根节点，每次访问 `length` 或下标都重新过滤一遍。一个是"照片"，一个是"实时监控画面"，行为差异全部由此推出。

成本与语义也随之不同：动态集合不占列表内存，但每次访问都可能重走子树，循环里反复读 `length` 有隐藏开销；静态快照占一个数组，换来稳定的迭代行为。注意快照里存的仍是节点引用：新增节点不会进列表，但修改列表中某个节点的内容照样反映到页面，因为引用指向同一个对象——与上一节的树模型是同一条规则。

删除 bug 是"索引前进"撞上"集合收缩"：正向遍历删掉第 i 个元素时，动态集合立刻缩短、后面的元素前移补位，而 i 仍加 1，于是补位到 i 的那个元素被跳过。三个元素只删掉两个。解法直接从机制推出：改用静态快照、倒序遍历，或固定删第 0 个直到集合为空。

**对照实验**：用 getter 模拟"每次访问重新查询"，用 `filter` 的新数组模拟快照，再复现删除 bug。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

新增元素后快照仍是 2、动态集合变成 3；正向删除循环结束后还剩 1 个元素，正是索引跳过补位元素的结果。

**边界与常见误解**：不要按 API 的新旧判断动态性：`querySelectorAll` 返回静态 NodeList，但 `childNodes` 是动态集合，以文档标注的 live/static 为准。静态快照不等于节点不可变，只是成员名单固定。需要持续感知 DOM 变化时，用第九节的 MutationObserver 让浏览器主动通知，而不是轮询动态集合的长度。

**对应基础知识**：本节末尾"HTMLCollection vs NodeList"警告框是本块的结论版；节点引用与树操作见本章第一节的原理深挖 1；`filter`、`for...of` 背后的迭代器与数组方法见 [W07-ES6进阶特性](W07-ES6进阶特性.md)。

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

**问题**：`removeEventListener` 为什么传一个"长得一样"的函数就移不掉监听器？点击按钮里的 span 时，`e.target` 是 span 而 `e.currentTarget` 是 button——事件对象到底在描述谁？

**机制推导**：`addEventListener` 的本质是往节点的监听器登记表里追加一条记录：事件类型、回调函数引用、捕获标志，以及 once/passive 等选项。登记的是引用而不是函数文本，移除时按"类型 + 引用 + 捕获标志"匹配记录。箭头函数每次求值都创建新的函数对象，引用不同自然匹配不上——这和用 `===` 比较两个内容相同的对象不相等是同一个身份问题。

事件对象则是每次派发新建的"派发上下文"，不是节点的常驻属性。`target` 在派发时刻确定：它是实际命中的最深层节点，整个传播过程不再改变；`currentTarget` 在传播中动态赋值，指向"当前正在执行监听器的节点"。事件从 span 冒泡到 button 时，target 始终是 span，currentTarget 则换成 button。所以委托处理器里用 target 找"谁被点了"，用 currentTarget 找"我绑在谁身上"，两者缺一不可。

选项也作用在登记表上：`once` 让记录在首次触发后被自动移除；`capture` 决定记录在捕获阶段还是冒泡阶段被消费（下一节展开）；`passive` 是向浏览器承诺"此回调不会调 preventDefault"，浏览器因此不必等回调结束就能开始滚动。把"注册"与"派发"看成两个独立阶段，就能解释绑了不触发、移了还在触发这类现象。

**对照实验**：用数组模拟登记表，验证移除靠引用匹配，再模拟派发时两个 target 的赋值。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

新箭头函数移除失败后登记表仍是 1 条；派发时 target 固定为 span、currentTarget 是 button；用原引用移除后归零。

**边界与常见误解**：要能移除就必须保存同一个函数引用——用具名函数或变量接住；内联箭头函数可以改用 AbortController 的 signal 统一解绑。`e.target` 可能是按钮里的图标或文字节点所在的子元素，不要假设它就是绑定元素。`passive` 只影响默认行为的调度，不会让回调本身执行得更快。注册选项的完整语义以 MDN 的 addEventListener 文档为准。

**对应基础知识**：本节"基本绑定"与"事件对象 event"两个小节是本块的 API 对照；函数引用与身份比较见 [W01-语法与类型](W01-语法与类型.md) 和 [W02-函数与this](W02-函数与this.md)；登记表如何沿传播路径被消费，在本章第五节的原理深挖 4 展开。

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

**问题**：点一次按钮，为什么 body、document 上的监听器也会触发？捕获与冒泡的先后由什么决定？事件委托只绑一个父级监听器，为什么能管住上千个子元素，还包括绑定之后才新增的？

**机制推导**：事件派发的那一刻，浏览器先确定传播路径：从 window/document 一路到目标节点的节点链。路径是派发时刻的快照——即使某个处理器中途把节点移出树，本次派发仍按原路径走完。随后按三段执行：捕获阶段从根走向目标的父亲，只触发 capture 监听器；目标阶段在目标节点上把两类监听器按注册顺序触发，不再区分捕获与冒泡；冒泡阶段从父亲走回根，只触发非 capture 监听器。所以"外层捕获 → 内层 → 外层冒泡"由路径方向与阶段决定，与谁先绑定无关。

`stopPropagation` 是给事件对象置一个"停"标志：路径上后续节点不再收到事件，但同一节点上剩余的监听器仍会执行。`preventDefault` 是另一个开关，取消的是浏览器默认行为（跳转、提交），不影响传播。两个开关作用于不同环节，混用是常见错误的根源。

委托是"冒泡 + target"的直接应用：任何后代的点击都会冒泡到父级，父级唯一的监听器用 `e.target`（或从 target 向上 `closest`）识别真正命中的子元素。因为路径在派发时才计算，新增的子节点天然落在路径上，无需重新绑定。一千个 li 从一千条登记记录变成一条，绑定成本与内存都从 O(n) 降到 O(1)；代价是处理器要自己做匹配，且要留意不冒泡的事件。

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

第一行验证三阶段顺序，注意目标节点上先注册的冒泡监听器先执行；第二行验证 stopPropagation 截断后续节点；后两行验证委托能命中 span 背后的 li，且对新增 li 自动生效。

**边界与常见误解**：不是所有事件都冒泡：focus/blur 不冒泡而 focusin/focusout 冒泡，mouseenter/mouseleave 不冒泡正因如此才适合悬停逻辑。目标阶段捕获监听器不一定先执行，注册顺序才是决定因素（实验专门验证了这一点）。委托时 `e.target` 可能是 li 里的 span，直接判 `tagName === 'LI'` 会漏，应使用 `closest` 向上找。传播与默认行为的完整规则以 MDN 的事件派发文档为准。

**对应基础知识**：本节开头的传播示意图与"事件委托（必学）"小节是本块的结论版；target 与 currentTarget 的赋值机制见本章第四节的原理深挖 3；第十节 TodoList 是委托的完整应用；向上匹配的思路与第一节原理深挖 1 的树遍历同构。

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

**问题**：防抖和节流都是"让高频调用少执行"，为什么防抖只留最后一次、节流却留均匀的一串？返回的函数里那个 timer 和 last 存在哪里，多次调用为什么不会互相覆盖？

**机制推导**：两个状态都由闭包持有。`debounce` 执行时创建局部变量 `timer`，返回的函数引用它——按作用域链规则，只要返回的函数还活着，`timer` 就一直活着。每次调用先 `clearTimeout` 旧定时器再设新的：只要相邻调用间隔小于 delay，定时器就不断被推倒重来，回调始终轮不到执行；直到出现一段完整的安静期，最后一次回调才落地。所以防抖的语义是"等你安静下来"，代价是中间调用被彻底丢弃。

`throttle` 持有的是 `last`——上次执行的时间戳。每次调用比较 `now - last >= delay`：满足就执行并刷新 last，否则丢弃。首次调用时 `Date.now()` 远大于初始值 0，所以立即执行，这叫前缘触发；之后每个 delay 窗口至多执行一次。两者的判据不同：防抖看"距上次调用多久"，节流看"距上次执行多久"。前者的执行时刻被调用不断推迟，后者的执行节奏锚定在自己的历史上，与调用密度无关。

由机制可推出选型与变体：搜索联想用防抖，因为只有最终输入有意义；滚动位置上报用节流，因为中间过程也有价值、只是不必太密。本节手写版节流会丢掉窗口内最后一次调用，所以练习要求补后缘：用一个定时器在窗口末尾补执行一次。前缘加后缘要同时协调 last 与 timer 两个状态，这正是参考答案复杂度的来源。

**对照实验**：真实定时器慢且不稳定，这里用手拨时钟与定时器队列替代 `setTimeout`/`Date.now`，逐毫秒推进验证丢弃与执行序列。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

防抖三次调用只落地最后的 `hel`；节流在 200ms 窗口内只执行第 1、4 次，中间的 2、3 被丢弃且不补执行。

**边界与常见误解**：防抖不是"延迟后必执行"——持续不断的输入会让它永远不触发，需要 maxWait 兜底。节流也不是排队执行，被丢弃的调用不会补回来。两者都要保留 this 与参数（本节实现用 `apply`），否则作为对象方法调用时会丢失接收者。timer 与 last 是每个实例各一份：调用两次 `debounce` 得到两个互不干扰的闭包。

**对应基础知识**：本节两个手写实现与对比表是本块的 API 对照；闭包持有状态的作用域链机制见 [W03-闭包与作用域](W03-闭包与作用域.md)；`setTimeout` 的宏任务调度与回调执行时机见 [W05-异步与事件循环](W05-异步与事件循环.md)；前缘加后缘变体见本节"参考答案（节流前缘+后缘）"。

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

**问题**：`requestAnimationFrame` 和 `setTimeout(fn, 16)` 都是"大约每 16ms 执行一次"，为什么前者流畅省电、后者可能掉帧？为什么"循环里改样式再读位置"会让页面明显变卡？

**机制推导**：浏览器渲染按帧进行：60Hz 屏幕每帧约 16.7ms，一帧内依次做"执行 JS 回调 → 样式计算 → 布局 → 绘制 → 合成"。布局计算各节点的几何位置，代价与受影响节点数量成正比；绘制把像素填出来。JS 写样式本身并不立即触发这些步骤，只是把相关节点标记为"脏"，浏览器在帧边界统一结算——一帧内连写三次 left，也只布局一次。

但读几何会打破批处理：`offsetTop`、`getBoundingClientRect` 这类属性必须返回准确值，若存在未结算的脏标记，浏览器被迫立即布局，这叫强制重排。"写-读-写-读"循环让每次读都强制一次完整布局，把一帧一次布局变成一帧 N 次，即布局抖动。解法由机制直接推出：批量读、批量写，或把读到的值缓存起来复用。

rAF 的注册语义是"在下一帧渲染前执行回调"，与帧节奏天然对齐：回调执行完正好赶上本帧的布局与绘制，不空转也不错过；回调里新注册的回调进入再下一帧，避免同一帧内无限循环。标签页隐藏时浏览器暂停 rAF，而 setTimeout 只是被降频仍会唤醒，这是省电差异的来源。`setTimeout(fn, 16)` 不保证与帧边界对齐，可能落在绘制之后，白白多等一帧。

**对照实验**：用计数器模拟"写只标脏、帧末统一布局"，对比批量写与写读交替的布局次数，再验证 rAF 的逐帧注册。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

场景 A 一帧三次写只布局 1 次；场景 B 三次读各强制一次布局，加上场景 A 共 4 次布局、2 次绘制；场景 C 三帧各执行一步，自注册不会挤进同一帧。

**边界与常见误解**：rAF 回调收到的时间戳是帧开始时间，不是 `Date.now()`，做动画进度要用相邻时间戳差值。60fps 只是常见假设，高刷屏帧间隔更短，动画速度应按时间差计算而不是按帧数。transform/opacity 动画可走合成器、跳过布局与绘制，这是动画优先用它们的原因；具体分层规则随浏览器实现变化，以 MDN 与渲染性能文档为准。

**对应基础知识**：本节动画示例与"优势"提示是本块的入口；脏标记作用的对象树模型见本章第一节的原理深挖 1；回调执行依赖的事件循环与任务时机见 [W05-异步与事件循环](W05-异步与事件循环.md)；渲染管线与性能度量在 [W10-V8引擎与性能优化](W10-V8引擎与性能优化.md) 深入；第九节三大 Observer 同样是"浏览器在合适时机统一通知"的批处理思路。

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
