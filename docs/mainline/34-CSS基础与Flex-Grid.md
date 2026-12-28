# 34 CSS基础与Flex-Grid

> JavaScript 与浏览器　·　主课　·　本课焦点：让长引用在窄屏可读　·　含验收约 3 小时

## 引子 · 两栏宽度加起来刚好，长工单号为什么还能撑出滚动条？

先把答案换成几个短词，再粘贴一整串没有空格的编号。只改内容就能重现，说明要检查内容允许缩到多窄。

**学到什么程度**　能从开发者工具算出溢出的原因。布局算法的完整规范可以后读。

**本课主线**　CSS 干的事只有两步：先用选择器决定“这条规则管哪些盒子”，再给这些盒子的尺寸、位置和排列赋值。盒模型定义一个盒子由哪几层组成，Flex 和 Grid 定义一盒盒子的内部怎么分配空间。把选择器、盒模型、布局三段当成“选人 → 量人 → 排座位”的过程就不乱了。

## 第 1 步 · 先查一个输入框的宽度

在上一课的 HTML 顶部放入 `<style>form { width: 320px } input { box-sizing: content-box; width: 100%; padding: 0 16px; border: 1px solid }</style>`。前一条规则选中表单，后一条选中输入框。表单内容区宽 320 像素，输入框内容宽度为 100%，左右内边距各 16，边框各 1。先预测最外侧会停在 320 还是 354。

### 盒模型

每个元素都是一个**盒子**，由内到外四层：

```
┌──────────── margin ────────────┐
│ ┌───────── border ──────────┐  │
│ │ ┌────── padding ──────┐   │  │
│ │ │     content         │   │  │
│ │ │  (width × height)   │   │  │
│ │ └────────────────────┘    │  │
│ └─────────────────────────┘   │
└────────────────────────────────┘
```

```css
.box {
  width: 200px;
  padding: 20px;     /* 内边距 */
  border: 2px solid; /* 边框 */
  margin: 10px;      /* 外边距 */
}
```

#### 致命陷阱：默认 box-sizing

默认 `content-box`：`width=200px` 是**内容**宽度，加上 padding+border 实际占 244px。

**全局修复（每个项目第一行）**：

```css
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}
```

`border-box` 让 `width` 包含 padding 和 border，所见即所得。

### 机制串讲 · CSS 的两步：先决定哪条规则赢，再决定盒子怎么摆

觉得 CSS 玄学的人，往往只记样式表里的属性名，没看到浏览器在后台做的两步计算。第一步是样式计算（cascade）：一个 `<a>` 标签可能同时被 5 条选择器命中，浏览器按来源与重要性、选择器优先级、书写顺序排个序，再从父元素继承可继承属性（如 color、font-family），算出这个元素每个 CSS 属性的唯一最终值。所以优先级不是“越写越复杂”，而是仲裁冲突的规则——能用类选择器就用类选择器，尽量不用 id 和 `!important` 把优先级推死，否则后面覆盖只能不断加码。

第二步是布局（layout）：算完属性后，每个元素都生成一个盒子，内容被 margin、border、padding 一层层包住；`box-sizing: border-box` 让 width 指“边框外到边框外”，否则 width 只指内容宽度，加 padding 后实际占地变大。相邻上下 margin 会合并（取较大值而不是相加），这是浏览器减少空白缝隙的设计；Flex、Grid、定位只是决定“这一堆盒子在父容器里放在哪”的不同规则——先认清单个盒子的尺寸，再看容器怎么排它们，CSS 就有了秩序。

### 颜色与单位

<details>
<summary>速查手册：颜色表示法 · 用到再查，不必背</summary>

**3.1 颜色表示法**


```css
color: red;                  /* 关键字 */
color: #ff0000;              /* 十六进制 */
color: #f00;                 /* 缩写 */
color: rgb(255, 0, 0);       /* RGB */
color: rgba(255, 0, 0, 0.5); /* 带透明度 */
color: hsl(0, 100%, 50%);    /* 色相-饱和-亮度 */
color: oklch(0.7 0.2 30);    /* 现代颜色（感知均匀） */
```

| 何时用 |  |
|--------|--|
| `#hex` | 设计稿给的颜色 |
| `rgba` | 需要透明度 |
| `hsl` | 调"同色不同亮"很方便 |
| `oklch` | 2025+ 推荐，颜色过渡更自然 |

</details>

#### 单位

| 单位 | 含义 | 何时用 |
|------|------|--------|
| `px` | 像素（绝对） | 边框、阴影 |
| `em` | 相对父元素 font-size | 内边距 |
| `rem` | 相对根（html）font-size | **首选**字号、间距 |
| `%` | 相对父元素 | 宽度 |
| `vw` / `vh` | 视口宽/高 1% | 全屏布局 |
| `dvh` | 动态视口高（解决手机地址栏） | 全屏 hero |
| `ch` | 一个 "0" 字符宽 | 文章宽度（约 65ch 最佳阅读） |

四个单位参照物不同：`rem` 只看根元素 html 字号（根 16px 时 `2rem` 恒为 32px，不像 `em` 多层嵌套层层放大）；`ch` 以数字 `0` 宽度为单位，`65ch` 限制每行约 65 字符的舒适行长；`100dvh` 是动态视口高度，手机地址栏收起弹出时实时变化，不像 `100vh` 容易把底部内容藏到地址栏底下。用户浏览器调大默认字号时 rem 能整体跟随。

```css
html { font-size: 16px; }
.title { font-size: 2rem; }   /* = 32px */
.body  { max-width: 65ch; }    /* ~65 个字符宽 */
.hero  { height: 100dvh; }     /* 占满屏幕 */
```

### 显示模式

| display | 特性 | 示例 |
|---------|------|------|
| `block` | 独占一行，可设宽高 | div / p / h1 |
| `inline` | 跟文字同行，**不可设宽高** | span / a |
| `inline-block` | 同行 + 可设宽高 | 按钮、图标 |
| `none` | 完全消失（不占空间） | 隐藏 |
| `flex` / `grid` | 现代布局 | 见下文 |

`<span>` 默认 `inline`：设 `width`/`height` 会被直接忽略，上下 margin 也不撑开行距；改 `display: block` 后独占一行、宽高生效。`img { display: block }` 专治图片底部莫名多出的几像素空隙：img 默认按文本基线对齐，基线下方要留给 g、y 这类字母的下降空间；改成块级脱离基线对齐，那点空隙自然消失。

```css
span { display: block; }   /* 让 span 像 div 一样独占行 */
img  { display: block; }   /* 去除图片底部莫名空隙 */
```

### 原理推演 · 给输入框设置百分之百宽度，为何还多出三十四像素？

父元素内容区宽 320px，输入框显式使用 content-box，宽度 100%，左右内边距各 16px，边框各 1px。外框实际宽 `320 + 32 + 2 = 354px`。换成 border-box 后外框才是 320px，内容剩 286px。若仍发生横向滚动，再检查外边距和长文本的最小宽度。

<details>
<summary>按需展开 · CSS 是什么？</summary>

**1.1 一个比喻**


HTML 给你"素颜的人"，CSS 是化妆师。
HTML 给你"毛坯房"，CSS 是装修队。

```
素颜：<h1>张三</h1>
化妆：h1 { color: red; font-size: 32px; }
       ↓
   ╔═══════╗
   ║ 张三  ║   <- 大、红、加粗
   ╚═══════╝
```


**1.2 三种引入方式**


```html
<!-- 1. 行内（不推荐，难维护） -->
<h1 style="color: red;">标题</h1>

<!-- 2. 内部 -->
<style>
  h1 { color: red; }
</style>

<!-- 3. 外部 ✅ 推荐 -->
<link rel="stylesheet" href="style.css">
```

> 永远用**外部 css 文件**：缓存可复用、关注点分离、团队协作友好。

</details>

## 第 2 步 · 一行能放下，为什么放到两栏又溢出了

在 640 像素的容器里放宽 160 的侧栏和 16 的间距。主栏理论上剩 464。把普通句子换成长编号，观察哪一项的最小尺寸挡住了收缩。

### Flexbox 完全指南

> 一维布局神器（横或纵）。**写法**：父元素加 `display: flex`。

#### 容器属性

6 个属性全写父容器。先盯主轴：默认 `row` 主轴水平，`justify-content` 管水平、`align-items` 管竖直；一旦改成 `column` 主轴变竖直，两者方向立刻互换，这是新手最易混的点。`flex-wrap` 默认 `nowrap` 再窄也硬挤一行（溢出元凶），改 `wrap` 才换行。子项间距用 `gap: 16px` 比逐个写 margin 干净，不会在首尾多出外边距。

```css
.container {
  display: flex;
  flex-direction: row;       /* row(默认) | column | row-reverse */
  flex-wrap: wrap;           /* nowrap(默认) | wrap */
  justify-content: center;   /* 主轴对齐 */
  align-items: center;       /* 交叉轴对齐 */
  gap: 16px;                 /* 项目间距 */
}
```

#### justify-content（主轴）视图

前提：主轴有富余空间（`·` 是空位），项目本身大小不变。前三个管“整组靠哪”：`flex-start` 空白全留右、`center` 两边平分、`flex-end` 空白留左。后三个管“空隙怎么分”：对比图里 `·` 数量最直观——`space-between` 首尾贴边中间等距；`space-around` 每个项目左右各分半份，所以最外侧空隙只有中间间隔的一半；`space-evenly` 则首尾和中间完全相等。

```
flex-start  : [A][B][C]·····
center      : ····[A][B][C]····
flex-end    : ·····[A][B][C]
space-between: [A]···[B]···[C]
space-around : ·[A]··[B]··[C]·
space-evenly : ··[A]··[B]··[C]··
```

#### align-items（交叉轴）

这组图对齐的是**交叉轴**（默认主轴水平时即竖直方向），和 `justify-content` 垂直。`stretch` 是默认：前提是子项自己没显式设高度，会被拉到行内最高项一样高。`flex-start`/`center`/`flex-end` 保留子项原高度，只做顶端、中线或底端对齐。想单独让某一个项目特殊对齐，在它自己身上写 `align-self` 覆盖容器设置。

```
stretch (默认):       flex-start:        center:         flex-end:
┌──┐┌──┐┌──┐         ┌──┐┌──┐┌──┐       ····           ····
│  ││  ││  │ 拉满高    │AA││BB││CC│      [A][B][C]      ····
│  ││  ││  │         └──┘└──┘└──┘       ····          [A][B][C]
└──┘└──┘└──┘
```

#### 项目属性

`flex` 三个值依次是 grow（分剩余空间比例）、shrink（收缩比例）、basis（初始尺寸）。`flex: 1` 即 `1 1 0%`：起点先当 0 再平分剩余空间，所以各 `flex:1` 项严格等宽、不受文字长短影响；`flex: auto`（`1 1 auto`）以内容宽度为起点再加分，内容多的最终更宽。`order` 只改视觉顺序不改 DOM 顺序（读屏和 Tab 顺序仍按 HTML 原顺序）。

```css
.item {
  flex-grow: 1;     /* 剩余空间分配比例（0=不分） */
  flex-shrink: 1;   /* 空间不够时收缩比例 */
  flex-basis: auto; /* 初始大小 */
  flex: 1;          /* 缩写：1 1 0 = 自动平分剩余空间 */
  align-self: end;  /* 单独覆盖 align-items */
  order: 2;         /* 重新排序，数字越小越靠前 */
}
```

#### 万能居中（一行解决）

万能居中三件套逻辑：`display: flex` 后默认主轴水平，`justify-content: center` 水平居中，`align-items: center` 沿交叉轴竖直居中，两轴同时居中即到位，且不需要像绝对定位负 margin 那样预先知道子元素宽高。注意若容器里有多个子项，它们会横向挨在一起作为一个整体居中；`height: 100vh` 给足高度才能看到竖直居中的效果。

```css
.center {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
}
```

#### 动手任务 1：导航栏

让 logo 在左，菜单在右，所有项垂直居中。

```html
<nav class="nav">
  <div class="logo">MySite</div>
  <ul class="menu">
    <li>首页</li><li>博客</li><li>关于</li>
  </ul>
</nav>
```

<details>
<summary>答案</summary>

```css
.nav {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px;
}
.menu {
  display: flex;
  gap: 24px;
  list-style: none;
}
```
</details>

### Grid 完全指南

> 二维布局神器（横+纵同时）。

#### 基础

`fr` 分的是**剩余空间**不是总宽度：`200px 1fr 100px` 先从总宽扣掉 200+100 固定列，再扣两条 `gap: 16px`（共 32px），剩下的才按 fr 分——中间独占 `1fr` 拿全部剩余；若写 `1fr 1fr` 两列是平分剩余，而不是各占容器 50%。行模板里中间行写 `auto` 表示该行高度由内容自动撑开。Grid 管二维布局，与管单行的 Flex 互补。

```css
.grid {
  display: grid;
  grid-template-columns: 200px 1fr 100px;   /* 三列：固定/弹性/固定 */
  grid-template-rows: 80px auto 60px;       /* 三行 */
  gap: 16px;
}
```

```
┌──────┬───────────────┬──────┐
│ 200px│      1fr      │ 100px│  80px
├──────┼───────────────┼──────┤
│      │               │      │  auto
├──────┼───────────────┼──────┤
│      │               │      │  60px
└──────┴───────────────┴──────┘
```

`fr` = fraction，**剩余空间的份数**。

#### 区域命名（最直观）

`grid-template-areas` 用字符串直接画布局图，两个硬约束不满足就整条失效：一是列数要和 `grid-template-columns` 一致——2 列则每行引号内必须恰好 2 个名字；二是同名格子合并出的区域**必须是矩形**，写 L 形拐角直接报错式忽略。子元素用 `grid-area: header` 按名入格；想留空白的格子位置写英文句点 `.`。

```css
.layout {
  display: grid;
  grid-template-columns: 200px 1fr;
  grid-template-rows: 60px 1fr 40px;
  grid-template-areas:
    "header header"
    "side   main"
    "footer footer";
}
.header { grid-area: header; }
.side   { grid-area: side; }
.main   { grid-area: main; }
.footer { grid-area: footer; }
```

直接画图！⭐⭐⭐⭐⭐

#### 自适应卡片网格（神技）

从里往外读：`minmax(240px, 1fr)` 定每列最小 240px、最大分剩余空间；`auto-fit` 让浏览器按容器宽度自动算一行能塞几个 240px 以上的列，不写媒体查询就自适应。和 `auto-fill` 的差别在卡片少时最明显：只有 1 张卡却能放 3 列时，`auto-fit` 收起空轨道让这张卡拉满整行，`auto-fill` 保留空轨道让卡只占 1/3。容器比 240px 还窄时最小值可能顶出横向滚动。

```css
.cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 16px;
}
```

效果：每张卡至少 240px，能放几张就放几张，剩余平分。**不写媒体查询自动响应式！**

| 函数 | 作用 |
|------|------|
| `repeat(3, 1fr)` | 重复 3 次 |
| `repeat(auto-fit, ...)` | 能塞几个塞几个，剩余空间填满 |
| `repeat(auto-fill, ...)` | 同上但留空槽位 |
| `minmax(200px, 1fr)` | 最小 200，最大 1fr |

#### 项目跨多格

`grid-column: 1 / 3` 两边是**网格线编号**不是格号：3 列的线号从左到右是 1、2、3、4，线 1 到线 3 之间夹着第 1、2 列**共 2 列宽**——原注释“占 1-3 列”极易误导！真跨 3 列写 `1 / 4` 或更直观的 `grid-column: span 3`（正如下面 `grid-row: span 2` 用 span 不用数线号）。跨格后周边格子默认会被挤到后面。

```css
.featured {
  grid-column: 1 / 3;       /* 占 1-3 列 */
  grid-row: span 2;          /* 跨 2 行 */
}
```

#### place-items 速写

`place-items` 同时设 `align-items`（竖直）和 `justify-items`（水平），`place-items: center` 让每个子项在**自己那个网格单元格内部**居中——比 Flex 居中少写一个属性。别和 `place-content` 混：前者管“每格里的内容物怎么站”，后者管“整个网格轨道群在容器里怎么摆”。容器要有 `height: 100vh` 这类高度才看得出竖直居中。

```css
.center {
  display: grid;
  place-items: center;     /* 一句话居中 */
  height: 100vh;
}
```

### 机制串讲 · Flex 是一维分空间，Grid 是二维画轨道

Flex 和 Grid 的属性表很多，分清一维和二维马上就能选对工具。Flex 容器只关心一条主轴：一行或一列元素在主轴方向怎么分配剩余空间（grow/shrink）和怎么对齐，交叉轴方向再做对齐；所以导航栏、按钮行、卡片内部“左图标右文字”用 Flex 最自然。`flex: 1` 这类简写背后就是 grow、shrink、basis 三个参数——理解“先按 basis 放基础尺寸，剩余空间按比例分或不够按 shrink 缩”，`flex-shrink: 0` 为什么能防止图标被挤扁就清楚了。

Grid 反过来先画轨道线：容器先定义几行几列、每条轨道多宽（`1fr` 表示扣除固定尺寸后的剩余空间占比），项目再往轨道里放，需要跨格就用 grid-column/grid-area 指定跨度。所以整体页面骨架（侧栏加主区加顶栏）用 Grid 一目了然，卡片内部元素对齐用 Flex 很顺手——两者经常嵌套使用，而不是二选一。响应式只是给不同屏幕宽度下的同一套盒子规则换参数（媒体查询在窄屏改 flex-direction 或 grid-template-columns），先把移动小屏的默认样式写好，再往大屏加规则，代码量最少。

### 案例推演 · 先预测结果，再看演示

在网格里试 `grid-template-columns: minmax(0, 1fr) 16rem`，让正文轨道可以收缩。接着给内容加 `overflow-wrap: anywhere`，允许长编号换行。只做前一步，格子小了，字仍可能溢出。

## 第 3 步 · 允许缩窄之后，文字该往哪里去

```css
.answer { display: grid; grid-template-columns: minmax(0, 1fr) 10rem; gap: 1rem; }
.answer > article { overflow-wrap: anywhere; }
@media (max-width: 32rem) { .answer { grid-template-columns: 1fr; } }
```
把样式写进 `<style>` 标签内，下面加 `<div class="answer"><article>这里放一串连续的长编号</article><aside>来源</aside></div>`。将正文换成 80 个连续的 A。先移除换行规则，再移除媒体查询，对照“内容越界”和“栏数不合适”两类问题。

### 媒体查询 @media

#### 移动优先（推荐）

**先写小屏，再用 min-width 加桌面样式**：

```css
/* 默认：移动端 */
.container { padding: 16px; }

/* 平板及以上 */
@media (min-width: 768px) {
  .container { padding: 32px; }
}

/* 桌面 */
@media (min-width: 1024px) {
  .container { padding: 48px; max-width: 1200px; margin: 0 auto; }
}
```

<details>
<summary>速查手册：常用断点 · 用到再查，不必背</summary>

**9.2 常用断点**


| 断点 | 设备 |
|------|------|
| 640px | sm 大手机 |
| 768px | md 平板 |
| 1024px | lg 笔记本 |
| 1280px | xl 桌面 |

</details>

### 定位 position

| 值 | 行为 |
|----|------|
| `static` | 默认，不偏移 |
| `relative` | 相对**自己原位置**偏移 |
| `absolute` | 相对**最近的 relative 父元素** |
| `fixed` | 相对**视口**（固定在屏幕） |
| `sticky` | 滚动到边界变 fixed |

```
relative: 占原位置 + 偏移
┌────────┐
│ A原位  │ ← 仍占空间
└────────┘
   └──→ A 偏移到这里（透明占位仍在）

absolute: 脱离文档流
┌────────┐
│ B 飘走  │ ← 不再占空间，其他元素挤上来
└────────┘
```

```css
.modal {
  position: fixed;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);  /* 真正居中 */
}

.sticky-header {
  position: sticky;
  top: 0;     /* 滚到顶端就吸附 */
}
```

#### z-index

数字越大越靠上，但**只对 position 不为 static 的元素生效**。

```
z-index: 10  ← 顶层（modal）
z-index: 5   ← 中层（dropdown）
z-index: 1   ← 底层（header）
```

> 🐛 坑：父元素 z-index=1 时，子元素 z-index=999 也飞不出父元素的"层"。叫**层叠上下文**。

<details>
<summary>按需展开 · 本课大实战</summary>

**10.1 复刻 GitHub 主页（简化版）**


```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>GitHub Clone</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, sans-serif; color: #1f2328; }

  .header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 32px;
    background: #24292f;
    color: white;
  }
  .header nav ul {
    display: flex;
    gap: 16px;
    list-style: none;
  }
  .header a { color: white; text-decoration: none; }

  .hero {
    text-align: center;
    padding: 80px 16px;
    background: linear-gradient(135deg, #0d1117, #1f6feb);
    color: white;
  }
  .hero h1 { font-size: clamp(32px, 6vw, 64px); }
  .hero p  { margin-top: 16px; font-size: 20px; opacity: 0.9; }
  .hero button {
    margin-top: 24px;
    padding: 12px 24px;
    background: #2da44e;
    color: white;
    border: 0;
    border-radius: 6px;
    font-size: 16px;
    cursor: pointer;
  }

  .features {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: 24px;
    padding: 64px 32px;
    max-width: 1200px;
    margin: 0 auto;
  }
  .card {
    padding: 24px;
    border: 1px solid #d0d7de;
    border-radius: 8px;
  }
  .card h3 { margin-bottom: 12px; }
</style>
</head>
<body>

<header class="header">
  <strong>GitHub</strong>
  <nav>
    <ul>
      <li><a href="#">Features</a></li>
      <li><a href="#">Pricing</a></li>
      <li><a href="#">Sign in</a></li>
    </ul>
  </nav>
</header>

<section class="hero">
  <h1>Built for developers</h1>
  <p>Where the world builds software</p>
  <button>Sign up for free</button>
</section>

<section class="features">
  <article class="card">
    <h3>Repositories</h3>
    <p>Host your code with version control.</p>
  </article>
  <article class="card">
    <h3>Issues</h3>
    <p>Track bugs and feature requests.</p>
  </article>
  <article class="card">
    <h3>Actions</h3>
    <p>Automate your workflow with CI/CD.</p>
  </article>
</section>

</body>
</html>
```

保存为 `github.html` 双击打开看效果。


**10.2 Frontend Mentor**


去 [frontendmentor.io](https://www.frontendmentor.io) 注册，做 2 个 newbie 项目（免费）：
- QR code component
- Order summary card

</details>

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 选择器全集（用到再查）</summary>

**2.1 基础选择器**


```css
/* 标签 */         h1     { color: red; }
/* 类 */           .box   { color: red; }
/* ID */           #app   { color: red; }   /* 一页只用一次 */
/* 属性 */         input[type="email"] { border: 1px solid blue; }
/* 通用 */         *      { box-sizing: border-box; }
```


**2.2 组合选择器**


```css
.parent .child     /* 后代（任意层级） */
.parent > .child   /* 直接子元素 */
h1 + p             /* h1 后紧跟的 p（兄弟） */
h1 ~ p             /* h1 之后的所有 p */
```


**2.3 伪类（状态）**


```css
a:hover            /* 鼠标悬停 */
input:focus        /* 输入框聚焦 */
button:active      /* 按下瞬间 */
li:nth-child(odd)  /* 奇数行 */
li:first-child
li:last-child
input:checked      /* 勾选状态 */
input:disabled
```


**2.4 伪元素（虚构内容）**


```css
p::first-letter { font-size: 2em; }     /* 段首字母 */
p::first-line   { font-weight: bold; }  /* 段首行 */
.btn::before    { content: "▶ "; }      /* 在元素前插入内容 */
.btn::after     { content: " ←"; }
::selection     { background: yellow; } /* 选中时高亮 */
```


**2.5 现代选择器（必学）**


```css
/* :has() — 如果包含什么 */
.card:has(img) { padding: 0; }

/* :is() — 简写多个选择器 */
:is(h1, h2, h3) { font-family: serif; }

/* :where() — 像 :is() 但优先级为 0 */
:where(h1, h2) { margin: 0; }

/* :not() — 排除 */
li:not(.active) { color: gray; }
```


**2.6 优先级（specificity）计算**


公式：`(行内, ID, 类/属性/伪类, 标签/伪元素)` 比大小，越左权重越高。

| 选择器 | 优先级 |
|--------|--------|
| `h1` | 0,0,0,1 |
| `.btn` | 0,0,1,0 |
| `#app` | 0,1,0,0 |
| `style="..."` | 1,0,0,0 |
| `!important` | 直接核武器（避免使用） |

```css
.btn { color: red; }       /* 0,0,1,0 */
button.btn { color: blue; } /* 0,0,1,1 ← 赢 */
```


**2.7 继承与级联**


**继承**：`color`/`font-*`/`line-height` 等会从父元素传给子元素，但 `border`/`margin` 不会。

**级联**：同优先级时，**后写的覆盖先写的**。

</details>

<details>
<summary>速查 · 本课常见错误（用到再查）</summary>

| 现象 | 原因 | 解决 |
|------|------|------|
| 整个页面白屏 | CSS 文件路径错 | 检查 `<link href>` |
| 居中失败 | 父元素没设高度 | 父元素 `height: 100vh` |
| 宽度溢出 | 没用 border-box | 全局 `* { box-sizing: border-box; }` |
| margin 重叠 | 相邻元素 margin 取最大值 | 改用 padding 或 gap |
| z-index 不生效 | 没设 position | 加 `position: relative` |
| 图片下面有空白 | img 默认 inline | `img { display: block; }` |
| flex 子项不收缩 | flex-shrink 默认 1 但内容太长 | `min-width: 0` |

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 学习目标：能不查文档写出居中、两栏、三栏、卡片网格等任意布局。

**资源**

- MDN CSS：https://developer.mozilla.org/zh-CN/docs/Web/CSS
- Flexbox 游戏：https://flexboxfroggy.com
- Grid 游戏：https://cssgridgarden.com
- 小抄：https://css-tricks.com/snippets/css/a-guide-to-flexbox/
- 配色：https://coolors.co
- Frontend Mentor：https://www.frontendmentor.io

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 层叠和优先级怎么算**

比较 `.nav a`、`#nav a`、`a:hover` 的优先级，说明为什么。

**自测 2 · 盒模型和 margin 塌陷**

`box-sizing: border-box` 下 width 100px、padding 10px 的实际内容宽度是多少？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 层叠和优先级怎么算**

- 直觉：先看来源与重要性，再比选择器优先级（内联 > id > class/属性/伪类 > 元素），相同优先级后写的胜；继承来的样式优先级最低。
- 卡点：用 !important 掩盖结构问题；误以为继承样式能覆盖直接样式。

**2. 盒模型和 margin 塌陷**

- 直觉：content-box 的 width 不含 padding 和 border，border-box 包含；相邻块级元素的上下 margin 会合并取较大值。
- 卡点：没设 box-sizing 导致宽度溢出；父子 margin 塌陷；BFC 可以阻止。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 盒模型 `box-sizing: border-box` 让宽高包含 padding/border，避免布局计算失控；常规流、浮动、定位、Flex、Grid 各有适用场景，优先 Flex/Grid 而不是绝对定位堆页面。
- Flex 是**一维**布局（主轴 `justify-content` + 交叉轴 `align-items`，子项 `flex-grow/shrink/basis`），Grid 是**二维**布局（`grid-template-columns/rows` + `fr` 单位 + `gap`）；响应式用相对单位与媒体查询/容器查询。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**周末 Checklist**

- [ ] 能背出选择器优先级公式
- [ ] 项目第一行写 `* { box-sizing: border-box; }`
- [ ] 知道 px / em / rem / vw 区别
- [ ] 不再用 `float` 布局
- [ ] 一行代码用 flex 居中
- [ ] 一行代码用 grid 写自适应卡片
- [ ] 写了至少 1 个完整页面

</details>

## 本课验收

把提问、答案与来源区排成两栏，窄屏改为单栏。放入一条没有空格的长编号，在 360 像素宽度检查是否能完整阅读。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

窄屏改为 `grid-template-columns: minmax(0, 1fr)`。在 360px 宽度检查正文、来源都可读，编号能完整复制。用裁剪隐藏尾部虽然看不到滚动条，却丢了信息。

</details>

---

原作者 Karovia · [W02-CSS基础与Flex-Grid](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W02-CSS%E5%9F%BA%E7%A1%80%E4%B8%8EFlex-Grid.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./33-HTML5与可访问性.md)　·　[主线目录](./index.md)　·　[下一课 · 35 DOM与事件 →](./35-DOM与事件.md)
