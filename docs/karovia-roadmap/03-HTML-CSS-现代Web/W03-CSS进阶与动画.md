# W03 · CSS 进阶与动画

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W03-CSS%E8%BF%9B%E9%98%B6%E4%B8%8E%E5%8A%A8%E7%94%BB.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

> 学习目标：让网页"会动"。掌握主题切换、过渡、关键帧动画、滚动驱动动画。

---

## 原理主线（先读这里）

本章 5 个原理深挖按 2 个阶段递进：先看变量与容器查询怎样让样式"按上下文取值"，再看变换与动画怎样在渲染管线上低成本运行。

| 阶段 | 回答的问题 | 深挖（建议阅读顺序） |
| --- | --- | --- |
| 1 上下文 | 变量在哪一层求值，查询对象是谁？ | [自定义属性：继承与求值时替换](#原理深挖-1--自定义属性继承与求值时替换) → [容器查询：查询对象从视口换成最近容器](#原理深挖-2--容器查询查询对象从视口换成最近容器) |
| 2 变换与动画 | 为什么 transform 便宜，动画的进度怎样映射？ | [transform 与渲染管线：为什么不触发重排](#原理深挖-3--transform-与渲染管线为什么不触发重排) → [过渡插值与 cubic-bezier：进度映射而非速度曲线](#原理深挖-4--过渡插值与-cubic-bezier进度映射而非速度曲线) → [关键帧动画：分段插值与 fill-mode 的语义](#原理深挖-5--关键帧动画分段插值与-fill-mode-的语义) |

深挖 3 的"合成阶段完成变换"是深挖 4–5 的前提：只有不触发重排的属性才值得做成动画。深挖 1–2 则回答另一个维度——同样的声明在不同上下文（继承链、容器宽度）里取出不同的值。

---

## 一、CSS 变量 var(--name)

### 1.1 基础语法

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

### 1.2 局部变量

```css
.card {
  --card-padding: 24px;
  padding: var(--card-padding);
}
.card.compact {
  --card-padding: 12px;   /* 覆盖 */
}
```

### 1.3 与 JS 交互

```js
document.documentElement.style.setProperty('--primary', '#ff0000');
```

变量可被 JS 动态改变，**整个网站颜色立即换肤**。

---

<!-- course-supplement: 一、CSS 变量 var(--name) -->
### 原理深挖 1 · 自定义属性：继承与求值时替换

**问题**：`:root` 上写一个 `--primary`，全站的按钮、卡片、标题都能用；JS 改一处就整站换肤。为什么一个"变量"能自动传播到所有元素？而 `.card` 上定义的 `--card-padding` 又为什么只影响这张卡片，不会泄漏到外面？

**机制推导**：关键是把 CSS 变量从"文本宏"的想象里拉出来，承认它就是**一条普通的 CSS 属性**。像 `color`、`font-size` 一样，属性在每个元素上取值有两条路：自身有声明就按级联胜出，没有就继承父元素的计算值。以 `--` 开头的自定义属性默认继承，参与同一套级联：`:root` 是文档树的根，它的声明沿继承链流向每一个后代；`.card` 上重新声明只覆盖这棵子树里的值，兄弟元素不受影响。所谓"局部变量"的局部性不是作用域语法，而是继承树的天然边界。

`var()` 的替换时机同样重要：它发生在**计算值阶段**（computed-value time），而不是样式表解析阶段。浏览器先算出每个元素自己的自定义属性全集，再计算 `padding` 这类普通属性时，从**该元素自己的**继承结果里取值替换。于是同一条 `padding: var(--gap)`，在 `.card` 上算出 24px、在别处算出 16px——声明相同，继承上下文不同。JS 修改 `:root` 触发样式重算，所有引用该变量的元素沿链拿到新值，这就是"一改全换"的全部机制，不需要任何遍历代码。

如果替换失败（变量未定义且无兜底值），规范称之为"求值时失效"：该属性不是保留旧值，也不是忽略这条声明，而是变成 `unset`——可继承属性回到继承值，其余回到初始值。很多"颜色怎么突然变黑/变透明"的怪象源于此。

**对照实验**：用纯 Python 模拟继承链与 var() 替换，验证局部覆盖、根节点改动传播与兜底值。这是机制模拟，浏览器行为以 CSS 规范/MDN 为准。

```python
# 机制模拟：自定义属性的继承链与求值时替换，浏览器行为以 CSS 规范/MDN 为准
def inherit(decls, parent_values):
    values = dict(parent_values)   # 先继承父元素的计算值
    values.update(decls)           # 自身声明参与级联，覆盖同名变量
    return values

def var(name, values, fallback=None):
    if name in values:
        return values[name]
    return fallback if fallback is not None else "unset"  # 求值时失效 → unset

root = inherit({"--gap": "16px"}, {})          # :root
card = inherit({"--gap": "24px"}, root)        # .card 局部覆盖
compact = inherit({"--gap": "12px"}, card)     # .card.compact 再覆盖
button = inherit({}, root)                     # 无声明，纯继承

print(var("--gap", card), var("--gap", compact), var("--gap", button))
assert (var("--gap", card), var("--gap", compact), var("--gap", button)) == ("24px", "12px", "16px")

root = inherit({"--gap": "20px"}, root)        # JS 改 :root，下游沿继承链重算
print(var("--gap", inherit({}, root)))
assert var("--gap", inherit({}, root)) == "20px"

print(var("--missing", root), var("--missing", root, "8px"))
assert var("--missing", root) == "unset"
assert var("--missing", root, "8px") == "8px"
```

```text
24px 12px 16px
20px
unset 8px
```

同一条继承链上三个元素各取各的值；改根节点后纯继承的 button 立刻跟着变；未定义变量无兜底时得到 unset，有兜底则用兜底值。

**边界与常见误解**：最常见的误解是把 var() 当成 Sass 那种编译期文本替换——Sass 变量编译后就消失，CSS 变量运行时活着，能被媒体查询覆盖、被 JS 读写。自定义属性名区分大小写，`--Gap` 与 `--gap` 是两个变量。未注册的自定义属性做动画时只能离散跳变（默认在 50% 处直接切换），想平滑插值需用 `@property` 注册类型，这是较新的标准能力，用前查兼容性。继承与替换时机是规范承诺；重算的批处理与性能优化属于浏览器实现细节。

**对应基础知识**：本节 1.1 的全局语法与 1.2 的局部覆盖是本块继承模型的 API 面；级联与继承规则见 [W02-CSS基础与Flex-Grid](W02-CSS基础与Flex-Grid.md) 的 2.7 小节；下一节主题切换正是"改 `:root` 上一组变量"的应用；1.3 的 `setProperty` 是修改继承链根部的 JS 入口。

<!-- /course-supplement -->

## 二、主题切换（暗黑模式）

### 2.1 系统偏好探测

```css
@media (prefers-color-scheme: dark) {
  body { background: #0a0a0a; color: #f5f5f5; }
}
```

### 2.2 现代写法 light-dark()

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

### 2.3 完整切换实战

```html
<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
<meta charset="UTF-8">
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
    // 启动时读取
    document.documentElement.dataset.theme = localStorage.getItem('theme') || 'light';
  </script>
</body>
</html>
```

---

## 三、选择器进阶

### 3.1 :has() —— 父选择器（终于来了）

```css
/* 卡片里有图片时去掉 padding */
.card:has(img) { padding: 0; }

/* 表单中的 input 聚焦时高亮 label */
label:has(input:focus) { color: blue; }

/* 列表项被勾选 */
li:has(input:checked) { background: yellow; }
```

### 3.2 :is() / :where()

```css
/* 旧 */
header h1, header h2, header h3 { color: red; }

/* 新 */
header :is(h1, h2, h3) { color: red; }

/* :where() 与 :is() 一样，但优先级为 0 —— 容易被覆盖 */
:where(article) p { line-height: 1.6; }
```

### 3.3 :not()

```css
li:not(.active) { color: gray; }
button:not([disabled]):hover { background: blue; }
```

---

## 四、容器查询 @container（新一代响应式）

### 4.1 痛点

媒体查询基于**视口**，但卡片本身可能在侧栏 / 主区，宽度不同样式应不同。

### 4.2 写法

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

---

<!-- course-supplement: 四、容器查询 @container（新一代响应式） -->
### 原理深挖 2 · 容器查询：查询对象从视口换成最近容器

**问题**：同一张 `.card` 组件，放在 300px 的侧栏里拥挤、放在 800px 的主区里宽松，媒体查询却只能给一个答案——因为它问的是"屏幕多宽"，不是"卡片多宽"。为什么 `@container` 必须先声明 `container-type` 才生效？为什么元素不能查询自己的宽度？

**机制推导**：`@media` 的查询对象是视口（或打印等环境特征），对整个页面求值一次，所有元素共享同一个结果。`@container` 把查询对象换成**最近的祖先容器**：求值时浏览器从当前元素沿 DOM 树向上走，找到第一个声明了 `container-type`（且名称与查询类型匹配）的祖先，用它的尺寸回答问题。同一份 `.card` 样式在侧栏和主区找到不同容器、得到不同答案，样式自然分叉——组件复用不再依赖"猜自己会被放在哪"。

为什么必须先声明 `container-type`？这个声明在规范里叫 containment（包含隔离），目的是斩断**循环依赖**：若容器宽度由内容撑开，而内容样式又依赖容器宽度，就形成"宽度→样式→宽度"的死循环。`container-type: inline-size` 给元素施加行轴方向的尺寸包含：计算它自身的行轴尺寸时视其内容为空，于是"内容影响容器尺寸"这条反向边被剪掉，只剩"容器尺寸→子元素样式"的单向依赖，求值才有确定解。这也解释了元素不能查询自己——查询自己等于把环重新接上，所以查询对象永远是祖先。

**对照实验**：用 Python 模拟"沿树向上找最近容器"与视口查询，对比同款组件在两个容器里的答案。这是机制模拟，浏览器行为以 CSS 规范/MDN 为准。

```python
# 机制模拟：容器查询沿 DOM 向上找最近容器，浏览器行为以 CSS 规范/MDN 为准
tree = {
    "viewport": {"parent": None,       "width": 1280, "container": False},
    "sidebar":  {"parent": "viewport", "width": 300,  "container": True},
    "main":     {"parent": "viewport", "width": 800,  "container": True},
    "card_a":   {"parent": "sidebar",  "width": None, "container": False},
    "card_b":   {"parent": "main",     "width": None, "container": False},
    "inner":    {"parent": "card_b",   "width": None, "container": False},
}

def nearest_container(node):
    cur = tree[node]["parent"]                 # 查询对象永远是祖先，不能是自己
    while cur is not None:
        if tree[cur]["container"]:
            return cur
        cur = tree[cur]["parent"]
    return None

def container_query(node, min_width):
    c = nearest_container(node)
    return c is not None and tree[c]["width"] >= min_width

def media_query(min_width):
    return tree["viewport"]["width"] >= min_width   # 媒体查询只看视口，全页一个答案

print(media_query(400), media_query(400))
print(container_query("card_a", 400), container_query("card_b", 400))
assert media_query(400) is True
assert container_query("card_a", 400) is False      # 侧栏里的同款卡片
assert container_query("card_b", 400) is True       # 主区里的同款卡片

print(nearest_container("inner"))                   # 嵌套元素找"最近"的容器
assert nearest_container("inner") == "main"

tree["main"]["container"] = False                   # 撤销 container-type 声明
print(container_query("card_b", 400))
assert container_query("card_b", 400) is False
```

```text
True True
False True
main
False
```

媒体查询对两张卡片给同一个 True；容器查询在侧栏给 False、主区给 True；嵌套的 inner 找到的是最近的 main；撤销容器声明后查询立刻失效。

**边界与常见误解**：`container-type: size` 会同时包含两个轴，块轴尺寸也变得与内容无关——不显式给高度时元素会塌缩成 0，这是最常见的翻车点；`inline-size` 只包含行轴，高度仍由内容撑开，多数场景优先用它。容器查询不取代媒体查询：页面级布局、`prefers-color-scheme` 这类环境偏好仍归 `@media` 管。另外"最近"按 DOM 祖先关系判定，与视觉位置无关。containment 斩断循环依赖是规范承诺；求值结果的缓存与失效策略是实现细节。

**对应基础知识**：本节 4.1 的痛点是本块的问题版，4.2 的写法是 API 面；媒体查询基础见 [W02-CSS基础与Flex-Grid](W02-CSS基础与Flex-Grid.md) 第九节；盒模型与尺寸计算见 W02 第四节；DOM 树与祖先遍历的模型见 [W06-DOM与事件](../02-JavaScript-从零到源码/W06-DOM与事件.md) 的原理深挖 1。

<!-- /course-supplement -->

## 五、逻辑属性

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

---

## 六、transform 变换

### 6.1 四大基础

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

### 6.2 3D 变换

```css
.card {
  transform: perspective(800px) rotateY(20deg);
}

.parent {
  perspective: 1000px;   /* 设在父元素上效果更稳 */
}
```

`perspective` 越小越夸张（像把眼睛凑近）。

### 6.3 transform-origin

变换的"轴心"，默认是元素中心。

```css
.box {
  transform-origin: top left;   /* 从左上角旋转 */
  transform: rotate(45deg);
}
```

---

<!-- course-supplement: 六、transform 变换 -->
### 原理深挖 3 · transform 与渲染管线：为什么不触发重排

**问题**：`left` 和 `transform: translateX()` 都能把元素移动 100px，为什么 Checklist 说前者卡顿、后者流畅？"transform 不触发重排"到底省掉了哪些工作？元素移动了，邻居为什么不用跟着动？

**机制推导**：浏览器把样式变成像素要经过四个阶段：**样式**计算每个元素的最终样式；**布局**（layout，也叫重排）计算几何——每个盒子的位置与尺寸，盒子之间互相影响；**绘制**（paint）把盒子填成像素，画进若干图层；**合成**（composite）把图层按顺序叠成最终画面，每个图层的变换矩阵与透明度就在这一步应用。改 `left` 改的是几何，布局阶段失效：自己的盒子要重算，还可能波及兄弟与祖先，随后重新绘制、重新合成——每帧四个阶段全跑。

`transform` 被规范定义为**布局之后的视觉效果**：它不改变元素的布局盒，不影响文档流，邻居原地不动。若元素被提升为独立合成层，它的像素早已画好，移动它只需在合成阶段改这一层的变换矩阵——布局与绘制整体跳过，且这一步可由合成器线程驱动，主线程每帧零工作。`opacity` 同理。这就是"transform/opacity 动画流畅"的全部机制；代价是图层内存：每个独立层都是一张实打实的纹理。

**对照实验**：用阶段计数器统计 60 帧里各阶段的失效次数，对比 left 动画与独立层 transform 动画。这是机制模拟，浏览器行为以 CSS 规范/MDN 为准。

```python
# 机制模拟：渲染管线阶段计数器，浏览器行为以 CSS 规范/MDN 为准
STAGES = ["style", "layout", "paint", "composite"]

def frames_for(prop, own_layer):
    counts = dict.fromkeys(STAGES, 0)
    for _ in range(60):                        # 模拟 60 帧
        if prop == "transform" and own_layer:
            counts["composite"] += 1           # 合成器线程改层矩阵，主线程零工作（理想情况）
            continue
        counts["style"] += 1
        if prop in ("left", "width"):
            counts["layout"] += 1              # 几何变化 → 重排
            counts["paint"] += 1               # 像素失效 → 重绘
        elif prop == "transform":
            counts["paint"] += 1               # 无独立层时仍可能重绘
        counts["composite"] += 1
    return counts

left = frames_for("left", own_layer=False)
transform = frames_for("transform", own_layer=True)
print(left)
print(transform)
assert left["layout"] == 60 and left["paint"] == 60
assert transform["layout"] == 0 and transform["paint"] == 0 and transform["style"] == 0
assert transform["composite"] == 60

# transform 不改布局盒：文档流位置不动，只有视觉位置偏移
layout_box = {"x": 100, "y": 40}
visual = {"x": layout_box["x"] + 120, "y": layout_box["y"]}   # translateX(120px)
print(layout_box, visual)
assert layout_box == {"x": 100, "y": 40}
```

```text
{'style': 60, 'layout': 60, 'paint': 60, 'composite': 60}
{'style': 0, 'layout': 0, 'paint': 0, 'composite': 60}
{'x': 100, 'y': 40} {'x': 220, 'y': 40}
```

left 动画每帧四阶段全跑；理想的独立层 transform 只动合成；布局盒仍在 (100,40)，视觉位置已到 (220,40)——"不影响文档流"直接可见。

**边界与常见误解**："transform 一定快"是误解：是否提升为独立层由浏览器决定，这是实现细节而非规范承诺；未提升时 transform 变化仍可能触发重绘（实验里 `own_layer=False` 的分支）。`will-change: transform` 是提前提升的提示，但每层都占内存，全局滥用是反模式——应在动画即将开始时加、结束后移除。另一个易踩的边界：transform 会创建层叠上下文，并成为 fixed/absolute 后代的包含块——给祖先加了 transform，内部 `position: fixed` 的元素会相对它定位而不是视口。四阶段划分是主流浏览器的共同模型；具体提升策略以各浏览器实现为准。

**对应基础知识**：本节 6.1 的四大基础与 6.3 的轴心是 transform 的 API 面；本章"本周常见错误"表第一行是本块的结论版；管线全图与重排/重绘/合成触发清单见 [W04-Tailwind与渲染原理](W04-Tailwind与渲染原理.md) 第十、十一节，will-change 细节见其 11.3；按帧调度与布局代价见 [W06-DOM与事件](../02-JavaScript-从零到源码/W06-DOM与事件.md) 的原理深挖 6。

<!-- /course-supplement -->

## 七、transition 过渡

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

### 7.1 四个属性

```css
transition-property: background;     /* 哪个属性 */
transition-duration: 0.3s;            /* 多久 */
transition-timing-function: ease;     /* 缓动 */
transition-delay: 0.1s;               /* 延迟 */

/* 缩写 */
transition: background 0.3s ease 0.1s;
```

### 7.2 缓动函数

| 关键字 | 曲线 | 感觉 |
|--------|------|------|
| `linear` | 匀速 | 机械 |
| `ease` | 慢-快-慢 | 默认，自然 |
| `ease-in` | 慢-快 | 启动慢 |
| `ease-out` | 快-慢 | 减速到位 |
| `cubic-bezier(.68,-.55,.27,1.55)` | 自定义 | 反弹效果 |

可视化网站：https://cubic-bezier.com

### 7.3 动手任务 1：弹跳按钮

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

---

<!-- course-supplement: 七、transition 过渡 -->
### 原理深挖 4 · 过渡插值与 cubic-bezier：进度映射而非速度曲线

**问题**：`cubic-bezier(.68,-.55,.27,1.55)` 能让按钮"弹"一下：控制点 y 居然是负数、还能超过 1，"进度"怎么能为负？`ease-out` 的"快-慢"到底快在哪？为什么 `display: none → block` 永远过渡不了？

**机制推导**：过渡是一次由**计算值变化**触发的逐帧插值：当 `transition-property` 列出的属性在两次样式计算之间发生变化，浏览器记录起点值、终点值与时长，此后每帧取时间进度 t = 已用时间/时长（0 到 1），经时间函数映射成值进度 p，再算当前值 = 起点 + (终点 − 起点) × p。所以时间函数是**进度映射**，不是速度曲线——速度是映射的斜率，是派生量。

cubic-bezier 的四个参数是两个控制点 P1、P2 的坐标（端点固定 (0,0) 与 (1,1)），定义一条参数曲线：横坐标 x 对应时间进度，纵坐标 y 对应值进度。给定 t，先解出使 x(u)=t 的参数 u，再取 y(u) 作为 p。规范限制控制点 x 必须在 [0,1] 内，保证 x 随 u 单调增、方程有唯一解；**y 不受限**——y<0 时值先退到起点之前（预备动作），y>1 时值冲过终点再回落（过冲），这就是弹跳感的来源。ease-out 半程时间已走过大半路程，即"先快后慢"。

插值还要求两端"可插值"：数字、长度、颜色能逐分量计算中间值；`display` 这类离散属性没有中间态，none→block 是从"不渲染"到"渲染"的跳变，连起点值都不存在，过渡自然不触发——这正是常见错误表第二行的机制，也是用 opacity 替代的原因。

**对照实验**：用 Python 实现 cubic-bezier 求值（二分法解 x(u)=t），断言端点与单调性，再采样一次过冲过渡。这是机制模拟，浏览器行为以 CSS 规范/MDN 为准。

```python
# 机制模拟：cubic-bezier 求值与过渡采样，浏览器行为以 CSS 规范/MDN 为准
def bezier(p1, p2, u):
    # 端点固定 P0=(0,0)、P3=(1,1)；B(u) = 3(1-u)^2*u*P1 + 3(1-u)*u^2*P2 + u^3
    x1, y1 = p1
    x2, y2 = p2
    x = 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u * u * x2 + u ** 3
    y = 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u * u * y2 + u ** 3
    return x, y

def timing(p1, p2, t):
    # t 是时间进度：二分找参数 u 使 x(u)=t，再取 y(u) 作为值进度
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if bezier(p1, p2, mid)[0] < t:
            lo = mid
        else:
            hi = mid
    return bezier(p1, p2, (lo + hi) / 2)[1]

linear = ((0.0, 0.0), (1.0, 1.0))
ease_out = ((0.0, 0.0), (0.58, 1.0))
bounce = ((0.68, -0.55), (0.27, 1.55))

for curve in (linear, ease_out, bounce):
    assert abs(timing(*curve, 0.0)) < 1e-9          # 端点承诺：0 -> 0
    assert abs(timing(*curve, 1.0) - 1.0) < 1e-9    # 端点承诺：1 -> 1
print("端点断言通过：三条曲线都是 0->0、1->1")

print(round(timing(*linear, 0.5), 3), round(timing(*ease_out, 0.5), 3))
assert timing(*ease_out, 0.5) > 0.5                 # 半程时间已走过大半路程

ys = [timing(*bounce, i / 100) for i in range(101)]
print(min(ys) < 0, max(ys) > 1)
assert min(ys) < 0 and max(ys) > 1                  # y 越界 → 值会"冲过头"

# 过渡采样：scale 1 -> 1.1，过冲曲线中途超过终点再回落
start, end = 1.0, 1.1
samples = [start + (end - start) * timing(*bounce, i / 10) for i in range(11)]
print([round(v, 3) for v in samples])
assert max(samples) > end
assert abs(samples[-1] - end) < 1e-9
```

```text
端点断言通过：三条曲线都是 0->0、1->1
0.5 0.685
True True
[1.0, 0.993, 0.991, 0.995, 1.014, 1.06, 1.094, 1.107, 1.109, 1.106, 1.1]
```

ease-out 半程时间走了 68.5% 的路程；弹跳曲线的 scale 先缩到 0.991（低于起点，"下蹲"），再冲到 1.109（超过终点），最后精确落回 1.1——端点承诺不受过冲影响。

**边界与常见误解**：控制点 x 超出 [0,1] 会让整条时间函数非法（回退为 ease），而不是"更夸张"；y 越界合法，但属性自身是否允许越界值是另一回事——scale 可以过冲，opacity 会在 0–1 处被钳制。过渡中途反向（鼠标移开）时规范定义了 reversing 行为：按当前位置缩短时长折返，而不是从头再来。别把 ease-in 读成"启动快"：in 是慢进、out 是慢出。`@starting-style` 与 `transition-behavior: allow-discrete` 是较新的标准，正在放开"入场动画"的限制，用前查兼容性。插值公式与端点保证是规范承诺；帧调度与重定目标的细节属于实现。

**对应基础知识**：本节 7.1 的四属性是过渡的参数面，7.2 的缓动表与 7.3 的弹跳按钮是本块曲线的应用；"transition 不生效"见本章"本周常见错误"表；关键帧动画把同一套插值机制拆成多段，见下一节的原理深挖 5；每帧回调的执行时机见 [W06-DOM与事件](../02-JavaScript-从零到源码/W06-DOM与事件.md) 的原理深挖 6。

<!-- /course-supplement -->

## 八、@keyframes 关键帧动画

> transition 只能管"两点之间"。复杂动画用 @keyframes。

### 8.1 基础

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

### 8.2 全部属性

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

### 8.3 案例：加载旋转图标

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

---

<!-- course-supplement: 八、@keyframes 关键帧动画 -->
### 原理深挖 5 · 关键帧动画：分段插值与 fill-mode 的语义

**问题**：动画播完的一瞬间为什么会"弹回"原样？给 `animation` 写了 `ease`，0%→50%→100% 的弹跳为什么在中点"顿"一下——缓动不是作用于整个动画吗？`alternate` 到底把什么反了过来？

**机制推导**：`@keyframes` 存的是一张"进度→值"的关键帧表。播放时浏览器把已用时间换算成整体进度（0 到 1），找到进度落在哪两个相邻关键帧之间，算出**段内局部进度**，再在两帧的值之间插值。关键规则：`animation-timing-function` 作用于**每一段的局部进度**，不是整体进度——于是 ease 让每段各自慢-快-慢：减速停到 50%，再重新加速，形成弹跳的"顿挫"。想全程匀速就用 linear。这与上一节 transition 是同一台插值引擎，只是两个端点换成了一张关键帧表。

迭代与填充是两套独立语义。`alternate` 让奇数次迭代的整体进度反向（取 1−p），动画倒着播，缓动曲线也按规范随之镜像。`animation-fill-mode` 决定"动画活跃期之外用什么值"：默认 `none` 表示结束后动画值不再应用，元素回到基础计算样式——最后一帧与基础样式不同，就看到回弹；`forwards` 让结束后保留最后一帧的值；`backwards` 让 delay 期间提前应用第一帧；`both` 两者兼得。注意 forwards 的"保留"是动画值持续覆盖普通声明，并不是把值写进了元素的样式。

**对照实验**：用 Python 模拟关键帧采样、分段缓动、fill-mode 与 alternate 反向。这是机制模拟，浏览器行为以 CSS 规范/MDN 为准。

```python
# 机制模拟：关键帧采样、分段缓动与 fill-mode，浏览器行为以 CSS 规范/MDN 为准
bounce = [(0.0, 0), (0.5, -30), (1.0, 0)]   # translateY(px)
rise = [(0.0, 0), (1.0, -30)]

def sample(progress, keyframes, easing=lambda p: p):
    for (t0, v0), (t1, v1) in zip(keyframes, keyframes[1:]):
        if progress <= t1:
            local = (progress - t0) / (t1 - t0)    # 段内局部进度
            return v0 + (v1 - v0) * easing(local)  # 缓动作用于每一段内部
    return keyframes[-1][1]

print(sample(0.25, bounce), sample(0.75, bounce))
assert sample(0.25, bounce) == -15 and sample(0.75, bounce) == -15

ease = lambda p: p * p * (3 - 2 * p)               # 用 smoothstep 近似"慢-快-慢"
print(round(sample(0.25, bounce, ease), 3), round(sample(0.125, bounce, ease), 3))
assert sample(0.25, bounce, ease) == -15.0         # 段中点仍是中点
assert sample(0.125, bounce, ease) != -7.5         # 但段内四分之一点不再是线性值

# fill-mode：动画结束后，none 回到基础值，forwards 保留最后一帧
base = 0
def after_end(fill_mode, last):
    return last if fill_mode in ("forwards", "both") else base

print(after_end("none", rise[-1][1]), after_end("forwards", rise[-1][1]))
assert after_end("none", rise[-1][1]) == 0
assert after_end("forwards", rise[-1][1]) == -30

# alternate：第 2 次迭代（奇数轮）整体进度反向
p = 1 - 0.25
print(sample(p, rise))
assert sample(p, rise) == -22.5
```

```text
-15.0 -15.0
-15.0 -4.688
0 -30
-22.5
```

线性采样两段的中点都是 -15；加分段缓动后段中点不变、段内四分之一点从线性的 -7.5 偏到 -4.688（起步慢）；结束后 none 回 0、forwards 留 -30；第 2 次迭代走到 25% 时间等于正向 75% 的位置。

**边界与常见误解**：缺 0% 或 100% 关键帧时，浏览器用基础计算样式自动补齐，所以"只写 50%"合法。最大的误解是把 forwards 读成"停在最后一帧"：时钟已正常走完，只是值继续应用；`infinite` 永不结束，forwards 永远没机会生效，想真正定格画面用 `animation-play-state: paused`。动画值在活跃期覆盖普通作者声明（但低于 `!important`），"为什么改类名改不动颜色"常是动画还在应用值。关键帧插值与 fill 语义是规范承诺；能否 off-main-thread 合成优化是实现细节。

**对应基础知识**：本节 8.1 的 bounce 示例是本块的采样对象，8.2 的属性清单是参数面，8.3 的 spinner 是 linear+infinite 的组合；"动画结束后回弹"见本章"本周常见错误"表；两点插值与进度映射见上一节的原理深挖 4；13.3 的滚动驱动动画只是把时间时钟换成滚动进度，采样机制不变。

<!-- /course-supplement -->

## 九、滤镜 filter

### 9.1 基础滤镜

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

### 9.2 backdrop-filter（毛玻璃）

```css
.glass {
  background: rgba(255, 255, 255, 0.3);
  backdrop-filter: blur(20px);    /* 给元素**后面**的内容模糊 */
  border: 1px solid rgba(255,255,255,0.4);
  border-radius: 16px;
}
```

iOS 风格毛玻璃效果一行搞定。

---

## 十、渐变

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

---

## 十一、阴影

### 11.1 box-shadow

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

### 11.2 text-shadow

```css
text-shadow:
  0 1px 0 #ccc,
  0 2px 0 #c9c9c9,
  0 5px 10px rgba(0,0,0,.3);
```

---

## 十二、其他黑科技

### 12.1 clip-path 剪切

```css
.triangle { clip-path: polygon(50% 0, 100% 100%, 0 100%); }
.circle   { clip-path: circle(50%); }
.diamond  { clip-path: polygon(50% 0, 100% 50%, 50% 100%, 0 50%); }
```

可视化：https://bennettfeely.com/clippy

### 12.2 mix-blend-mode

```css
.text-overlay {
  mix-blend-mode: difference;  /* 像 PS 的"差值"图层 */
  color: white;
}
```

### 12.3 scroll-snap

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

---

## 十三、本周大实战

### 13.1 纯 CSS 模态框（无 JS）

利用 `:target` 伪类：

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

### 13.2 Apple 风格按钮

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
  transition: all .25s;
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

### 13.3 滚动驱动动画（@scroll-timeline）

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

---

## ✅ 周末 Checklist

- [ ] 用 CSS 变量替换写死的颜色
- [ ] 实现暗黑模式 + 平滑过渡
- [ ] 用 :has() 写过 1 次父选择器
- [ ] 写过 @keyframes 动画
- [ ] 知道 transform 比 left/top 性能好
- [ ] 实现过纯 CSS 模态框/手风琴
- [ ] 知道毛玻璃怎么写

## 🐛 本周常见错误

| 现象 | 原因 | 解决 |
|------|------|------|
| 动画卡顿 | 用了 left/top/width 触发 layout | 改用 transform/opacity |
| transition 不生效 | 起点没值（如 display:none → block） | 用 opacity + visibility 替代 |
| transform 不生效 | 用在 inline 元素 | 改为 inline-block 或 block |
| 暗黑模式闪一下白屏 | JS 后才设置 | 头部内联脚本读 localStorage |
| backdrop-filter 没效果 | 父元素背景不透明 | 设半透明背景或祖先无 overflow |
| 动画结束后回弹 | 默认 animation-fill-mode: none | 加 `forwards` |

## 📚 资源

- 动画灵感：https://animista.net
- 缓动可视化：https://easings.net
- clip-path 工具：https://bennettfeely.com/clippy
- CSS-Tricks：https://css-tricks.com
- 渐变生成：https://cssgradient.io

下周用工具加速：Tailwind！
