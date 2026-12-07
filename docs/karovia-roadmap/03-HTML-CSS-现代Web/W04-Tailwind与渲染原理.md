# W04 · Tailwind 与渲染原理

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W04-Tailwind%E4%B8%8E%E6%B8%B2%E6%9F%93%E5%8E%9F%E7%90%86.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

> 学习目标：用 Tailwind 一天写完一周的页面 + 看懂浏览器是怎么把 HTML 变成像素的。

---

## 原理主线（先读这里）

本章 5 个原理深挖按 3 个阶段递进：先理解原子类与移动优先的生成模型，再下潜到渲染管线与失效传播，最后处理字体这类外部资源的加载决策。

| 阶段 | 回答的问题 | 深挖（建议阅读顺序） |
| --- | --- | --- |
| 1 生成模型 | 原子类为什么省体积，断点为什么是叠加？ | [原子类与 JIT：CSS 体积为什么随类名种类而不是页面数增长](#原理深挖-1--原子类与-jitcss-体积为什么随类名种类而不是页面数增长) → [移动优先：min-width 是"叠加"而非"切换"，靠源码顺序定胜负](#原理深挖-2--移动优先min-width-是叠加而非切换靠源码顺序定胜负) |
| 2 渲染管线 | 像素怎样被合成，改动为什么会传播？ | [渲染管线：两棵树合成像素，CSS 为什么阻塞首屏](#原理深挖-3--渲染管线两棵树合成像素css-为什么阻塞首屏) → [失效传播：改 width 为什么比改 transform 贵](#原理深挖-4--失效传播改-width-为什么比改-transform-贵) |
| 3 资源加载 | 字体没到时先显示什么？ | [font-display：三段时间线决定"空白、闪烁还是放弃"](#原理深挖-5--font-display三段时间线决定空白闪烁还是放弃) |

深挖 3 的管线是深挖 4 的坐标系：重排、重绘、合成对应管线的不同阶段，代价依次降低。深挖 1–2 是 Tailwind 的生成侧，深挖 5 则是"下载侧"的同一权衡——让用户先看到内容，还是等最好的结果。

---

## 一、为什么用 Tailwind？

### 1.1 痛点

写普通 CSS 的真实日常：

```html
<button class="primary-btn">提交</button>
```

```css
.primary-btn { ... 20 行 ... }
.primary-btn:hover { ... }
@media (min-width: 768px) { .primary-btn { ... } }
```

**问题**：
- 起类名累（`.card-header-title-wrapper-inner`）
- CSS 文件越写越大
- 改一处怕影响别处
- 不同人写出"五种按钮"

### 1.2 Tailwind 的解决方案

```html
<button class="px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-md md:px-6">
  提交
</button>
```

**0 行 CSS**，直接在 HTML 里组合**工具类**（utility-first）。

| 对比 | 传统 CSS | Tailwind |
|------|---------|----------|
| 起名 | 想很久 | 不需要 |
| 改样式 | 跳两个文件 | 改一行 |
| 删除组件 | CSS 残留 | HTML 删掉就完事 |
| 包大小 | 越写越大 | PurgeCSS 只打包用到的 |

> 你担心的"HTML 太长"在 VS Code 里有自动折行 + Tailwind 智能提示，写起来比传统 CSS 快 3 倍。

---

<!-- course-supplement: 一、为什么用 Tailwind？ -->
### 原理深挖 1 · 原子类与 JIT：CSS 体积为什么随类名种类而不是页面数增长

**问题**：传统 CSS 每写一个组件就多一个类名，样式表随项目越滚越大；Tailwind 把同一批 `p-4`、`bg-white` 用在成千上万个元素上，为什么产出的 CSS 反而小？表格里那句"PurgeCSS 只打包用到的"背后到底发生了什么？

**机制推导**：传统类名是"一个组件一个名字"：`.card-header` 和 `.profile-header` 声明几乎相同，但名字不同就各占一条规则，CSS 体积随组件数近似线性增长；而且不敢删——没人能证明某个类名没在别处使用，死规则只增不减。原子类（一个类名只封装一条声明）把粒度拆到最小，类名来自封闭的设计刻度：间距 1–16 档、颜色 50–900 档。页面再多，也是从同一份词表里取词组合，于是 CSS 体积只取决于"用到了多少种不同的类名"，与页面数无关——词表取完，体积就封顶。

但把整份词表都生成规则仍然很大，所以 JIT（按需即时生成）引擎把方向反过来：构建时把 content 配置里的源码文件当纯文本扫描，提取候选字符串，只为真正命中的类名生成规则。两点要注意：它发生在构建期而不是运行期，浏览器拿到的仍是普通 CSS；扫描器不懂 JS 语法，只认完整字符串，`bg-${color}-500` 这种动态拼接在源码里只留下 `bg-` 之类碎片，永远命中不了，样式会静默失效。

**对照实验**：用 Python 模拟"封闭词表 + 文本扫描 + 按需生成"，对比两种写法的规则数增长曲线，再验证动态拼接为什么命中为零。这是机制模拟，真实扫描与生成规则以 Tailwind 官方文档为准。

```python
# 机制模拟：简化的 Tailwind JIT"扫描源码 → 按需生成"，真实行为以 Tailwind 官方文档为准
import re

# 封闭的原子类词表（简化）：间距 8 档 + 2 个颜色 + 2 个圆角
VOCAB = {f"p-{i}" for i in range(1, 9)} | {"bg-blue-500", "bg-white", "rounded-md", "rounded-lg"}

def traditional_pages(n):
    # 传统写法：每个组件起一个新类名，一个类名对应一条新规则
    return [f'<div class="card-{i}">内容</div>' for i in range(n)]

def utility_pages(n):
    # 原子类：所有页面复用同一小组类名
    return ['<div class="p-4 bg-white rounded-md">内容</div>'] * n

def jit_scan(sources):
    used = set()
    for text in sources:
        for token in re.findall(r"[A-Za-z0-9_-]+", text):
            if token in VOCAB:
                used.add(token)
    return used

for n in (1, 10, 100):
    trad_rules = n  # 每个类名一条规则，体积随组件数线性增长
    util_rules = len(jit_scan(utility_pages(n)))
    print(f"{n:>3} 页: 传统 {trad_rules:>3} 条规则 | 原子类 {util_rules} 条规则")
    assert trad_rules == n and util_rules == 3

# 动态拼接：扫描器只认完整字符串，源码里只剩碎片，一个类名都命中不了
dynamic_source = ['btn.className = "bg-" + color + "-500";']
print("动态拼接命中:", sorted(jit_scan(dynamic_source)))
assert jit_scan(dynamic_source) == set()
```

```text
  1 页: 传统   1 条规则 | 原子类 3 条规则
 10 页: 传统  10 条规则 | 原子类 3 条规则
100 页: 传统 100 条规则 | 原子类 3 条规则
动态拼接命中: []
```

传统规则数随页面数从 1 涨到 100，原子类始终 3 条——增长曲线的形状完全不同；动态拼接的源码命中零个类名，这是"类名不生效"的另一大常见原因（本周错误表里列的 content 没配是其一）。

**边界与常见误解**："HTML 变长 = 传输变大"是误解：类名大量重复，gzip/Brotli 对重复字符串压缩率极高，总体积通常反而更小。扫描是文本级的，注释或字符串里出现的完整类名也会被生成，这是"幽灵规则"的来源；反过来可以用 safelist 强制保留扫不到的类名。表格里的"PurgeCSS"是 v2 时代"先生成全量再删未用"的旧机制，v3+ 默认 JIT 按需生成，v4 进一步自动探测内容——机制细节随版本演进，以官方文档为准。第十五节的 CDN 脚本是运行期 JIT，只适合原型试玩，不适合生产。

**对应基础知识**：本节 1.2 的对比表是本块的结论版；封闭词表来自第三节的间距刻度与 3.2 的颜色档位；第六节的任意值是 JIT 对"词表之外"的按需生成；第八节 @apply 是把原子类重新组合回组件类；想实测"到底用了多少 CSS"，用第十四节的 Coverage 面板。

<!-- /course-supplement -->

## 二、安装与配置

### 2.1 Vite 项目

```bash
npm create vite@latest my-app
cd my-app
npm install
npm install -D tailwindcss@latest @tailwindcss/vite
```

`vite.config.js`：

```js
import { defineConfig } from 'vite';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [tailwindcss()],
});
```

`src/index.css`：

```css
@import "tailwindcss";
```

`src/main.js`：

```js
import './index.css';
```

完成！`npm run dev` 启动。

### 2.2 验证

```html
<h1 class="text-3xl font-bold text-blue-600">Hello Tailwind</h1>
```

如果字大、加粗、蓝色，就成了。

---

## 三、工具类思维

### 3.1 间距类（spacing）

每个数字 = `0.25rem` = `4px`。

```html
<div class="p-4">    <!-- padding: 16px -->
<div class="px-6">   <!-- padding-left/right: 24px -->
<div class="py-2">   <!-- padding-top/bottom: 8px -->
<div class="m-8">    <!-- margin: 32px -->
<div class="mt-auto"><!-- margin-top: auto -->
```

| 数字 | 像素 |
|------|------|
| 1 | 4 |
| 2 | 8 |
| 4 | 16 |
| 6 | 24 |
| 8 | 32 |
| 12 | 48 |
| 16 | 64 |

### 3.2 颜色

```html
<div class="bg-blue-500 text-white">
<div class="text-red-600">
<div class="border border-gray-300">
```

每种颜色有 50/100/200/.../900 共 11 档（数字越大越深）。

### 3.3 排版

```html
<p class="text-sm">小字</p>
<p class="text-base">正常</p>
<p class="text-lg">大字</p>
<p class="text-2xl font-bold">大标题</p>
<p class="leading-relaxed tracking-wide">行高与字距</p>
```

### 3.4 Flex / Grid 速写

```html
<!-- flex 居中 -->
<div class="flex items-center justify-center h-screen">

<!-- 网格 -->
<div class="grid grid-cols-3 gap-4">

<!-- 自适应 -->
<div class="grid grid-cols-[repeat(auto-fit,minmax(240px,1fr))] gap-4">
```

---

## 四、响应式

加前缀切换断点：

```html
<div class="text-sm md:text-base lg:text-lg">
  小屏小字 → 中屏正常 → 大屏更大
</div>

<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
  <!-- 手机 1 列、平板 2 列、桌面 4 列 -->
</div>
```

| 前缀 | 起始宽度 |
|------|---------|
| 默认 | 0+ (移动) |
| `sm:` | 640px |
| `md:` | 768px |
| `lg:` | 1024px |
| `xl:` | 1280px |
| `2xl:` | 1536px |

**移动优先**：默认是手机样式，加前缀往大屏覆盖。

---

<!-- course-supplement: 四、响应式 -->
### 原理深挖 2 · 移动优先：min-width 是"叠加"而非"切换"，靠源码顺序定胜负

**问题**：`text-sm md:text-base lg:text-lg` 三个类同时挂在一个元素上，屏幕变宽时字号逐级变大。既然三个类都在，浏览器怎么知道该听谁的？为什么默认样式对应最小屏、加前缀反而对应更大屏，而不是反过来？

**机制推导**：关键在断点前缀编译成什么。`md:text-base` 生成的是 `@media (min-width: 768px) { .md\:text-base { font-size: ... } }`。min-width 的语义是"视口 ≥ 768px 时这条规则生效"，是一个下界而非区间。于是在 1200px 的屏幕上，无条件的 `text-sm`、`md:`（≥768）、`lg:`（≥1024）三条规则同时命中——它们不是互斥切换，而是层层叠加。三条都命中时，谁的优先级高？媒体查询本身不增加选择器优先级（specificity），三个类都是单类选择器，优先级完全相同。CSS 层叠规则规定：优先级相同时，源码里靠后的规则胜出。

这就解释了移动优先为什么成立：Tailwind 生成 CSS 时把断点从小到大排列，无前缀的基础规则在最前，`sm/md/lg/xl` 依次靠后。屏幕越宽，命中的规则越多，而越靠后（越大断点）的规则越晚出现、越胜出，于是大屏样式自然覆盖小屏。反过来若把默认设成大屏、用 max-width 往小屏改，就得保证小屏规则排在后面，心智负担更大。所以"移动优先"不是审美偏好，而是"min-width 叠加 + 源码顺序定胜负"这套机制下最省心的排列方向。

**对照实验**：用 Python 模拟层叠裁决——先按 min-width 筛出命中规则，再按 (优先级, 源码顺序) 取最大者，验证三种宽度下的字号，并反证"顺序颠倒会翻盘"。这是机制模拟，浏览器行为以 CSS 层叠规范/MDN 为准。

```python
# 机制模拟：简化的层叠裁决（匹配 → 优先级 → 源码顺序），浏览器行为以 CSS 规范/MDN 为准
BREAKPOINTS = {"": 0, "md": 768, "lg": 1024}          # 默认无前缀 = 无条件生效
SIZES = {"text-sm": "14px", "text-base": "16px", "text-lg": "18px"}
PREFIX_CLASS = {"": "text-sm", "md": "text-base", "lg": "text-lg"}

def stylesheet():
    # Tailwind 按断点升序排列规则；媒体查询不增加优先级，三条都是单类选择器
    rules = []
    for order, (prefix, min_width) in enumerate(sorted(BREAKPOINTS.items(), key=lambda kv: kv[1])):
        rules.append({"min_width": min_width, "specificity": 1,
                      "order": order, "value": SIZES[PREFIX_CLASS[prefix]]})
    return rules

def resolve(rules, viewport):
    matched = [r for r in rules if viewport >= r["min_width"]]  # min-width：该宽度及以上都命中
    winner = max(matched, key=lambda r: (r["specificity"], r["order"]))
    return winner["value"]

rules = stylesheet()
for width in (375, 800, 1200):
    print(width, "px ->", resolve(rules, width))
assert resolve(rules, 375) == "14px"
assert resolve(rules, 800) == "16px"
assert resolve(rules, 1200) == "18px"

# 反证：把 lg 规则挪到 md 之前，1200px 反而解析成 md 的值——胜负由顺序决定
bad = [dict(r) for r in rules]
bad[1]["order"], bad[2]["order"] = bad[2]["order"], bad[1]["order"]
print("1200 px（顺序颠倒）->", resolve(bad, 1200))
assert resolve(bad, 1200) == "16px"
```

```text
375 px -> 14px
800 px -> 16px
1200 px -> 18px
1200 px（顺序颠倒）-> 16px
```

375px 只命中基础规则得 14px；800px 命中基础与 md，md 靠后胜出得 16px；1200px 三条全中，lg 最靠后得 18px。把 lg 与 md 的顺序对调，1200px 立刻翻盘成 16px——证明决定胜负的是源码顺序，不是前缀名字本身。

**边界与常见误解**：min-width 是下界，所以 `md:` 在 1200px 仍然生效，只是被更靠后的 `lg:` 盖住——别以为"大屏就只剩 lg 规则"。断点值是 Tailwind 默认主题（可改），不是 CSS 规范；媒体查询不提升优先级也是规范行为，若手写 CSS 给某条加了更高优先级选择器，顺序就不再是唯一裁决依据。`grid-cols-1 md:grid-cols-2` 同理：列数变化也是叠加覆盖，不是互斥分支。想按容器而非视口响应要用容器查询（container query），那是另一套机制，别和视口断点混为一谈。

**对应基础知识**：本节断点表与"移动优先"提示是本块的结论版；层叠、优先级与源码顺序的完整规则见 [W02-CSS基础与Flex-Grid](W02-CSS基础与Flex-Grid.md)；`grid-cols` 背后的网格轨道见本章第三节 3.4；这些断点类同样由 JIT 扫描生成，机制见第一节原理深挖 1。

<!-- /course-supplement -->

## 五、状态前缀

```html
<button class="bg-blue-500 hover:bg-blue-600 active:bg-blue-700 focus:ring-2">
  按钮
</button>

<input class="border border-gray-300 focus:border-blue-500 invalid:border-red-500">

<!-- 暗黑模式 -->
<div class="bg-white dark:bg-gray-900 text-black dark:text-white">
```

| 前缀 | 含义 |
|------|------|
| `hover:` | 鼠标悬停 |
| `focus:` | 聚焦 |
| `active:` | 按下 |
| `disabled:` | 禁用 |
| `dark:` | 暗黑模式 |
| `group-hover:` | 父元素 hover 时子元素生效 |
| `peer-checked:` | 兄弟勾选时生效 |

---

## 六、任意值

类没覆盖到的尺寸用方括号写：

```html
<div class="w-[317px] h-[42vh] top-[12.5%]">
<div class="bg-[#1a73e8]">
<div class="grid-cols-[200px_1fr_120px]">
```

任何 CSS 值都能塞进 `[]`。

---

## 七、自定义主题

`tailwind.config.js`：

```js
export default {
  theme: {
    extend: {
      colors: {
        brand: {
          50:  '#eff6ff',
          500: '#2563eb',
          900: '#1e3a8a',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui'],
      },
      borderRadius: {
        '4xl': '2rem',
      },
    },
  },
};
```

之后就能用 `bg-brand-500`、`rounded-4xl`。

---

## 八、组件抽离 @apply

如果一组类反复用，抽出来：

```css
@layer components {
  .btn-primary {
    @apply px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-md;
  }
}
```

```html
<button class="btn-primary">提交</button>
```

> 但建议**先组件化（React 组件）**而不是抽 CSS 类，更现代化。

---

## 九、shadcn/ui 简介

> 不是传统组件库，而是"复制粘贴的组件源码"。基于 Tailwind + Radix UI。

```bash
npx shadcn@latest init
npx shadcn@latest add button card dialog input
```

它把组件源码**复制到你项目里**（`components/ui/button.tsx`），你想改就改，不依赖远程包。

特点：
- 完全可定制
- 可访问性内置
- 设计精致
- 配合 Next.js 极佳

业内 2025 年最流行的组件方案。

---

## 十、浏览器渲染管线

### 10.1 全图

```
HTML 文本
   │
   ▼
[解析] ──→ DOM 树（Document Object Model）
   │
CSS 文本
   │
   ▼
[解析] ──→ CSSOM 树（CSS Object Model）
   │
   ▼
[合成] ──→ Render Tree（渲染树）
   │
   ▼
[Layout 布局] —— 计算每个元素的大小、位置
   │
   ▼
[Paint 绘制] —— 把元素画成像素
   │
   ▼
[Composite 合成] —— 把多层叠加输出到屏幕
```

### 10.2 关键渲染路径优化

1. **CSS 是渲染阻塞资源**：`<link rel="stylesheet">` 不下载完不渲染
   - 把首屏 CSS 内联在 `<head>`（Critical CSS）
   - 非首屏 CSS 用 `media="print"` + JS 动态切换

2. **JS 默认阻塞解析**：用 `defer` 或 `async`
   ```html
   <script src="app.js" defer></script>
   ```

3. **预加载关键资源**：
   ```html
   <link rel="preload" href="font.woff2" as="font" crossorigin>
   ```

---

<!-- course-supplement: 十、浏览器渲染管线 -->
### 原理深挖 3 · 渲染管线：两棵树合成像素，CSS 为什么阻塞首屏

**问题**：HTML 已经下载到了，为什么浏览器非要等 CSS 下载完才肯显示内容？DOM 树和 CSSOM 各管什么？为什么再加一个同步 `<script>`，首屏会慢上加慢？

**机制推导**：渲染管线是一条有依赖关系的流水线。HTML 解析器边读字节边建 DOM 树；CSS 解析成 CSSOM（CSS Object Model，样式规则的对象表示）；两棵树合成渲染树——每个可见节点带上算好的样式，`display: none` 的节点不进渲染树。布局（layout）从根节点出发计算每个节点的几何：子元素宽度可能依赖父元素，父元素高度又可能被子元素撑开，所以几何是约束传播而不是逐节点独立查表。绘制（paint）把节点填成像素，合成（composite）把各层按顺序叠起来输出到屏幕。

CSS 为什么阻塞渲染？因为 CSSOM 不完整时，任何节点的最终样式都无法确定，先渲染再改会造成无样式内容闪烁（FOUC，flash of unstyled content），所以浏览器把首次渲染推迟到 CSSOM 就绪。注意阻塞的边界：CSS 阻塞的是渲染，不是 HTML 的下载与解析。但同步 JS 会把两者连起来：脚本可能读样式、改 CSSOM，规范因此要求经典脚本等它前面的样式表加载完才执行；解析器停在脚本标签处干等，"CSS 慢"就传导成"DOM 慢"，形成双重阻塞。`defer` 把执行推迟到解析完成之后、下载仍并行；`async` 下载并行但下完立即执行，多个脚本不保证顺序。把首屏必需的关键 CSS（Critical CSS）内联进 `<head>`，CSSOM 在第 0 时刻就绪，首屏就不再等完整样式表。

**对照实验**：用依赖关系计算四种配置下"首次渲染时刻"：同步脚本要等 CSSOM 与 JS 下载，defer 不等，内联 CSS 让 CSSOM 立即就绪。这是机制模拟（真实浏览器增量渲染，此处按整页简化），行为以 HTML 规范/MDN 为准。

```python
# 机制模拟：简化的关键路径依赖计算（真实浏览器增量渲染，此处按整页简化），行为以 HTML 规范/MDN 为准
HTML_PARSE = 10   # 解析完整个 HTML 需要的 tick
SCRIPT_AT = 5     # 同步脚本位于解析第 5 tick 处
JS_DOWNLOAD = 15  # JS 下载所需 tick（与解析并行）
JS_EXEC = 5       # JS 执行所需 tick
CSS_DOWNLOAD = 30 # 外链 CSS 下载所需 tick

def first_paint(css_inline, script):
    css_ready = 0 if css_inline else CSS_DOWNLOAD  # 内联关键 CSS：CSSOM 立即就绪
    if script == "sync":
        # 解析器停在脚本处：等 CSSOM 就绪 + JS 下载完才执行，执行完才继续解析
        exec_end = max(SCRIPT_AT, css_ready, JS_DOWNLOAD) + JS_EXEC
        dom_done = exec_end + (HTML_PARSE - SCRIPT_AT)
    else:  # defer：不阻塞解析，DOM 完成后才执行
        dom_done = HTML_PARSE
    return max(dom_done, css_ready)  # 首次渲染需要 DOM 与 CSSOM 都就绪

cases = [("阻塞 CSS + 同步 JS", False, "sync"),
         ("阻塞 CSS + defer JS", False, "defer"),
         ("内联关键 CSS + 同步 JS", True, "sync"),
         ("内联关键 CSS + defer JS", True, "defer")]
for name, inline, script in cases:
    print(f"{name}: 首渲染第 {first_paint(inline, script)} tick")
assert first_paint(False, "sync") == 40
assert first_paint(False, "defer") == 30
assert first_paint(True, "sync") == 25
assert first_paint(True, "defer") == 10
```

```text
阻塞 CSS + 同步 JS: 首渲染第 40 tick
阻塞 CSS + defer JS: 首渲染第 30 tick
内联关键 CSS + 同步 JS: 首渲染第 25 tick
内联关键 CSS + defer JS: 首渲染第 10 tick
```

阻塞 CSS + 同步 JS 要 40 tick 才首渲染：脚本把 CSS 的等待传导进了 DOM。换 defer 省 10 tick；内联关键 CSS + defer 只要 10 tick——依赖链被剪到最短，这就是 10.2 三条优化的机制来源。

**边界与常见误解**：实验是"整页"简化，真实浏览器增量渲染，已解析的部分可以先显示，不必等完整 DOM，tick 数不要当成真实耗时。`display: none` 不进渲染树，但 `visibility: hidden` 进——它占位只是不画，两种"看不见"发生在不同阶段。媒体查询不匹配的样式表（如 `media="print"`）不阻塞渲染，这正是 10.2 动态切换技巧的原理。"CSSOM 就绪才能首渲染"是规范级承诺，增量渲染的具体粒度是实现细节，以 MDN 渲染性能文档为准。

**对应基础知识**：本节 10.1 的全图与 10.2 的三条优化是本块的结论版；每个属性改动会失效哪些阶段，见第十一节原理深挖 4；读几何引发强制重排与 rAF 帧调度见 [W06-DOM与事件](../02-JavaScript-从零到源码/W06-DOM与事件.md) 的原理深挖 6；字体是另一种影响首屏的资源，见第十二节原理深挖 5。

<!-- /course-supplement -->

## 十一、重排 / 重绘 / 合成

| 阶段 | 触发什么 | 性能 |
|------|----------|------|
| **Layout（重排 reflow）** | 元素大小、位置、文档结构变化 | 💸 最贵 |
| **Paint（重绘 repaint）** | 颜色、阴影、可见性变化 | 中等 |
| **Composite（合成）** | transform / opacity 变化 | ⚡ 最便宜 |

### 11.1 触发清单

**触发 Layout（避免高频）**：
- `width / height / margin / padding`
- `top / left / right / bottom`
- `display / position`
- `font-size`

**只触发 Paint**：
- `color / background-color`
- `box-shadow / border-radius`
- `visibility`

**只触发 Composite**（GPU 加速）：
- `transform`
- `opacity`
- `filter`

### 11.2 性能口诀

> 动画用 `transform` 和 `opacity`，永远别用 `top/left`。

❌ 卡顿写法：
```css
@keyframes move {
  to { left: 200px; }   /* 每帧重排 */
}
```

✅ 流畅写法：
```css
@keyframes move {
  to { transform: translateX(200px); }   /* 只合成 */
}
```

### 11.3 will-change 提示

```css
.animated {
  will-change: transform;  /* 预告浏览器：我要动了，提前准备 GPU 层 */
}
```

⚠️ 只在**真要动的元素**用，滥用反而吃内存。

---

<!-- course-supplement: 十一、重排 / 重绘 / 合成 -->
### 原理深挖 4 · 失效传播：改 width 为什么比改 transform 贵

**问题**：同样是把元素移动 200px，用 `left` 做动画会卡，用 `transform` 就流畅。浏览器是怎么决定"这次改动要重做哪些阶段"的？"只触发合成"到底省掉了什么？

**机制推导**：管线的阶段是一条单向依赖链：样式 → 布局 → 绘制 → 合成，下游产物建立在上游结果之上。改一个属性时，浏览器把它影响到的最早阶段标记为脏（失效），该阶段及其下游全部重做——这就是失效传播。`width`/`left` 改变几何，而几何是约束传播：兄弟可能被挤开、父元素可能被撑大，所以布局、绘制、合成三个阶段全跑。`color` 不改几何只改像素内容，从绘制开始重做。`transform` 和 `opacity` 特殊：它们既不改布局盒（元素在文档里占的位置大小不变），也不改层里已画好的位图，只是告诉合成器"把这张现成纹理挪个位置/调个透明度"，于是只剩合成一步。

再深一层：合成可以跑在合成器线程上，独立于执行 JS 的主线程。就算主线程被长任务卡住，transform 动画照样能逐帧输出——这才是"流畅"的完整原因，不只是"少跑两个阶段"。前提是元素被提升为独立图层、位图作为纹理缓存好；`will-change: transform` 就是提前向浏览器申请这层准备。图层位图占显存/内存，把整页元素都提升反而灾难，这正是 11.3"滥用吃内存"的机制来源。

**对照实验**：用计数器模拟失效传播：任何改动都重算样式，再从最早受影响阶段起逐级计数，对比 60 帧动画下不同属性的阶段开销。这是机制模拟，真实触发条件以 CSS 规范/MDN（css-triggers）为准。

```python
# 机制模拟：渲染管线失效传播计数器，真实触发条件以 CSS 规范/MDN（css-triggers）为准
STAGES = ["style", "layout", "paint", "composite"]
AFFECTS = {"left": "layout", "width": "layout", "font-size": "layout",
           "color": "paint", "box-shadow": "paint",
           "transform": "composite", "opacity": "composite"}

class Pipeline:
    def __init__(self):
        self.counts = dict.fromkeys(STAGES, 0)
    def change(self, prop):
        start = STAGES.index(AFFECTS[prop])
        for i, stage in enumerate(STAGES):
            if i == 0 or i >= start:  # 样式重算总会发生；最早受影响阶段及其下游全部重做
                self.counts[stage] += 1

def animate(prop, frames=60):
    p = Pipeline()
    for _ in range(frames):
        p.change(prop)
    return p.counts

left = animate("left")
tf = animate("transform")
print("逐帧 left     :", left)
print("逐帧 transform:", tf)
assert left["layout"] == 60 and left["paint"] == 60 and left["composite"] == 60
assert tf["layout"] == 0 and tf["paint"] == 0 and tf["composite"] == 60
assert animate("color")["layout"] == 0 and animate("color")["paint"] == 60
assert animate("font-size")["layout"] == 60  # 看着像文字样式，其实动几何
```

```text
逐帧 left     : {'style': 60, 'layout': 60, 'paint': 60, 'composite': 60}
逐帧 transform: {'style': 60, 'layout': 0, 'paint': 0, 'composite': 60}
```

60 帧 left 动画：布局、绘制、合成各 60 次；transform 动画布局与绘制为零，只剩样式重算和 60 次合成；color 介于两者之间——不动几何但要重画；font-size 看着像文字样式，实际触发 60 次布局。

**边界与常见误解**：触发清单是简化模型：属性影响哪个阶段属于渲染模型，但"是否提升图层、是否走合成快路径"是实现细节——未提升层的元素改 transform 仍可能重绘，别把表格当绝对承诺，用 DevTools Performance 面板实测。"只合成 = 零成本"也是误解：图层内存与每帧合成工作依然存在。transform 不改布局盒，邻居不会为它让位——这既是它便宜的原因，也是它会盖住别人而不推开别人的原因。另外"写样式后立即读几何"会强制提前结算布局（布局抖动），批处理被打破的机制见下面对应基础知识里的 rAF 一块。

**对应基础知识**：本节 11.1 触发清单与 11.2 口诀是本块的结论版；阶段依赖链见第十节原理深挖 3；布局抖动与 rAF 帧调度见 [W06-DOM与事件](../02-JavaScript-从零到源码/W06-DOM与事件.md) 的原理深挖 6；哪些属性适合做动画见 [W03-CSS进阶与动画](W03-CSS进阶与动画.md)；几何变化引起的视觉抖动对应第十四节的 CLS 指标。

<!-- /course-supplement -->

## 十二、字体加载策略

```css
@font-face {
  font-family: 'Inter';
  src: url('inter.woff2') format('woff2');
  font-display: swap;   /* 关键 */
}
```

| font-display | 行为 |
|--------------|------|
| `auto` | 浏览器决定（可能空白 3 秒） |
| `block` | 等字体，不显示文字（最差） |
| `swap` | 先显示后备字体，加载完再换（推荐） |
| `fallback` | 稍等一下再用后备 |
| `optional` | 网慢就放弃 |

---

<!-- course-supplement: 十二、字体加载策略 -->
### 原理深挖 5 · font-display：三段时间线决定"空白、闪烁还是放弃"

**问题**：`font-display: swap` 被反复推荐，可它到底改变了什么？为什么 `block` 会让文字空白好几秒，`swap` 会先闪一下后备字体，`optional` 有时干脆不换？这些行为差异背后是不是同一套时间模型？

**机制推导**：浏览器加载 web 字体时，把时间轴切成三段。阻塞期（block period）：文字不可见，浏览器屏住呼吸等字体，赌它马上到。交换期（swap period）：等不下去了，先用后备字体（fallback，系统里现成的近似字体）把文字显示出来，字体一旦到达就替换。失败期（failure period）：彻底放弃，本次就用后备字体不再换。`font-display` 的五个取值，本质是给这三段分配不同时长：`block` 给约 3 秒阻塞期 + 无限交换期，字体慢就白屏（FOIT，flash of invisible text）；`swap` 阻塞期几乎为 0 + 无限交换期，文字立刻可见但会闪一下后备再换（FOUT，flash of unstyled text）；`fallback` 折中，约 100ms 阻塞 + 约 3 秒交换；`optional` 最激进，阻塞与交换都极短，字体没在窗口内到达就本次放弃，但字体仍会后台下载进缓存供下次用。

为什么"换字体"会引发抖动？后备字体与 web 字体的字形度量（每个字占多宽、行多高）不同，替换瞬间文本几何变化，触发第十一节的布局失效传播，周围内容被挤动，这正是 CLS 的一个来源。所以 swap 解决了"看不见"，却不自动解决"抖"——要配套度量接近的后备字体或预留空间。另一个易忽略点：字体是懒加载的，只有渲染文本真正用到某字体时才下载，还能按 unicode-range 切片，所以"声明了但没用到"的字体不占首屏带宽。

**对照实验**：用三段时间线模拟文字状态随时间的变化，对比字体 4000ms 才到达时 block/swap/optional 的不可见时长与切换时刻，再验证缓存命中（50ms）时 optional 仍能用上。这是机制模拟，时段时长是实现细节此处取近似值，行为以 CSS Fonts 规范/MDN 为准。

```python
# 机制模拟：font-display 三段时间线（时段时长是实现细节，此处取常见近似值），行为以 CSS Fonts 规范/MDN 为准
def timeline(display, arrival, total=6000):
    # 三时段：阻塞期（不可见）→ 交换期（后备字体，可换）→ 失败期（保持后备）
    block = {"block": 3000, "swap": 0, "fallback": 100, "optional": 100}[display]
    swap_end = {"block": total, "swap": total, "fallback": 3100, "optional": 100}[display]
    use_webfont = arrival <= swap_end          # 交换期结束前没到就放弃
    switch_at = max(arrival, block) if use_webfont else None
    invisible = 0
    for t in range(0, total, 100):             # 每 100ms 采样一次文字状态
        if switch_at is not None and t >= switch_at:
            state = "webfont"
        elif t < block:
            state = "invisible"
        else:
            state = "fallback"
        if state == "invisible":
            invisible += 100
    return invisible, switch_at

for display in ("block", "swap", "optional"):
    invisible, switch_at = timeline(display, arrival=4000)
    print(f"{display:>8}: 不可见 {invisible:>4}ms, 切换时刻 {switch_at}")
assert timeline("block", 4000)[0] == 3000      # FOIT：白等 3 秒
assert timeline("swap", 4000)[0] == 0          # 始终可见，4000ms 时切换
assert timeline("optional", 4000)[1] is None   # 到得太晚：本次放弃 webfont
assert timeline("optional", 50)[1] == 100      # 缓存命中够快：仍能用上
```

```text
   block: 不可见 3000ms, 切换时刻 4000
    swap: 不可见    0ms, 切换时刻 4000
optional: 不可见  100ms, 切换时刻 None
```

字体 4000ms 到达时：block 让文字不可见整整 3000ms 才换；swap 全程可见、4000ms 切换；optional 因错过极短窗口本次放弃（切换时刻 None），只不可见 100ms。而缓存命中（50ms）时 optional 在 100ms 正常切换——它不是"永远不用"，是"赶不上就这次算了"。

**边界与常见误解**：三段的具体毫秒数是浏览器实现细节，规范只给推荐范围，实验数值别当精确计时。"swap 消除了 CLS"是误解：它消除的是不可见文本，替换本身仍可能引发位移，需度量兼容的后备字体配合。"optional 等于字体白声明"也错：它是"首访用后备、再访用 web 字体"的取舍，适合非关键的装饰字体。font-display 作用于单条 @font-face，不是全局开关；preload（10.2）能让到达时刻提前，但不改变三段规则本身。

**对应基础知识**：本节 font-display 对照表是本块的结论版；换字体触发几何失效见第十一节原理深挖 4；CLS 指标定义见第十四节；preload 语法见第十节 10.2；"预留空间防抖"与第十三节给图片加 width/height 是同一思路。

<!-- /course-supplement -->

## 十三、图片优化

```html
<picture>
  <source srcset="img.avif" type="image/avif">
  <source srcset="img.webp" type="image/webp">
  <img
    src="img.jpg"
    alt="..."
    width="800"
    height="600"
    loading="lazy"
    decoding="async"
    srcset="img-400.jpg 400w, img-800.jpg 800w"
    sizes="(max-width: 600px) 100vw, 50vw"
  >
</picture>
```

**省 60%+ 流量**，**LCP 提升 30%+**。

| 格式 | 体积 | 兼容 |
|------|------|------|
| JPG | 100% | 全部 |
| WebP | 60% | 现代浏览器 |
| AVIF | 40% | 2024+ 浏览器 |

---

## 十四、Web Vitals

谷歌官方核心三指标：

| 指标 | 含义 | 优秀 |
|------|------|------|
| **LCP** | 最大内容渲染时间 | < 2.5s |
| **INP** | 交互到反馈延迟 | < 200ms |
| **CLS** | 视觉稳定度（不抖） | < 0.1 |

### 14.1 Lighthouse

Chrome DevTools → Lighthouse → 跑分。

得分组成：
- Performance 性能
- Accessibility 可访问性
- Best Practices 最佳实践
- SEO

目标：**95+ 全绿**。

### 14.2 DevTools

- **Performance** 面板：录制操作，查看哪一帧卡顿
- **Coverage** 面板：查看 CSS/JS 用了多少（删除未用代码）
- **Network** 面板：看资源加载瀑布图

---

## 十五、本周大实战

### 15.1 用 Tailwind 复刻 shadcn/ui 卡片

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>Tailwind Card</title>
<script src="https://cdn.tailwindcss.com"></script>   <!-- 临时玩用 CDN -->
</head>
<body class="bg-gray-100 min-h-screen flex items-center justify-center p-4">

<div class="max-w-sm bg-white rounded-xl shadow-lg overflow-hidden hover:shadow-2xl transition-shadow">
  <img src="https://picsum.photos/400/200" alt="" class="w-full h-48 object-cover">
  <div class="p-6">
    <span class="inline-block px-2 py-1 text-xs font-semibold text-blue-700 bg-blue-100 rounded-full">
      新品
    </span>
    <h2 class="mt-3 text-xl font-bold text-gray-900">商品标题</h2>
    <p class="mt-2 text-gray-600 text-sm leading-relaxed">
      这是一段商品描述，用来展示卡片的内容布局。
    </p>
    <div class="mt-4 flex items-center justify-between">
      <span class="text-2xl font-bold text-gray-900">¥299</span>
      <button class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors">
        立即购买
      </button>
    </div>
  </div>
</div>

</body>
</html>
```

### 15.2 性能挑战：让 Lighthouse 95+

新建一个商品列表页（10 张图 + 一段文字 + 几个按钮），跑 Lighthouse，按下面清单优化：

**Checklist**：
- [ ] 所有 `<img>` 加 `loading="lazy"` + `width`/`height`
- [ ] 用 `<picture>` 提供 WebP/AVIF
- [ ] CSS 内联首屏 critical 部分
- [ ] JS 加 `defer`
- [ ] 字体 `font-display: swap`
- [ ] 启用 GZIP/Brotli（部署后）
- [ ] 删除未使用的 CSS（Coverage 面板）
- [ ] 大图压缩到 < 200KB
- [ ] 用 `transform` 做动画
- [ ] 元素都有显式宽高（防 CLS）

跑完目标：
```
Performance:    95+
Accessibility:  100
Best Practices: 100
SEO:            100
```

---

## ✅ 周末 Checklist

- [ ] 能用 Tailwind 不查文档写完整页面
- [ ] 知道响应式前缀 sm/md/lg
- [ ] 自定义过 tailwind.config 主题
- [ ] 用过 shadcn/ui 安装组件
- [ ] 能画浏览器渲染管线流程图
- [ ] 知道哪些属性触发 layout/paint/composite
- [ ] 会读 Lighthouse 报告
- [ ] Web Vitals 三大指标背得出

## 🐛 本周常见错误

| 现象 | 原因 | 解决 |
|------|------|------|
| Tailwind 类名不生效 | content 没配 / 文件路径错 | 检查 `tailwind.config.js` 的 content |
| 生产打包巨大 | 没用 PurgeCSS | Tailwind v3+ 默认开启 |
| 暗黑模式不切换 | 没在 `<html>` 加 `class="dark"` | 用 JS 切换 |
| CLS 太高 | 图片没设 width/height | 都加上 |
| LCP > 4s | 大图没优化 / 字体阻塞 | WebP + font-display:swap |
| 动画掉帧 | 用 left/top 动画 | 改成 transform |

## 📚 资源

- Tailwind 官方：https://tailwindcss.com
- 速查：https://nerdcave.com/tailwind-cheat-sheet
- shadcn/ui：https://ui.shadcn.com
- Web Vitals：https://web.dev/vitals
- 渲染原理：https://developer.mozilla.org/zh-CN/docs/Web/Performance/How_browsers_work
- 图片压缩：https://squoosh.app
- 字体优化：https://fonts.google.com（带 `&display=swap` 参数）

---

## 🎓 第 03 章总结

恭喜！你完成了 **HTML/CSS/响应式/动画/Tailwind/性能** 的完整学习。

**你现在能做的事**：
- 写出语义化、可访问、SEO 友好的 HTML 页面
- 不查文档用 Flex/Grid 做任意布局
- 实现暗黑模式、动画、毛玻璃等现代视觉效果
- 用 Tailwind 1 小时搭出精致界面
- 把页面 Lighthouse 跑到 95+

**下一章预告**：第 04 章 React/Next.js —— 让网页变成真正的"应用"。
