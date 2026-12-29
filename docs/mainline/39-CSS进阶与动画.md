# 39 CSS进阶与动画

> JavaScript 与浏览器　·　深入　·　本课焦点：让加载提示可停止　·　首轮约 1 小时，精读约 3 小时

## 引子 · 用户点了取消，为什么还在显示“加载中”？

如果代码等动画播完才结束请求状态，关掉动画后，结束事件甚至可能永远不来。

**学到什么程度**　能解释过渡、布局和业务状态的关系。先不钻研合成层的分配策略。

**本课主线**　这一课前半段讲“让样式随状态变”：CSS 变量负责把变化集中到一个源头，选择器决定状态落到哪些元素上；后半段讲“让属性随时间变”：transform 改变外观不动布局，transition 与 keyframes 是两种给属性随时间赋值的方式。渐变、阴影、滤镜只是补充的视觉效果。

## 第 1 步 · 先关掉动画，看看取消是否仍然有效

让提问按钮进入加载状态，按取消时立即恢复按钮和文字。在浏览器的样式面板临时给加载图标加上 `animation: none; transition: none;`，再做一次。如果按钮一直灰着，说明业务逻辑在等待一个可能不会到来的视觉事件。

### 案例推演 · 先预测结果，再看演示

先让取消操作直接清除 loading 并终止请求，再让样式根据 loading 改变。把过渡时间调到十秒，观察文字和按钮是否仍能立刻恢复。这样就把业务完成时刻和视觉完成时刻分开了。

### transition 过渡

> 当一个属性"改变"时，让它"花点时间"过渡，而不是瞬间变。

```css
.btn {
  background: blue;
  transition: background 0.3s ease, transform 0.2s;
}
.btn:hover {
  background: red;
  transform: scale(1.1);
}
```

#### 四个属性

四个参数依次是属性、时长、曲线、延迟。缩写里两个时间顺序固定：`transition: background 0.3s ease 0.1s` 第一个时间是时长 0.3s、第二个是延迟 0.1s，写反变成“等 0.3 秒、0.1 秒瞬间变完”。另外 `display` 和过渡到 `height: auto` 传统不支持平滑插值（手风琴高度动画常栽在这），显式指定过渡属性别滥用 `all`。

```css
transition-property: background;     /* 哪个属性 */
transition-duration: 0.3s;            /* 多久 */
transition-timing-function: ease;     /* 缓动 */
transition-delay: 0.1s;               /* 延迟 */

/* 缩写 */
transition: background 0.3s ease 0.1s;
```

#### 缓动函数

缓动曲线纵轴是完成进度、横轴是时间比例，越陡越快。`ease` 慢快慢适合 hover；`ease-in` 加速冲出适合离场；`ease-out` 快起慢停适合弹窗进场。loading 旋转圈必须用 `linear`——用 `ease` 每圈转到 360° 接缝处会减速到 0 再加速，肉眼看着一顿一顿。带负控制点的 cubic-bezier 会让曲线冲过头再回弹。

| 关键字 | 曲线 | 感觉 |
|--------|------|------|
| `linear` | 匀速 | 机械 |
| `ease` | 慢-快-慢 | 默认，自然 |
| `ease-in` | 慢-快 | 启动慢 |
| `ease-out` | 快-慢 | 减速到位 |
| `cubic-bezier(.68,-.55,.27,1.55)` | 自定义 | 反弹效果 |

可视化网站：https://cubic-bezier.com

#### 动手任务 1：弹跳按钮

```css
.btn {
  padding: 12px 24px;
  background: #2563eb;
  color: white;
  border: 0;
  border-radius: 8px;
  transition: transform 0.3s cubic-bezier(.68,-.55,.27,1.55);
  cursor: pointer;
}
.btn:hover { transform: scale(1.1) rotate(-2deg); }
.btn:active { transform: scale(0.95); }
```

<details>
<summary>按需展开 · 主题切换（暗黑模式）</summary>

**系统偏好探测**


```css
@media (prefers-color-scheme: dark) {
  body { background: #0a0a0a; color: #f5f5f5; }
}
```


**现代写法 light-dark()**


```css
:root {
  color-scheme: light dark;
}
body {
  background: light-dark(#fff, #0a0a0a);
  color: light-dark(#0a0a0a, #fff);
}
```

一行解决浅色/深色，不用写媒体查询！


**完整切换实战**


```html
<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
<meta charset="UTF-8">
<script>
  // 首屏渲染前就恢复主题，避免"闪一下白屏"；放在 body 末尾会先按默认主题画一帧
  document.documentElement.dataset.theme = localStorage.getItem('theme') || 'light';
</script>
<style>
  :root {
    --bg: #ffffff;
    --text: #0a0a0a;
    --card: #f5f5f5;
  }
  [data-theme="dark"] {
    --bg: #0a0a0a;
    --text: #f5f5f5;
    --card: #1a1a1a;
  }
  body {
    background: var(--bg);
    color: var(--text);
    transition: background .3s, color .3s;  /* 平滑过渡 */
    font-family: sans-serif;
    padding: 32px;
  }
  .card {
    background: var(--card);
    padding: 24px;
    border-radius: 8px;
    margin-top: 16px;
  }
  button {
    padding: 8px 16px;
    border: 0;
    border-radius: 6px;
    cursor: pointer;
  }
</style>
</head>
<body>
  <button onclick="toggleTheme()">切换主题</button>
  <div class="card">这是一张卡片</div>

  <script>
    function toggleTheme() {
      const html = document.documentElement;
      const next = html.dataset.theme === 'light' ? 'dark' : 'light';
      html.dataset.theme = next;
      localStorage.setItem('theme', next);
    }
  </script>
</body>
</html>
```

</details>

### 机制串讲 · CSS 变量不是变量，是沿 DOM 树继承的自定义属性

CSS 自定义属性 `var(--color)` 之所以做主题切换这么顺，是因为它遵循普通 CSS 属性的所有规则：声明在 `:root`（html 元素）上的变量会沿 DOM 树向下继承给所有子元素，局部元素可以用同名变量覆盖局部作用域（比如某个卡片里换一套强调色），同样的优先级规则也适用。所以你给 `<html data-theme="dark">` 只改一个属性，匹配 `[data-theme="dark"]` 的那组变量重新声明后，整棵树里引用 `var(--color-bg)` 的节点全部一起换色——变化只有一个源头。

把它和第 34 课的选择器优先级、继承连起来，就明白暗黑模式实现的本质只是“换一组类或属性选择器下的变量定义”，根本不需要给每个元素写两套深色样式。逻辑属性（margin-inline、padding-block）和容器查询也是同一类现代化改进：逻辑属性按阅读方向书写（适应不同文字排版方向），容器查询按父组件宽度而不是视口宽度响应——当组件被放进宽窄不同的侧栏时，只看视口宽度的媒体查询会误判，容器查询判断的是组件自己所在的盒子。

### CSS 变量 var(--name)

#### 基础语法

CSS 变量以 `--` 开头、用 `var()` 读取，靠继承从 `:root`（即 `<html>`）传到全站。两个规则：引用必须写 `var(--primary)`，直接写 `--primary` 会被当无效声明丢弃；`var(--primary, #000)` 第二个参数是变量未定义时的兜底值，写组件默认值很好用。变量名区分大小写，`--Primary` 和 `--primary` 是两个变量。

```css
:root {
  --primary: #2563eb;
  --radius: 8px;
  --gap: 16px;
}

.button {
  background: var(--primary);
  border-radius: var(--radius);
  padding: var(--gap);
}
```

`:root` ≈ `<html>`，**全局变量**写在这里。

#### 局部变量

`.card` 上的变量对自身和所有后代生效。第二块 `.card.compact` 是复合选择器（两类同时满足、中间无空格；写成 `.card .compact` 就变成后代选择器了），优先级高于 `.card`，所以紧凑卡片内边距变 12px 而普通卡仍是 24px。本质：CSS 变量就是普通 CSS 属性，同样遵守层叠优先级和继承。

```css
.card {
  --card-padding: 24px;
  padding: var(--card-padding);
}
.card.compact {
  --card-padding: 12px;   /* 覆盖 */
}
```

#### 与 JS 交互

Sass 变量编译期就替换成死值改不了，CSS 变量活在运行时能被 JS 动态改。`document.documentElement` 就是 `<html>`（对应 `:root`），在上面 `setProperty('--primary', ...)` 是行内样式优先级高过 `:root` 规则，所以所有引用 `var(--primary)` 处立即换肤。调 `style.removeProperty('--primary')` 即可还原样式表默认值，比逐个元素改颜色高效。

```js
document.documentElement.style.setProperty('--primary', '#ff0000');
```

变量可被 JS 动态改变，**整个网站颜色立即换肤**。

## 第 2 步 · 元素移动了，为什么空位还在原处

### transform 变换

#### 四大基础

transform 只改视觉绘制、不改布局占位，所以元素移走了原空位还在、兄弟不被挤开，也不触发 Reflow。`translate(x, y)` 正 y 向下、`rotate` 正角度顺时针、`scale` 是无单位倍数。组合变换按从左到右顺序作用，旋转后再平移方向会跟着偏；`translate` 百分比参照自身宽高，居中常用 `translate(-50%, -50%)`。

```css
transform: translate(100px, 50px);  /* 平移 */
transform: rotate(45deg);            /* 旋转 */
transform: scale(1.5);               /* 缩放 */
transform: skew(20deg);              /* 倾斜 */

/* 组合 */
transform: translate(50%, -50%) rotate(45deg) scale(1.2);
```

```
原始：    rotate(15deg):    scale(1.3):     translate(20,0):
┌──┐         ┌──┐             ┌──────┐          ┌──┐
│A │          \A \             │  A   │   ····   │A │
└──┘           └──┘             └──────┘          └──┘
```

#### 3D 变换

两种 perspective 别混：`perspective: 1000px` 独立属性写父容器上，所有子元素共享同一视点（九宫格翻转更统一）；`transform: perspective(800px)` 函数只作用于当前元素。数值是虚拟眼睛距离，越小变形越夸张。只写 `rotateY` 不配透视时用正交投影没有“近大远小”，看起来只是把正方形压扁而非立体翻转。

```css
.card {
  transform: perspective(800px) rotateY(20deg);
}

.parent {
  perspective: 1000px;   /* 设在父元素上效果更稳 */
}
```

`perspective` 越小越夸张（像把眼睛凑近）。

#### transform-origin

变换的"轴心"，默认是元素中心。

默认 `transform-origin: 50% 50%` 绕元素中心旋转或缩放；改成 `top left`（即 `0 0`）后左上角被钉死不动，整个盒子绕左上角甩出去。取值可用关键字、两个百分比/像素（如 `100% 0` 右上角）或 3D 第三个 Z 值。做侧边抽屉展开时常写 `left center` 把轴心定在左侧。

```css
.box {
  transform-origin: top left;   /* 从左上角旋转 */
  transform: rotate(45deg);
}
```

### 原理推演 · 位移看起来一样，旁边的元素为什么不跟着动？

把来源卡片向右平移 20px，观察下一张卡片的位置。transform 改变视觉呈现，正常文档流仍按原来的占位安排邻居。改成增加左侧外边距就可能挤动周围内容。需要腾出阅读空间时应该调整布局，仅仅做提示动效时才考虑视觉位移。

做一组相邻按钮，先用 translateX 移动左边一个，再换成增加外边距。观察右边按钮是否被挤走。原来的占位和眼睛看到的位置可以不同。

<details>
<summary>按需展开 · 选择器进阶</summary>

**:has() —— 父选择器（终于来了）**


```css
/* 卡片里有图片时去掉 padding */
.card:has(img) { padding: 0; }

/* 表单中的 input 聚焦时高亮 label */
label:has(input:focus) { color: blue; }

/* 列表项被勾选 */
li:has(input:checked) { background: yellow; }
```


**:is() / :where()**


```css
/* 旧 */
header h1, header h2, header h3 { color: red; }

/* 新 */
header :is(h1, h2, h3) { color: red; }

/* :where() 与 :is() 一样，但优先级为 0 —— 容易被覆盖 */
:where(article) p { line-height: 1.6; }
```


**:not()**


```css
li:not(.active) { color: gray; }
button:not([disabled]):hover { background: blue; }
```

</details>

<details>
<summary>按需展开 · 容器查询 @container（新一代响应式）</summary>

**痛点**


媒体查询基于**视口**，但卡片本身可能在侧栏 / 主区，宽度不同样式应不同。


**写法**


```css
.parent {
  container-type: inline-size;   /* 声明为容器 */
  container-name: card;
}

@container card (min-width: 400px) {
  .card { display: flex; gap: 16px; }
}
```

**卡片的样式根据它所在的容器宽度变**，而不是整个屏幕。组件复用之神。

</details>

<details>
<summary>按需展开 · 逻辑属性</summary>

中文从左到右、阿拉伯文从右到左。**逻辑属性自动适配**。

| 物理 | 逻辑 |
|------|------|
| `margin-left` | `margin-inline-start` |
| `margin-right` | `margin-inline-end` |
| `margin-top` | `margin-block-start` |
| `padding-left/right` | `padding-inline` |
| `padding-top/bottom` | `padding-block` |

```css
/* 不要再写 */
.box { margin-left: 16px; margin-right: 16px; }

/* 写这个 */
.box { margin-inline: 16px; }
```

</details>

## 第 3 步 · 动画可以彻底关闭吗

### @keyframes 关键帧动画

> transition 只能管"两点之间"。复杂动画用 @keyframes。

#### 基础

transition 只定义起点终点且靠交互触发，keyframes 能用多个百分比编排中间状态、配 animation 后元素一出现就自动播。百分比是单轮时间进度：`bounce 1s` 下 50% 在第 0.5 秒，向上跳 30px 后 100%（第 1 秒）回原位，`infinite` 无限循环。`animation-duration` 不写默认 `0s` 动画瞬间跑完，必须给。

```css
@keyframes bounce {
  0%   { transform: translateY(0); }
  50%  { transform: translateY(-30px); }
  100% { transform: translateY(0); }
}

.ball {
  animation: bounce 1s ease infinite;
}
```

#### 全部属性

前 4 个同 transition（duration 必写否则默认 0s 秒完），后 4 个专属项决定循环效果：`iteration-count` 管次数（数字或 infinite）；`direction: alternate` 奇偶轮正反交替，往复摆动不瞬移；`fill-mode: forwards` 让有限动画停在最后一帧（fadeOut 后保持透明不闪回）；`play-state: paused` 配合 JS 做悬停暂停。缩写两个时间仍是先时长后延迟。

```css
animation-name: bounce;
animation-duration: 1s;
animation-timing-function: ease;
animation-delay: 0s;
animation-iteration-count: infinite;   /* 或数字 */
animation-direction: alternate;        /* 来回 */
animation-fill-mode: forwards;         /* 停在最后一帧 */
animation-play-state: running;         /* 或 paused */

/* 缩写 */
animation: bounce 1s ease 0s infinite alternate forwards;
```

#### 案例：加载旋转图标

静态圆环四步：宽高 32px、`border-radius: 50%` 切圆、4px 浅灰边框、`border-top-color` 只把上边染蓝。最后一步是关键——三灰一蓝才有不对称缺口，若四边同色转起来视觉上看不出在动。`to { rotate 360deg }` 省略的 from 默认 0deg；`linear` 匀速保证循环接缝不减速。可配 `prefers-reduced-motion` 给敏感用户减动效。

```css
@keyframes spin {
  to { transform: rotate(360deg); }
}
.spinner {
  width: 32px;
  height: 32px;
  border: 4px solid #e5e7eb;
  border-top-color: #2563eb;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}
```

### 机制串讲 · transform 改外观不改盒子，transition 和 keyframes 只是两种时间驱动器

先把 transform 为什么和动画放在一起讲清楚：修改元素普通的 width、top、left，会改变它在文档流里占据的几何位置，浏览器必须重新算布局（重排），旁边的元素可能被挤动；`transform: translate(...)` 只改变元素画出来时的视觉变换，不动它在布局里的位置和其他元素的位置，计算主要交给合成层，所以动画首选 transform 和 opacity。这不是背口诀，而是渲染管线的直接推论——第 40 课会看到完整的管线图。

transition 和 keyframes 的差别则纯粹是“谁决定时间点”：transition 在你改变一个可过渡属性时自动从旧值补间到新值（比如鼠标移上去 hover 触发的状态变化），它本身没有循环概念；`@keyframes` 是自己写好整条时间轴（0% 怎样、50% 怎样、100% 怎样），由 animation 属性控制持续时间和循环次数——所以呼吸灯、加载转圈这类没有触发条件的循环效果用 keyframes，按钮悬停、面板展开收起用 transition 更顺手。滤镜、渐变、阴影那些视觉效果只是让静止画面更好看，原理上仍然只是普通的 CSS 属性。

```css
@media (prefers-reduced-motion: reduce) {
  .spinner { animation: none; transition: none; }
}
```
在减少动态效果的环境中，转圈消失后还要能读到“正在查询”。取消时再让旧请求返回一次，确认它不会把已取消的状态改回加载中。

### 本课大实战

#### 纯 CSS 模态框（无 JS）

利用 `:target` 伪类：

点 `<a href="#modal">` 改 URL hash，让 `id="modal"` 命中 `.modal:target` 显示弹窗；关闭链接 `href="#"` 清掉 hash 使弹窗隐藏。纯 CSS 方案省事但有两个短板：不支持 Esc 关闭；`href="#"` 会把页面滚动位置跳回顶部。想避免跳顶可指向不破坏布局的锚点，或直接上原生 `<dialog>`。

```html
<a href="#modal">打开</a>
<div id="modal" class="modal">
  <div class="modal-content">
    <a href="#" class="close">×</a>
    <h2>这是模态框</h2>
  </div>
</div>

<style>
.modal {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,.5);
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  pointer-events: none;
  transition: opacity .3s;
}
.modal:target {
  opacity: 1;
  pointer-events: auto;
}
.modal-content {
  background: white;
  padding: 32px;
  border-radius: 12px;
  position: relative;
  transform: scale(.8);
  transition: transform .3s;
}
.modal:target .modal-content { transform: scale(1); }
.close {
  position: absolute;
  top: 8px; right: 16px;
  font-size: 24px;
  text-decoration: none;
  color: #666;
}
</style>
```

#### Apple 风格按钮

微渐变 `linear-gradient(180deg, ...)` 从上到下浅蓝到深蓝模拟光照立体感；`border-radius: 980px` 故意写得远超按钮半高，浏览器会钳到半高上限，于是四角成标准胶囊形。若加 hover 动效，按下 `:active` 可配 `scale(0.97)` 做回弹反馈；优先过渡 `transform`/`opacity`，少让大面积阴影每帧剧变。

```html
<button class="apple-btn">购买 →</button>

<style>
.apple-btn {
  padding: 14px 32px;
  background: linear-gradient(180deg, #007aff, #0051d5);
  color: white;
  border: 0;
  border-radius: 980px;       /* 大圆角变胶囊 */
  font-size: 17px;
  font-weight: 500;
  cursor: pointer;
  box-shadow: 0 4px 16px rgba(0, 122, 255, 0.4);
  transition: transform .25s, box-shadow .25s;  /* 显式列出变化的属性，不用 all */
}
.apple-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(0, 122, 255, 0.5);
}
.apple-btn:active {
  transform: translateY(0);
  box-shadow: 0 2px 8px rgba(0, 122, 255, 0.4);
}
</style>
```

#### 滚动驱动动画（@scroll-timeline）

`animation-timeline: view()` 把动画进度从时间改成元素在视口里的滚动位置；`animation-range: entry 0% cover 30%` 限定只在刚进入视口到覆盖 30% 这段区间播放。因为是进度驱动，往回滚动画会反向回退，不需要 JS 监听 scroll。工程上建议套 `@supports (animation-timeline: view())` 做老浏览器降级，并给 `prefers-reduced-motion` 关掉位移。

```css
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(40px); }
  to   { opacity: 1; transform: translateY(0); }
}
.section {
  animation: fadeIn linear;
  animation-timeline: view();      /* 元素进入视口时触发 */
  animation-range: entry 0% cover 30%;
}
```

无需 JS、无需 IntersectionObserver，浏览器原生支持滚动动画。

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 滤镜 filter（用到再查）</summary>

**基础滤镜**


```css
filter: blur(5px);              /* 模糊 */
filter: brightness(1.2);         /* 亮度 */
filter: contrast(1.5);           /* 对比 */
filter: grayscale(100%);         /* 灰度 */
filter: hue-rotate(90deg);       /* 色相 */
filter: drop-shadow(0 4px 8px #0008);

/* 组合 */
filter: blur(2px) brightness(0.8);
```


**backdrop-filter（毛玻璃）**


```css
.glass {
  background: rgba(255, 255, 255, 0.3);
  backdrop-filter: blur(20px);    /* 给元素**后面**的内容模糊 */
  border: 1px solid rgba(255,255,255,0.4);
  border-radius: 16px;
}
```

iOS 风格毛玻璃效果一行搞定。

</details>

<details>
<summary>速查 · 渐变（用到再查）</summary>

```css
/* 线性 */
background: linear-gradient(135deg, #ff6b6b, #4ecdc4);

/* 径向 */
background: radial-gradient(circle at center, yellow, red);

/* 锥形 */
background: conic-gradient(red, yellow, green, blue, red);

/* 多色 + 位置 */
background: linear-gradient(to right, red 0%, yellow 50%, green 100%);
```

可视化生成：https://cssgradient.io

</details>

<details>
<summary>速查 · 阴影（用到再查）</summary>

**box-shadow**


```css
/* x偏移  y偏移  模糊  扩散  颜色 */
box-shadow: 0 4px 8px 0 rgba(0,0,0,0.1);

/* 多层叠加更立体 */
box-shadow:
  0 1px 2px rgba(0,0,0,.05),
  0 4px 8px rgba(0,0,0,.08),
  0 16px 32px rgba(0,0,0,.12);

/* 内阴影 */
box-shadow: inset 0 2px 4px rgba(0,0,0,.2);
```


**text-shadow**


```css
text-shadow:
  0 1px 0 #ccc,
  0 2px 0 #c9c9c9,
  0 5px 10px rgba(0,0,0,.3);
```

</details>

<details>
<summary>速查 · 其他黑科技（用到再查）</summary>

**clip-path 剪切**


```css
.triangle { clip-path: polygon(50% 0, 100% 100%, 0 100%); }
.circle   { clip-path: circle(50%); }
.diamond  { clip-path: polygon(50% 0, 100% 50%, 50% 100%, 0 50%); }
```

可视化：https://bennettfeely.com/clippy


**mix-blend-mode**


```css
.text-overlay {
  mix-blend-mode: difference;  /* 像 PS 的"差值"图层 */
  color: white;
}
```


**scroll-snap**


```css
.container {
  scroll-snap-type: x mandatory;
  overflow-x: auto;
  display: flex;
}
.slide {
  scroll-snap-align: center;
  flex: 0 0 100%;
}
```

像滑屏 App 一样按页吸附。

</details>

<details>
<summary>速查 · 本课常见错误（用到再查）</summary>

| 现象 | 原因 | 解决 |
|------|------|------|
| 动画卡顿 | 用了 left/top/width 触发 layout | 改用 transform/opacity |
| transition 不生效 | 起点没值（如 display:none → block） | 用 opacity + visibility 替代 |
| transform 不生效 | 用在 inline 元素 | 改为 inline-block 或 block |
| 暗黑模式闪一下白屏 | JS 后才设置 | 头部内联脚本读 localStorage |
| backdrop-filter 没效果 | 父元素背景不透明 | 设半透明背景或祖先无 overflow |
| 动画结束后回弹 | 默认 animation-fill-mode: none | 加 `forwards` |

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 学习目标：让网页"会动"。掌握主题切换、过渡、关键帧动画、滚动驱动动画。

**资源**

- 动画灵感：https://animista.net
- 缓动可视化：https://easings.net
- clip-path 工具：https://bennettfeely.com/clippy
- CSS-Tricks：https://css-tricks.com
- 渐变生成：https://cssgradient.io

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 为什么 transform 动画更流畅**

要实现一个滑入动画，为什么优先用 transform: translateX 而不是 left？

**自测 2 · transition 和 animation 的分工**

一个需要循环呼吸效果的按钮，用 transition 还是 animation？为什么？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 为什么 transform 动画更流畅**

- 直觉：改 left、top、width 触发布局（重排）再重绘；transform 和 opacity 通常只需合成，开销小。
- 卡点：动画里改布局属性；滥用 will-change 占用显存。

**2. transition 和 animation 的分工**

- 直觉：transition 是状态 A 到 B 的补间，需要属性变化触发；animation 用 keyframes 定义多阶段，可循环、可自动播放。
- 卡点：display 不能过渡；transition 需要明确起止值；animation-fill-mode 控制结束后状态。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- CSS 变量（自定义属性）支持主题切换与设计 token；层叠上下文由 `position + z-index`、`transform`、`opacity`、`filter` 等创建，弹窗被遮挡常是层叠上下文问题而不是 `z-index` 不够大。
- 动画性能：`transform`/`opacity` 只触发合成，`width/height/top/left` 触发重排重绘；使用 `@media (prefers-reduced-motion: reduce)` 尊重用户减少动画偏好。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**周末 Checklist**

- [ ] 用 CSS 变量替换写死的颜色
- [ ] 实现暗黑模式 + 平滑过渡
- [ ] 用 :has() 写过 1 次父选择器
- [ ] 写过 @keyframes 动画
- [ ] 知道 transform 比 left/top 性能好
- [ ] 实现过纯 CSS 模态框/手风琴
- [ ] 知道毛玻璃怎么写

</details>

## 本课验收

给加载状态加过渡，在减少动态效果时关闭动画。用户取消后即使动画未完成也必须立即停止显示加载中。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

在 `@media (prefers-reduced-motion: reduce)` 下给加载元素设置 `animation: none; transition: none`。开关各试一次，取消后应同样可以立即重新提问。

</details>

---

原作者 Karovia · [W03-CSS进阶与动画](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W03-CSS%E8%BF%9B%E9%98%B6%E4%B8%8E%E5%8A%A8%E7%94%BB.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./38-TypeScript与接口校验.md)　·　[主线目录](./index.md)　·　[下一课 · 40 Tailwind与渲染原理 →](./40-Tailwind与渲染原理.md)
