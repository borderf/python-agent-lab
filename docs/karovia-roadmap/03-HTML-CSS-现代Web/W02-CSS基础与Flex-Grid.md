# W02 · CSS 基础与 Flex/Grid

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 让搜索框占满按钮旁边的空间

在上一页标题后加一个 `<style>` 元素，把下面的 CSS 放进去。

```css
form { display: flex; gap: 8px; align-items: center; }
input { flex: 1 1 0; min-width: 0; padding: 8px; }
button { flex: none; }
```

容器宽 360 像素，假设标签和按钮的外宽分别为 64 和 60，两处间隔共 16，输入框的外宽就还有 220 像素。`flex` 让浏览器沿主轴分配空间。输入框可以伸缩，按钮保留自身尺寸。`min-width: 0` 允许输入框缩到内容默认宽度以下。

**盒子到底多宽？** 默认 `width` 表示内容宽，内边距和边框另算。改用 `box-sizing: border-box`，指定的宽度就包含内边距和边框。

若下面有多行结果，每行的日期都要对齐，用网格给整组结果设置 `display: grid; grid-template-columns: 1fr auto`，标题分剩余空间，日期按内容定宽。

**试一试**　给每一行单独设置 Flex，为什么中间的列仍可能错开？

<details class="course-answer">
<summary>核对思路</summary>

每一行都独立分配空间。把需要对齐的单元格放进同一个 Grid，才能共享同一组列宽。

</details>

**独立练习**　将两个间隔都加宽 4 像素。总宽不变时，输入框应少 8 像素。用浏览器布局面板核对外宽。
<!-- /course-reading -->

<details class="course-reference">
<summary>展开本章详解、原理与练习</summary>

[两条样式谁生效](#原理深挖-1--两条样式谁生效) · [宽度写了 100 为什么占了 124 像素](#原理深挖-2--宽度写了-100-为什么占了-124-像素) · [图片下面为什么常有一条缝](#原理深挖-3--图片下面为什么常有一条缝) · [层级很高为什么还被挡住](#原理深挖-4--层级很高为什么还被挡住) · [弹性布局怎样分余下的宽度](#原理深挖-5--弹性布局怎样分余下的宽度) · [网格里的 1fr 有多宽](#原理深挖-6--网格里的-1fr-有多宽)

<!-- course-material -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W02-CSS%E5%9F%BA%E7%A1%80%E4%B8%8EFlex-Grid.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站改编了页面格式和部分讲解，另写了开篇案例与自测。

> 学习目标：能不查文档写出居中、两栏、三栏、卡片网格等任意布局。

---

## 一、CSS 是什么？

### 1.1 一个比喻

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

### 1.2 三种引入方式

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

---

## 二、选择器全集

### 2.1 基础选择器

```css
/* 标签 */         h1     { color: red; }
/* 类 */           .box   { color: red; }
/* ID */           #app   { color: red; }   /* 一页只用一次 */
/* 属性 */         input[type="email"] { border: 1px solid blue; }
/* 通用 */         *      { box-sizing: border-box; }
```

### 2.2 组合选择器

```css
.parent .child     /* 后代（任意层级） */
.parent > .child   /* 直接子元素 */
h1 + p             /* h1 后紧跟的 p（兄弟） */
h1 ~ p             /* h1 之后的所有 p */
```

### 2.3 伪类（状态）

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

### 2.4 伪元素（虚构内容）

```css
p::first-letter { font-size: 2em; }     /* 段首字母 */
p::first-line   { font-weight: bold; }  /* 段首行 */
.btn::before    { content: "▶ "; }      /* 在元素前插入内容 */
.btn::after     { content: " ←"; }
::selection     { background: yellow; } /* 选中时高亮 */
```

### 2.5 现代选择器（必学）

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

### 2.6 优先级（specificity）计算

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

### 2.7 继承与级联

**继承**：`color`/`font-*`/`line-height` 等会从父元素传给子元素，但 `border`/`margin` 不会。

**级联**：同优先级时，**后写的覆盖先写的**。

---

<!-- course-supplement: 二、选择器全集 -->
<a id="原理深挖-1--层叠与特异性三元组比较不是十进制求和"></a>

### 原理深挖 1 · 两条样式谁生效

同一来源、层和重要性下，先比较 ID 选择器的个数，再比较类、属性和伪类，最后比较标签和伪元素。排在前面的项目已经分出高低，就不再看后面。条件都相同时，后写的规则生效。

用 Python 实现三元组计算与层叠排序，验证"12 个类压不过 1 个 ID"与"同分后写赢"。这是机制模拟，浏览器层叠以 CSS 规范为准。

```python
# 机制模拟：特异性三元组与层叠排序，浏览器层叠以 CSS 规范为准
def spec(tokens):
    a = b = c = 0
    for t in tokens:
        if t == '*' or t in ('>', '+', '~'):
            continue                      # 通用选择器与组合符不计入
        if t.startswith('#'): a += 1      # ID
        elif t[0] in '.[:': b += 1        # 类/属性/伪类
        else: c += 1                      # 标签/伪元素
    return (a, b, c)

def winner(rules):
    # rules: (选择器 token 列表, 声明值, 源码顺序)；同来源、无 !important
    return max(rules, key=lambda r: (spec(r[0]), r[2]))[1]

twelve_classes = ['.x'] * 12
one_id = ['#app']
print(spec(twelve_classes), spec(one_id))
assert spec(twelve_classes) == (0, 12, 0)
assert 12 * 10 > 1 * 100                  # 十进制求和会误判类赢
assert winner([(twelve_classes, 'red', 0), (one_id, 'blue', 1)]) == 'blue'

print(winner([(['.btn'], 'red', 0), (['button', '.btn'], 'blue', 1)]))
assert spec(['button', '.btn']) > spec(['.btn'])

print(winner([(['.btn'], 'red', 0), (['.btn'], 'green', 1)]))
assert winner([(['.btn'], 'red', 0), (['.btn'], 'green', 1)]) == 'green'
assert spec(['*']) == (0, 0, 0)
```

```text
(0, 12, 0) (1, 0, 0)
blue
green
```

`(0,12,0)` 字典序小于 `(1,0,0)`，尽管 12×10>100；加标签名、后写源码各在自己的比较档位上取胜。

最常见的误解是把特异性当十进制求和——规范承诺的是逐位字典序比较，各分量没有上限也不进位。`!important` 不是加特异性，而是把声明挪进更高的比较档位，所以能"核平"行内样式。行内样式在真实规范里是独立于所有选择器的更高档位，表中"1,0,0,0"只是教学写法。`:is()`/`:not()` 取参数里最高的特异性，`:where()` 恒为 (0,0,0)——这正是 2.5 说它"优先级为 0"的机制。组合符 `>`、`+`、`~` 与 `*` 本身不计数。现代 CSS 还有层叠层（`@layer`）排在特异性之前参与排序，遇到时以 MDN 的层叠文档为准。


<!-- /course-supplement -->

## 三、颜色与单位

### 3.1 颜色表示法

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

### 3.2 单位

| 单位 | 含义 | 何时用 |
|------|------|--------|
| `px` | 像素（绝对） | 边框、阴影 |
| `em` | 相对父元素 font-size | 内边距 |
| `rem` | 相对根（html）font-size | **首选**字号、间距 |
| `%` | 相对父元素 | 宽度 |
| `vw` / `vh` | 视口宽/高 1% | 全屏布局 |
| `dvh` | 动态视口高（解决手机地址栏） | 全屏 hero |
| `ch` | 一个 "0" 字符宽 | 文章宽度（约 65ch 最佳阅读） |

```css
html { font-size: 16px; }
.title { font-size: 2rem; }   /* = 32px */
.body  { max-width: 65ch; }    /* ~65 个字符宽 */
.hero  { height: 100dvh; }     /* 占满屏幕 */
```

---

## 四、盒模型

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

### 4.1 致命陷阱：默认 box-sizing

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

---

<!-- course-supplement: 四、盒模型 -->
<a id="原理深挖-2--box-sizingwidth-到底规定的是哪一层的宽度"></a>

### 原理深挖 2 · 宽度写了 100 为什么占了 124 像素

假设左右内边距各 10 像素、边框各 2 像素。默认内容宽度为 100 时，外宽就是 `100 + 20 + 4 = 124`。设为 `border-box` 后，同样的 100 包含边框和内边距，内容还剩 76。

用 Python 实现两种 sizing 模式的尺寸记账，验证 244/200/156 与钳制边界。这是机制模拟，浏览器布局以 CSS 规范为准。

```python
# 机制模拟：两种 box-sizing 的尺寸记账，浏览器布局以 CSS 规范为准
def content_width(width, padding, border, sizing):
    if sizing == 'content-box':
        return width                      # width 记在内容层
    return max(0, width - 2 * padding - 2 * border)  # 记在边框层，内容反推且不为负

def footprint(width, padding, border, sizing):
    return content_width(width, padding, border, sizing) + 2 * padding + 2 * border

print(footprint(200, 20, 2, 'content-box'))
print(footprint(200, 20, 2, 'border-box'))
print(content_width(200, 20, 2, 'border-box'))
assert footprint(200, 20, 2, 'content-box') == 244
assert footprint(200, 20, 2, 'border-box') == 200
assert content_width(200, 20, 2, 'border-box') == 156

print(footprint(200, 120, 2, 'border-box'))
assert footprint(200, 120, 2, 'border-box') == 244   # 内容钳到 0，仍然溢出

parent_content = 500
print(parent_content * 50 // 100)                    # width:50% 相对父内容宽
assert parent_content * 50 // 100 == 250
```

```text
244
200
156
244
250
```

content-box 占地 244；border-box 占地回到 200、内容只剩 156；padding 120 时内容钳到 0、占地 244 照样溢出。

误解一："border-box 把 padding 变没了"——没有，它只改记账口径，视觉内边距一点没少。误解二：把 margin 算进宽度——margin 在盒子之外，纵向相邻外边距还会折叠取最大值而非相加，这正是文末常见错误表第 4 行。`* { box-sizing: border-box }` 是用通用选择器直接命中每个元素而不是继承（box-sizing 本身不继承），所以连伪元素也覆盖。组件库常见的 `html` 设值加 `*` 继承写法效果类似但机制不同。百分比高度比宽度更苛刻：父高度不确定时 `height: %` 无法解析，这是"居中失败"除了"父元素没设高度"之外的另一层原因。


<!-- /course-supplement -->

## 五、显示模式

| display | 特性 | 示例 |
|---------|------|------|
| `block` | 独占一行，可设宽高 | div / p / h1 |
| `inline` | 跟文字同行，**不可设宽高** | span / a |
| `inline-block` | 同行 + 可设宽高 | 按钮、图标 |
| `none` | 完全消失（不占空间） | 隐藏 |
| `flex` / `grid` | 现代布局 | 见下文 |

```css
span { display: block; }   /* 让 span 像 div 一样独占行 */
img  { display: block; }   /* 去除图片底部莫名空隙 */
```

---

<!-- course-supplement: 五、显示模式 -->
<a id="原理深挖-3--行盒与格式化上下文inline-为什么设不了宽高img-为什么有空隙"></a>

### 原理深挖 3 · 图片下面为什么常有一条缝

普通行内文字按基线排列，基线下面要给字母下伸的部分留空间。行内图片默认也参与这种排列。单独展示的图片可以设为 `display: block`，就不再占用这一行的基线空间。

用 Python 模拟行盒高度记账与 inline 宽度规则。这是机制模拟，浏览器布局以 CSS 规范为准。

```python
# 机制模拟：行盒高度记账与 inline 宽度规则，浏览器布局以 CSS 规范为准
def line_box_height(parts):
    # parts: 每个行内参与者的 (ascent, descent)，相对基线
    return max(a for a, _ in parts) + max(d for _, d in parts)

text = (14, 4)             # 16px 字体：基线上 14、下 4（留给 g/y 尾巴）
img_baseline = (100, 0)    # vertical-align:baseline：图片底边坐在基线上
h_inline = line_box_height([text, img_baseline])
h_block = 100              # display:block：退出行布局，高度就是自身
print(h_inline, h_block, h_inline - h_block)
assert h_inline == 104 and h_inline - h_block == 4   # 空隙恰好等于降部

def inline_width(content_w, declared_w):
    return content_w       # 非替换 inline：width 声明不适用，被忽略

def block_width(declared_w, parent_w):
    return declared_w if declared_w is not None else parent_w

print(inline_width(40, 200), block_width(200, 500))
assert inline_width(40, 200) == 40
assert block_width(None, 500) == 500   # block 不设宽默认填满父内容区
```

```text
104 100 4
40 200
```

行盒 104 = 图片 100 + 降部 4，空隙恰好等于降部；inline 宽度无视声明的 200 取内容 40，block 不设宽则填满父级 500。

空隙不是 margin/border/padding，开发者工具的盒模型面板全是 0，必须从行盒机制推理。inline 元素的纵向 padding/border 会绘制但不撑开行高，可能压到相邻行——"不适用"只针对宽高，别推广成"inline 什么盒模型都没有"。替换元素是例外：img、input、video 虽是行内级却可设宽高。还有一条容易漏掉的规则：父元素设 `display: flex` 或 `grid` 后，子项的 display 会被"块化"，子项上写的 inline 被忽略，所以 Flex 容器里不存在"设不了宽高"的问题。


<!-- /course-supplement -->

## 六、定位 position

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

### 6.1 z-index

数字越大越靠上，但**只对 position 不为 static 的元素生效**。

```
z-index: 10  ← 顶层（modal）
z-index: 5   ← 中层（dropdown）
z-index: 1   ← 底层（header）
```

> 🐛 坑：父元素 z-index=1 时，子元素 z-index=999 也飞不出父元素的"层"。叫**层叠上下文**。

---

<!-- course-supplement: 六、定位 position -->
<a id="原理深挖-4--包含块与层叠上下文absolute-相对谁z-index-跟谁比"></a>

### 原理深挖 4 · 层级很高为什么还被挡住

绝对定位先要找到计算坐标的参照区域，常见的是最近的定位祖先。谁盖住谁还要看层叠上下文。两个父元素各成一层时，先比较父层，下面那一层的孩子再大也无法单靠 `z-index` 跑到上层前面。

用 Python 模拟包含块查找与层叠链比较。这是机制模拟，浏览器行为以 CSS 规范为准。

```python
# 机制模拟：包含块查找与层叠链比较，浏览器行为以 CSS 规范为准
def containing_block(ancestors, position):
    # ancestors 由近到远: (名字, position, 是否有 transform)
    if position == 'fixed':
        for name, pos, tf in ancestors:
            if tf:                     # transform 祖先劫持 fixed 的包含块
                return name
        return 'viewport'
    for name, pos, tf in ancestors:
        if pos != 'static' or tf:      # 不止 relative：任何非 static 都算
            return name
    return 'initial(root)'

ancestors = [('card', 'static', False), ('panel', 'relative', False), ('body', 'static', False)]
print(containing_block(ancestors, 'absolute'))
assert containing_block(ancestors, 'absolute') == 'panel'
print(containing_block(ancestors, 'fixed'))
assert containing_block(ancestors, 'fixed') == 'viewport'
tf_ancestors = [('card', 'static', True), ('body', 'static', False)]
print(containing_block(tf_ancestors, 'fixed'))
assert containing_block(tf_ancestors, 'fixed') == 'card'

child = (1, 999)   # 父上下文 z=1，子元素在内部 z=999
sibling = (2,)     # 兄弟上下文 z=2
print(child < sibling)
assert child < sibling   # 字典序先比所属上下文的层级：子元素画在下面
```

```text
panel
viewport
card
True
```

absolute 找到 panel；fixed 正常解析到视口、出现 transform 祖先后解析到 card；`(1,999) < (2,)` 证明子元素飞不出父上下文。

"z-index 只对定位元素生效"是简化口诀：规范同时允许 Flex/Grid 子项使用 z-index（即使 position 是 static），这是标准明文规定的例外。建立层叠上下文的属性远不止 z-index——transform、opacity<1、filter 等都会，本节 `.modal` 居中示例用的 transform 本身就建立了一个上下文。sticky 不脱离文档流、原位保留，与 absolute 的"飘走"不同。调试"z-index 不生效"时，先沿祖先链找意外的层叠上下文，而不是盲目加大数字。


<!-- /course-supplement -->

## 七、Flexbox 完全指南

> 一维布局神器（横或纵）。**写法**：父元素加 `display: flex`。

### 7.1 容器属性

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

### 7.2 justify-content（主轴）视图

```
flex-start  : [A][B][C]·····
center      : ····[A][B][C]····
flex-end    : ·····[A][B][C]
space-between: [A]···[B]···[C]
space-around : ·[A]··[B]··[C]·
space-evenly : ··[A]··[B]··[C]··
```

### 7.3 align-items（交叉轴）

```
stretch (默认):       flex-start:        center:         flex-end:
┌──┐┌──┐┌──┐         ┌──┐┌──┐┌──┐       ····           ····
│  ││  ││  │ 拉满高    │AA││BB││CC│      [A][B][C]      ····
│  ││  ││  │         └──┘└──┘└──┘       ····          [A][B][C]
└──┘└──┘└──┘
```

### 7.4 项目属性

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

### 7.5 万能居中（一行解决）

```css
.center {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
}
```

### 7.6 动手任务 1：导航栏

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

---

<!-- course-supplement: 七、Flexbox 完全指南 -->
<a id="原理深挖-5--flex-主轴分配growshrinkbasis-的三步记账"></a>

### 原理深挖 5 · 弹性布局怎样分余下的宽度

两项起始宽度各 100，容器宽 500，空余 300。增长系数分别为 1 和 2，在没有其他限制时就各分到 100 和 200。空间不足时则要结合收缩系数和各自的基础尺寸计算，还会受最小宽度限制。

用 Python 实现这三步记账（单趟简化版），验证比例分配、加权收缩与 min 钳制。这是机制模拟，浏览器布局以 CSS 规范为准。

```python
# 机制模拟：Flex 主轴尺寸协商（单趟简化版），浏览器布局以 CSS 规范为准
def flex_main_sizes(container, items, gaps=0):
    # items: (basis, grow, shrink, min_size)
    free = container - sum(b for b, g, s, m in items) - gaps
    sizes = [b for b, g, s, m in items]
    if free > 0:
        total = sum(g for b, g, s, m in items)
        if total:
            sizes = [b + free * g / total for b, g, s, m in items]
    elif free < 0:
        weights = [s * b for b, g, s, m in items]    # shrink 按 basis 加权
        total = sum(weights)
        if total:
            sizes = [max(m, b + free * w / total)
                     for (b, g, s, m), w in zip(items, weights)]
    return sizes

r = flex_main_sizes(600, [(200, 1, 1, 0), (100, 1, 1, 0), (100, 2, 1, 0)])
print(r)                                # 剩余 200 按 1:1:2 分
assert r == [250.0, 150.0, 200.0]

r = flex_main_sizes(600, [(0, 1, 1, 0)] * 3)
print(r)                                # flex:1 → basis 0，三等分与内容无关
assert r == [200.0, 200.0, 200.0]

r = flex_main_sizes(300, [(400, 0, 1, 0), (200, 0, 1, 0)])
print(r)                                # 溢出 300 按 2:1 扣，不是平摊
assert r == [200.0, 100.0]

r = flex_main_sizes(240, [(400, 0, 1, 180), (200, 0, 1, 0)])
print(r)                                # min 钳制：160 被抬回 180
assert r == [180, 80.0] and sum(r) == 260 > 240   # 收不下去 → 溢出
```

```text
[250.0, 150.0, 200.0]
[200.0, 200.0, 200.0]
[200.0, 100.0]
[180, 80.0]
```

剩余 200 按 1:1:2 分得 250/150/200；basis 0 时三等分 200；溢出 300 按 2:1 扣得 200/100；min 180 钳制后总和 260 超出容器 240，复现"收不下去就溢出"。

`flex: 1` 是 `1 1 0%` 而不是 `1 1 auto`，混用是"平分不等宽"的高频来源。真实规范对 min/max 违例有"冻结违例项再重新分配"的循环，实验是单趟简化版，极端数值会与浏览器有出入，但加权方向一致。gap 在分配前就被扣掉，所以"剩余空间"不是容器宽。`justify-content` 只在分配完还有剩余空间时起作用——grow 把剩余吃光后它就无事可做，这解释了"设了 flex:1 之后 space-between 失效"的困惑。


<!-- /course-supplement -->

## 八、Grid 完全指南

> 二维布局神器（横+纵同时）。

### 8.1 基础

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

### 8.2 区域命名（最直观）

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

### 8.3 自适应卡片网格（神技）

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

### 8.4 项目跨多格

```css
.featured {
  grid-column: 1 / 3;       /* 占 1-3 列 */
  grid-row: span 2;          /* 跨 2 行 */
}
```

### 8.5 place-items 速写

```css
.center {
  display: grid;
  place-items: center;     /* 一句话居中 */
  height: 100vh;
}
```

---

<!-- course-supplement: 八、Grid 完全指南 -->
<a id="原理深挖-6--grid-轨道尺寸frauto-fit-与网格线编号"></a>

### 原理深挖 6 · 网格里的 1fr 有多宽

容器宽 620，先扣除 20 的列间距。若剩下两列是 `1fr 2fr` 且内容最小宽度不妨碍分配，600 就按一比二分成 200 和 400。用 `auto-fit` 配合 `minmax` 还能根据可用宽度决定一行放几列。

用 Python 模拟 fr 记账、auto-repeat 计数与 auto-fit 塌缩。这是机制模拟，浏览器布局以 CSS 规范为准。

```python
# 机制模拟：Grid 轨道尺寸与 auto-repeat 计数，浏览器布局以 CSS 规范为准
def resolve_fr(container, fixed, frs, gap):
    free = container - sum(fixed) - gap * (len(fixed) + len(frs) - 1)
    total = sum(frs)
    return [free * f / total for f in frs]

r = resolve_fr(800, [200, 100], [1], 16)
print(r)                                # 1fr = 468，不是 800/3
assert r == [468.0]

def auto_repeat_count(container, min_track, gap):
    # N 条轨道 + N-1 个 gap 塞得下：N*(min+gap) <= container+gap
    return (container + gap) // (min_track + gap)

n = auto_repeat_count(1000, 240, 16)
print(n)
assert n == 3                           # 4 条需 4*240+3*16=1008 > 1000

fill = (1000 - 2 * 16) / 3              # auto-fill：保留 3 条轨道平分
fit = (1000 - 16) / 2                   # auto-fit：空轨道与相邻 gap 塌缩，2 条分
print(round(fill, 2), round(fit, 2))
assert fit == 492.0 and fit > fill

def span(start, end):                   # n 列有 n+1 条线，1/3 跨 2 列
    return end - start
print(span(1, 3))
assert span(1, 3) == 2
```

```text
[468.0]
3
322.67 492.0
2
```

1fr 解析为 468 而非 800/3；1000px 塞下 3 条 240 轨道；两张卡时 auto-fit 各得 492、宽于 auto-fill 的 322.67；`1/3` 跨 2 列。

把 fr 当百分比是最常见误解——它只分扣掉固定轨道与 gap 后的剩余。auto-fit 与 auto-fill 在轨道被占满时行为完全相同，差异只在出现空轨道时显现。minmax 的下限是硬承诺，容器比 240 还窄时轨道照样溢出，响应式还要配合容器最小宽处理。线号可以为负：`-1` 是最后一条线，`1 / -1` 表示跨满整行，这是规范保证的稳定写法，不受列数变化影响。


<!-- /course-supplement -->

## 九、媒体查询 @media

### 9.1 移动优先（推荐）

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

### 9.2 常用断点

| 断点 | 设备 |
|------|------|
| 640px | sm 大手机 |
| 768px | md 平板 |
| 1024px | lg 笔记本 |
| 1280px | xl 桌面 |

---

## 十、本周大实战

### 10.1 复刻 GitHub 主页（简化版）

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

### 10.2 Frontend Mentor

去 [frontendmentor.io](https://www.frontendmentor.io) 注册，做 2 个 newbie 项目（免费）：
- QR code component
- Order summary card

---

## ✅ 周末 Checklist

- [ ] 能背出选择器优先级公式
- [ ] 项目第一行写 `* { box-sizing: border-box; }`
- [ ] 知道 px / em / rem / vw 区别
- [ ] 不再用 `float` 布局
- [ ] 一行代码用 flex 居中
- [ ] 一行代码用 grid 写自适应卡片
- [ ] 写了至少 1 个完整页面

## 🐛 本周常见错误

| 现象 | 原因 | 解决 |
|------|------|------|
| 整个页面白屏 | CSS 文件路径错 | 检查 `<link href>` |
| 居中失败 | 父元素没设高度 | 父元素 `height: 100vh` |
| 宽度溢出 | 没用 border-box | 全局 `* { box-sizing: border-box; }` |
| margin 重叠 | 相邻元素 margin 取最大值 | 改用 padding 或 gap |
| z-index 不生效 | 没设 position | 加 `position: relative` |
| 图片下面有空白 | img 默认 inline | `img { display: block; }` |
| flex 子项不收缩 | flex-shrink 默认 1 但内容太长 | `min-width: 0` |

## 📚 资源

- MDN CSS：https://developer.mozilla.org/zh-CN/docs/Web/CSS
- Flexbox 游戏：https://flexboxfroggy.com
- Grid 游戏：https://cssgridgarden.com
- 小抄：https://css-tricks.com/snippets/css/a-guide-to-flexbox/
- 配色：https://coolors.co
- Frontend Mentor：https://www.frontendmentor.io

下周让网页"动起来"！

</details>
