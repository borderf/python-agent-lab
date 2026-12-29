# 35 DOM与事件

> JavaScript 与浏览器　·　主课　·　本课焦点：用事件更新页面　·　含验收约 3 小时

## 引子 · 用户输入了一对尖括号，页面应该显示什么？

问题是 `<b>VPN</b>`。如果你只看到加粗的 VPN，页面已经把原话当作一段标记处理了。

**学到什么程度**　能用事件路径解释委托、默认行为和动态内容。浏览器内部派发算法可延后。

**本课主线**　DOM 是一棵常驻内存的对象树，HTML 只是它最初的序列化文本；改 DOM 就是改这棵树的节点，事件则沿着树上的路径从外到内再由内向外传播。后面的委托、拖拽、防抖、动画和观察器，全都是在“树怎么组织”和“主线程什么时候有空”这两件事上做文章。

## 第 1 步 · 先把用户的话原样放回页面

页面里放一个 `<p id="answer"></p>`。在浏览器控制台运行下面两行。页面应该连尖括号一起显示，元素面板里也没有新增 b 节点。
```js
const output = document.querySelector("#answer")
output.textContent = "<b>VPN</b>"
```

### DOM 是什么？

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

#### BOM = 浏览器对象模型

DOM 管网页文档树，BOM 管窗口、历史、地址栏，这些对象都挂在 `window` 下。改 `location.href` 即跳页，`history.back()` 后退，`history.pushState` 改 URL 不刷新（前端路由基础）。判断浏览器能力别信易伪造的 `navigator.userAgent`，写 `'localStorage' in window` 特性检测更准。

| 对象 | 作用 | 例子 |
|---|---|---|
| `window` | 顶层对象（全局） | `window.alert()` |
| `location` | 当前 URL | `location.href` |
| `navigator` | 浏览器信息 | `navigator.userAgent` |
| `history` | 历史记录 | `history.back()` |
| `screen` | 屏幕信息 | `screen.width` |

### 增删改查

#### 创建 + 插入

`createElement` 只在内存造节点，直到 `appendChild` 挂进 body 才显示；若节点已在页面别处，`appendChild` 是把它移动到新位置而非复制。新老 API 区别在“谁当主语”：老写法由父容器调（`insertBefore`/`removeChild`）；现代 `append`/`prepend` 还能直接收字符串，`replaceWith`/`remove` 直接对自己调，不用先找父节点。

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

#### 修改属性

`classList.toggle('open')` 防类名重复；`dataset.userId` 对应 `data-user-id`，读出的是字符串需自转数字。重点坑是 `disabled` 布尔属性只看在不在、不看值：`setAttribute('disabled', 'false')` 照样禁用！解除要 `removeAttribute('disabled')` 或 `el.disabled = false`。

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

#### 文本 vs HTML

| 属性 | 行为 | 安全性 |
|---|---|---|
| `textContent` | 纯文本（保留所有空白） | ✅ 安全 |
| `innerText` | 纯文本（受 CSS 影响，会触发重排） | ✅ 安全 |
| `innerHTML` | **解析 HTML** | ⚠️ XSS 风险 |

`textContent` 把内容当纯文本，赋 `<b>你好</b>` 会原样显示尖括号；`innerHTML` 会走 HTML 解析器变成真标签。若 `userInput` 来自用户评论，`innerHTML` 会把 `<img src=x onerror="...">` 当代码执行盗取 Cookie（XSS）。原则：用户输入一律用 `textContent`；非展示富文本不可时，先用 DOMPurify 消毒再赋值。

```javascript
el.textContent = '<b>你好</b>';   // 显示字面量 <b>你好</b>
el.innerHTML = '<b>你好</b>';     // 显示加粗的 你好

// 用户输入永远不要直接 innerHTML！
el.innerHTML = userInput;  // ❌ XSS！
el.textContent = userInput; // ✅
```

## 第 2 步 · 把点击和回车收进同一个入口

给表单下方再放一个空的 `<ul id="sources"></ul>` 保存来源。新问题提交时先清空旧来源，否则用户会把上一次的引用当成本次证据。

### 案例推演 · 先预测结果，再看演示

提交时用 `event.preventDefault()` 保持页面，再用 `sources.replaceChildren()` 清除旧引用，最后把问题赋给 `output.textContent`。从树上看，output 里面只增加一个文本节点，浏览器没有创建 b 元素。

把这一版另存为 `submit.html`，直接用浏览器打开。脚本要放在表单后面，执行时才能找到前面的元素。
```html
<meta charset="utf-8">
<form>
  <label for="q">问题</label><input id="q" required>
  <button type="submit">提问<span>↗</span></button>
</form>
<p id="answer"></p>
<ul id="sources"><li>旧引用 F2</li></ul>
<script>
  const form = document.querySelector("form")
  form.addEventListener("submit", event => {
    event.preventDefault()
    document.querySelector("#sources").replaceChildren()
    document.querySelector("#answer").textContent = form.querySelector("#q").value
  })
</script>
```
输入 `<b>VPN</b>` 并回车。旧引用应该消失，字母 b 和尖括号仍可见。刷新后改点箭头，检查结果是否相同。

### 事件 = 用户与页面的对话

#### 基本绑定

三点记牢：绑定写 `handleClick` 不带括号，写 `handleClick()` 会立刻执行并把返回值 undefined 当监听器；`removeEventListener` 要传当初同一个函数引用，注册用匿名箭头后面换一个新箭头是删不掉的；第三参数 `once: true` 触发一次自动解绑，`passive: true` 常用于滚动事件承诺不阻止默认行为以提升流畅度。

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

#### 事件对象 event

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

## 第 3 步 · 从图标点下去，谁收到了事件

### 事件流：捕获 → 目标 → 冒泡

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

#### 事件委托（必学）

> 💡 **核心思想**：把监听器绑在父元素上，通过 `e.target` 判断真正被点的子元素。

事件委托利用冒泡把监听器只绑在父 `ul` 上，后动态新增的 `<li>` 也自动生效。别直接用 `e.target.tagName === 'LI'`：若 `li` 里包了 `<span>`，点到文字时 `e.target` 是 span 会漏判！改用 `e.target.closest('li')` 从被点元素向上找最近的 `li`，必要时用 `ul.contains(...)` 确认在本列表内。

```javascript
// ❌ 笨办法：每个 li 都绑监听器（100 个就 100 个）
document.querySelectorAll('li').forEach(li => {
  li.addEventListener('click', () => { /* ... */ });
});

// ✅ 委托：父元素一个监听器搞定，新增 li 自动生效
ul.addEventListener('click', (e) => {
  const li = e.target.closest('li');   // 向上找 li：点在 li 内部的 span/button 上也能命中
  if (li && ul.contains(li)) {
    console.log('点了', li.textContent);
  }
  // 更精准：closest 匹配带 deletable 类的 li
  const deletable = e.target.closest('li.deletable');
  if (deletable && ul.contains(deletable)) {
    deletable.remove();
  }
});
```

**优点**：性能好、动态元素自动响应、内存占用低。

### 机制串讲 · DOM 是活的节点树，事件沿着树的路径走

DOM 不是 HTML 文本本身，而是浏览器按 HTML 解析出来的一棵常驻内存的对象树：HTML 字符串就像建筑物的图纸，DOM 是已经盖好的房子。`createElement`、`appendChild`、`remove` 改的是这棵树的节点指针和父子关系，浏览器随后按需重新计算样式、布局和绘制；频繁在循环里插节点或反复读取布局信息（如 offsetWidth）会迫使浏览器反复重排，所以批量修改用 `DocumentFragment` 或先拼好再一次性插入会快得多。

事件流就是沿着这棵树上某个节点的祖先链派发的：从 window 一路往下到目标节点叫捕获阶段，在目标上触发后，再沿原路往上冒泡叫冒泡阶段。事件委托只是利用“子节点的点击一定会冒泡到父节点”这条物理性质：把监听器挂在父元素上，在回调里通过 `event.target.closest('button')` 找出真正被点的按钮——好处不只是少绑几百个监听器，更在于后来动态新增的列表项自动拥有同样的交互。`preventDefault()` 拦的是浏览器默认动作（比如表单提交或链接跳转），`stopPropagation()` 拦的是传播，两者解决不同问题，混用常导致“事件明明触发了却不冒泡”的困惑。

### 原理推演 · 点击按钮里的图标，为什么找不到工单号？

事件监听器挂在列表上，点击按钮中的图标时，target 可能是图标，currentTarget 是列表。先确认 target 是 Element，再用 `event.target.closest('button[data-id]')` 向上找按钮，最后核对按钮在当前列表范围内。阻止默认跳转用 preventDefault，阻止继续冒泡用 stopPropagation，二者解决的问题不同。

在上面脚本末尾加 `form.addEventListener("click", event => console.log(event.target, event.currentTarget))`。这次观察的是点击事件，提交事件的目标仍是表单。先点按钮文字，再点内部图标。若使用列表统一监听，要从目标向上找对应按钮，并确认它属于这份列表。

### 综合实战：TodoList（事件委托版）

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
  const span = document.createElement('span');
  span.textContent = input.value;   // 用户输入按纯文本插入，避免 innerHTML 拼接带来的 XSS
  const del = document.createElement('button');
  del.className = 'del';
  del.textContent = '删除';
  li.append(span, ' ', del);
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

<details>
<summary>按需展开 · 拖拽实战</summary>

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

</details>

## 第 4 步 · 连续输入时，哪些动作值得推迟

### 防抖 vs 节流（手写）

#### 防抖（debounce）：只执行最后一次

> 📖 **场景**：搜索框输入完毕再请求、窗口 resize 完成才计算。

防抖包装函数每次触发先 `clearTimeout` 取消旧定时器再重约 500ms，手停下才发一次请求；`fn.apply(this, args)` 保住参数 `e.target.value`。两个实战坑：闭包里的 `timer` 按实例独立，两个搜索框共用一个防抖实例会互相取消，要各建各的；防抖只减少发送次数，已发出的旧请求若晚于新响应返回会覆盖新结果，可用 `AbortController` 取消旧请求。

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

#### 节流（throttle）：固定频率执行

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

<details>
<summary>按需展开 · 动画利器 requestAnimationFrame</summary>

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

</details>

<details>
<summary>按需展开 · 三大 Observer</summary>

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

</details>

### 机制串讲 · 防抖、节流、rAF、Observer 的共同目标：别拖慢主线程

刷新率为 60 Hz 时，相邻两帧只隔约 16.7 毫秒。滚动或 resize 一秒能触发几十上百次，如果每次回调都做复杂计算，主线程就被占满，页面掉帧卡顿；防抖（等用户停下来再算）和节流（固定时间间隔最多算一次）都是把执行频率降到合理水平。`requestAnimationFrame` 更进一步：它和浏览器下一次绘制对齐，保证你改完样式后刚好赶上下一次帧刷新，不会在一帧里反复改样式触发多次布局。

`IntersectionObserver`、`ResizeObserver` 这些观察器解决的是同一个痛点的高级版本：以前想知道“元素有没有进入屏幕视野”或“元素尺寸变了”，只能在 scroll/resize 事件里主动调 `getBoundingClientRect()` 去量——量尺寸这个动作可能强迫浏览器立刻做一次布局（强制同步布局）。交给 Observer 后，由浏览器在合适的渲染时机顺带检测并通知你，既准又不添乱。你会发现“事件驱动改 DOM”和“批量读写分离、减少同步布局”其实是前端性能的一体两面。

联想查询可以等用户停顿后再发。明确按下回车则应立即提交，并清掉待触发的联想计时器。数一次实际请求，验证有没有重复发送。

### 本课练习

1. 实现 `debounce` + `throttle`，并写出"前缘 + 后缘"两种触发模式。
2. 实现可拖拽 div（边界限制：不能拖出窗口）。
3. 用 `IntersectionObserver` 实现图片懒加载。
4. 长列表虚拟滚动：1 万条数据，只渲染可视区域 + buffer。
5. TodoList 升级：本地存储、编辑、过滤完成项。

#### 参考答案（节流前缘+后缘）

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

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 选择元素（用到再查）</summary>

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

</details>

<details>
<summary>速查 · 常见错误（用到再查）</summary>

| 现象 | 原因 |
|---|---|
| `removeEventListener` 移不掉 | 传入的函数引用不一致（箭头函数每次都新建） |
| 拖拽抖动 | 没在 document 上监听 mousemove |
| innerHTML 注入脚本 | 未转义用户输入 |
| 滚动卡顿 | 没用 passive: true 或没节流 |
| forEach NodeList 不行 | 老浏览器；用 `Array.from(nodeList)` |

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 💡 **本课目标**：让 JavaScript 真正能"操控网页"——点按钮、改文字、加元素、监听用户行为。这是前端的"灵魂"。

**资源**

- MDN [DOM 文档](https://developer.mozilla.org/zh-CN/docs/Web/API/Document_Object_Model)
- [JavaScript.info DOM 章节](https://zh.javascript.info/document)
- 张鑫旭《现代 Web 布局》

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 事件流与事件委托**

给列表 ul 绑一个点击事件，如何判断点的是哪个 li 且只在按钮上触发？

**自测 2 · 防抖和节流的区别**

窗口 resize 时重新计算布局，应该用防抖还是节流？为什么？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 事件流与事件委托**

- 直觉：事件先捕获（从外到内）到目标，再冒泡（从内到外）；在父元素监听并判断 event.target 就是事件委托。
- 卡点：stopPropagation 会阻止冒泡让委托失效；preventDefault 只阻止默认行为，不阻止冒泡。

**2. 防抖和节流的区别**

- 直觉：防抖是"停下来一会儿才执行一次"（搜索联想）；节流是"固定频率最多执行一次"（滚动、拖拽）。
- 卡点：输入框用节流仍会频繁请求；滚动用防抖会等停止才响应。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- DOM 是树形对象模型；**事件冒泡**从目标向祖先传播，**捕获**从祖先向目标传播；`addEventListener(type, fn, {capture})` 可选阶段，`stopPropagation` 阻止继续传播但不阻止同元素其他监听器。
- 事件委托利用冒泡：在父容器监听一次，通过 `event.target.closest(...)` 判断来源，减少大量监听器并支持动态子节点；`preventDefault` 阻止默认行为（表单提交/链接跳转），不阻止冒泡。
- 频繁读写布局属性会触发同步重排（layout thrashing）：先批量读、再批量写；动画优先用 `transform`/`opacity` 走合成层。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**自测 Checklist**

- [ ] 能解释 `target` 与 `currentTarget` 的区别
- [ ] 知道事件流三阶段
- [ ] 会用事件委托优化大量子元素
- [ ] 手写防抖、节流
- [ ] 知道 `innerHTML` 的 XSS 风险
- [ ] 用过 IntersectionObserver

</details>

## 本课验收

表单提交时阻止默认跳转，清空旧引用，通过 `textContent` 插入原文。输入 `<b>VPN</b>`，确认屏幕展示标签文本。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

第一次提交显示带尖括号的全文。第二次提交无来源的问题，旧引用应立即消失。若还在，检查清空动作是不是只写在请求成功的分支里。

</details>

---

原作者 Karovia · [W06-DOM与事件](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W06-DOM%E4%B8%8E%E4%BA%8B%E4%BB%B6.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./34-CSS基础与Flex-Grid.md)　·　[主线目录](./index.md)　·　[下一课 · 36 ES6进阶特性 →](./36-ES6进阶特性.md)
