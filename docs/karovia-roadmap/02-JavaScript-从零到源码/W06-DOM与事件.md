---
courseOwned: true
---

# Day41 · DOM 与事件

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 让搜索结果直接出现在页面上

刚才按回车时，浏览器会重新打开页面。现在只想在表单下方显示刚输入的词。关键是接住表单的提交事件，拦下默认跳转。

在前面的 HTML 表单后放 `<p id="result"></p>`，再把下面的代码放进页面末尾的 `<script>`。

```js
const form = document.querySelector("form")
const result = document.querySelector("#result")
form.addEventListener("submit", event => {
  event.preventDefault()
  const word = new FormData(form).get("q").trim()
  result.textContent = word ? "正在查询：" + word : "请填写关键词"
})
```

浏览器把 HTML 解析为一棵由对象组成的树，叫 DOM。`querySelector` 找到其中的元素。表单提交时执行回调，`preventDefault` 取消默认页面跳转。`textContent` 把内容作为文字显示，输入尖括号也只会显示文字。

点击按钮和在输入框按回车都可能触发表单提交，所以把逻辑放在表单的 `submit` 事件上，两条路径就共用一份代码。

### 从一次提交到多条结果

准备一份只有三个标题的数组，把原来的监听器替换成下面的版本。留下前两行获取 `form` 和 `result` 的代码。

```js
const titles = ["音乐入门", "电影入门", "音乐欣赏"]
form.addEventListener("submit", event => {
  event.preventDefault()
  const word = new FormData(form).get("q").trim()
  const matches = []
  for (const title of titles) {
    if (title.includes(word)) matches.push(title)
  }
  result.textContent = matches.length ? matches.join("、") : "没找到"
})
```

输入“入门”会显示两个标题。`includes` 检查字符串里是否包含指定文字。最后一行的 `条件 ? 值一 : 值二` 叫条件表达式，匹配数为零时采用右边的提示。

输入三个空格又会怎样？清理后变成空串，所有标题都包含空串。在创建 `matches` 之前加上 `if (!word) { result.textContent = "请填写关键词"; return }`。再提交空格，确认这次没有显示全部结果。

### 新加的按钮怎样响应点击

给每一项单独绑定回调，重新生成列表后就要重新绑定。可以利用事件从子元素向父元素传播的过程，把监听器装在长期保留的列表上。

```js
const menu = document.createElement("div")
document.body.append(menu)
menu.addEventListener("click", event => {
  const button = event.target.closest("button")
  if (button && menu.contains(button)) console.log(button.dataset.id)
})
for (const id of ["A", "B"]) {
  const button = document.createElement("button")
  button.dataset.id = id
  button.textContent = "查看 " + id
  menu.append(button)
}
```

监听器比两个按钮更早创建。点击第二个按钮，控制台仍打印 B。`target` 是实际点到的元素，`currentTarget` 则是安装监听器的容器。如果以后按钮里多了图标，`closest` 还可以从图标向上找到按钮。

### 课后练习

**试一试**　按钮里还有一个图标，点图标时怎样找到绑定监听器的元素？

<details class="course-answer">
<summary>核对思路</summary>

用 `event.currentTarget`。在事件冒泡时，`event.target` 可能是里面的图标，`currentTarget` 指向当前正在执行监听器的元素。

</details>

**阶段验收**　沿用自己的搜索页。空格只显示填写提示，回车和点击都能显示相同的查询词。连续操作两次，页面不能刷新或重复追加提示。

<!-- /course-reading -->

<details class="course-reference">
<summary>深入阅读 · 改了页面为什么源文件没变、添加元素后查询结果会变吗等</summary>

<!-- course-material -->

<a id="原理深挖-1--dom-树html-被解析成活的对象模型"></a>

## 原理深挖 1 · 改了页面为什么源文件没变

<!-- course-supplement: 原理深挖 1 · 改了页面为什么源文件没变 -->
浏览器把 HTML 解析成一棵节点树，JavaScript 操作的是内存里的节点。给 `textContent` 赋值会更新当前页面。刷新时浏览器重新加载文档，未保存到其他地方的变化就消失了。

用纯对象模拟节点与 `appendChild`，验证"引用共享"与"移动不复制"。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

DOM 是跨语言接口标准，`document` 是树入口而 `window` 是浏览器全局对象，分属不同层面。解析器容错：会补 `tbody`、修正错嵌套，树结构可能与源码字面不同，勿拿源码缩进推断父子关系。
<!-- /course-supplement -->

<a id="原理深挖-2--查询结果动态集合与静态快照"></a>

## 原理深挖 2 · 添加元素后查询结果会变吗

<!-- course-supplement: 原理深挖 2 · 添加元素后查询结果会变吗 -->
`querySelectorAll` 返回查询当时匹配到的节点清单。后来添加的新节点不会进入这份清单。`getElementsByClassName` 返回的集合会随页面变化，遍历时删除成员可能使下一项向前移动，被循环跳过。

用 getter 模拟"每次访问重新查询"，用 `filter` 新数组模拟快照，再复现删除 bug。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

动态性不按 API 新旧判断：`childNodes` 就是动态集合，以文档 live/static 标注为准。快照只是名单固定，节点仍可变。持续感知变化用第九节 MutationObserver，别轮询长度。
<!-- /course-supplement -->

<a id="原理深挖-3--事件绑定监听器登记表与两个-target"></a>

## 原理深挖 3 · 点击图标时按钮怎样收到事件

<!-- course-supplement: 原理深挖 3 · 点击图标时按钮怎样收到事件 -->
监听器注册在按钮上，点击按钮里的图标时，`event.target` 可能是图标。事件到达按钮的监听器后，`event.currentTarget` 才是这个按钮。取消监听时还要提供原来的函数引用。

用数组模拟登记表验证引用匹配，再模拟派发时两个 target 的赋值。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

要能移除就保存同一函数引用（具名函数或变量接住），内联箭头函数可改用 AbortController 的 signal 统一解绑。`passive` 只影响默认行为调度，不会让回调执行更快。target 可能是按钮里的子元素，别假设它就是绑定元素。
<!-- /course-supplement -->

<a id="原理深挖-4--事件流传播路径在派发时确定与委托"></a>

## 原理深挖 4 · 新加的列表项为什么也能响应点击

<!-- course-supplement: 原理深挖 4 · 新加的列表项为什么也能响应点击 -->
点击一般会从目标沿祖先向上冒泡。把监听器放在列表上，通过 `event.target.closest("li")` 找到对应行，并确认它属于当前列表。以后新增的行也走这条路径，无需逐行重新绑定。

手写 dispatch 模拟三阶段顺序、stopPropagation 与委托的向上匹配。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

focus/blur、mouseenter/mouseleave 不冒泡（focusin/focusout 冒泡）。目标阶段谁先执行看注册顺序，不是捕获优先。委托时 target 可能是 li 里的 span，判 `tagName === 'LI'` 会漏，用 `closest` 向上找。
<!-- /course-supplement -->

<a id="原理深挖-5--防抖与节流闭包持有的定时器与时间戳"></a>

## 原理深挖 5 · 停止输入再查，还是边输入边查

<!-- course-supplement: 原理深挖 5 · 停止输入再查，还是边输入边查 -->
防抖在每次输入时重设计时器，直到用户停下一段时间才查询。节流则限制一段时间内执行的频率，连续滚动也能定期更新。前者要记住上次的计时器，后者要记住允许下次执行的时刻。

真实定时器慢且不稳定，用手拨时钟与定时器队列替代 `setTimeout`/`Date.now`，逐毫秒验证执行序列。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

防抖不是"延迟后必执行"，持续输入会让它永不触发，需 maxWait 兜底。节流也不排队，丢弃的调用不补回。两者都要用 `apply` 保留 this 与参数。timer/last 每实例各一份，两次 `debounce` 互不干扰。
<!-- /course-supplement -->

<a id="原理深挖-6--帧调度raf-与布局的代价"></a>

## 原理深挖 6 · 为什么先读取尺寸再修改样式

<!-- course-supplement: 原理深挖 6 · 为什么先读取尺寸再修改样式 -->
写入宽度后马上读取 `offsetWidth`，浏览器可能必须立刻算出新布局。循环里反复读写就会重复计算。先集中读取，再用 `requestAnimationFrame` 安排下一次绘制前的写入，可以减少来回切换。

用计数器模拟"写只标脏、帧末统一布局"，对比批量写与写读交替的布局次数，再验证 rAF 逐帧注册。这是机制模拟，浏览器 API 行为以 MDN 为准。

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

rAF 时间戳是帧开始时间而非 `Date.now()`，动画进度用相邻时间戳差。高刷屏帧间隔更短，速度按时间差不按帧数。transform/opacity 可走合成器跳过布局绘制，这是动画优先用它们的原因。
<!-- /course-supplement -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W06-DOM%E4%B8%8E%E4%BA%8B%E4%BB%B6.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
