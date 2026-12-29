# 40 Tailwind与渲染原理

> JavaScript 与浏览器　·　主课　·　本课焦点：判断布局开销来自哪里　·　含验收约 3 小时

## 引子 · 收到一千个字，页面也得更新一千次吗？

同一段答复，可以每来一个字就改一次文本，也可以先存起来，按帧或按段显示。前者调用次数更多，实际布局次数还要测。

**学到什么程度**　能在性能轨迹中验证一次布局优化。工具类和框架主题参数无需背诵。

**本课主线**　把 Tailwind 和浏览器渲染放在一课其实很合理：Tailwind 负责“怎么写出最终生效的 CSS”，渲染管线负责“这些 CSS 最后怎么变成屏幕像素”。理解 Tailwind 只是生成普通 CSS、而布局与绘制才真正消耗浏览器时间，工具类和性能就不再各说各话。

**阅读提示（版本与勘误）**

- Tailwind CSS v4 起改为 CSS-first 配置（`@import "tailwindcss"`、`@theme`），不再强制要求 `tailwind.config.js`；按当前官方文档版本为准。

## 第 1 步 · 页面看起来一样，中间做了多少次工作

先做一张只有答案区域的页面，准备同一段一千字的文字。第一版循环追加字符，第二版一次写入。两版都记录写入次数，先猜布局次数会不会也差一千倍。

### 案例推演 · 先预测结果，再看演示

在同一个任务内连续写入，浏览器可能一起处理。若每次写完立刻读取布局尺寸，又可能迫使它提前计算。先固定数据到达节奏，分别记录写入次数和性能轨迹中的 Layout 事件。

### 浏览器渲染管线

#### 全图

HTML 建 DOM、CSS 建 CSSOM，合成渲染树时 `display: none` 和 `<head>` 被排除，随后 Layout 算几何、Paint 画像素、Composite 合图层。这正好解释性能梯队：改 `width/top` 从 Layout 重跑（重排）最贵；改颜色跳过布局只重绘；只改 `transform/opacity` 跳过前两步直接合成最便宜。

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

#### 关键渲染路径优化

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

### 原理精讲 · 浏览器从 HTML 到像素：关键渲染路径

```text
HTML 字节 → 解码 → 词法解析 → DOM 树
                                  ├──→ Render Tree（可见节点；display:none 不进入，visibility:hidden 进入）
CSS 字节  → CSSOM 样式规则树 ─────┘
                                        ↓
                           Layout（排版：计算每个盒子几何位置与尺寸）
                                        ↓
                            Paint（绘制：填充颜色、文字、边框、阴影成绘制指令）
                                        ↓
                            Composite（合成：把分层位图按变换/透明度合成到屏幕）
```

区分四种性能开销，才不会把优化用错地方：

- **重排（Layout / Reflow）**：几何属性改变（宽高、`top/left`、字体大小、DOM 插入）触发重新计算布局。频繁在循环里“改一点 DOM 再读 `offsetWidth`”会迫使浏览器同步重排（**布局抖动 layout thrashing**）。
- **重绘（Repaint）**：外观变但几何不变（颜色、背景图），成本低于重排但仍需重画。
- **合成（Composite）**：`transform` 和 `opacity` 通常只需合成层贴图变换（不触发排版重绘），适合做动画，所以 CSS 动画优先用 `transform: translateX(...)` 而不是改 `left`。
- **脚本长任务（Long Task）**：单段 JS 跑超过 50ms 就会阻塞主线程，按钮点不动、流式文字卡顿。优化方向是拆分长任务（`scheduler.yield` / 分片调度）、减少无关组件渲染、长列表虚拟化，而不是盲目到处加 `useMemo`。

可访问性与流式输出：AI 回复区域加 `aria-live="polite"` 时要控制播报频率（不要每来一个 token 就让屏幕阅读器重读整段，可按句/段播报或提供“朗读最新回复”按钮）；审批弹窗必须支持键盘 Escape 关闭、焦点锁定与关闭后焦点回到触发按钮。

### 为什么用 Tailwind？

#### 痛点

写普通 CSS 的真实日常：

Tailwind 用原子类直接写在 HTML class 里，解决起名难、样式不敢删和按钮不一致问题。头号坑是它的类由构建时静态扫描源码生成：写 JS 模板拼接类名（如 text-颜色-500 拆开拼）扫描器拼不出完整字符串就不会生成 CSS！要按条件映射写完整的类名（对象查表或 `clsx` 列完整类名）。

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

#### Tailwind 的解决方案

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
| 包大小 | 越写越大 | 只生成用到的类（v4 自动扫描模板） |

> 你担心的"HTML 太长"在 VS Code 里有自动折行 + Tailwind 智能提示，改样式时不必在 HTML 与 CSS 两个文件间来回跳。

<details>
<summary>按需展开 · 任意值</summary>

类没覆盖到的尺寸用方括号写：

```html
<div class="w-[317px] h-[42vh] top-[12.5%]">
<div class="bg-[#1a73e8]">
<div class="grid-cols-[200px_1fr_120px]">
```

任何 CSS 值都能塞进 `[]`。

</details>

<details>
<summary>按需展开 · 图片优化</summary>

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

现代格式通常能明显减小图片体积、改善 LCP。下表比例是典型示意值，实际收益取决于原图内容与压缩参数，应以自己页面的实测（如 Lighthouse）为准。

| 格式 | 体积 | 兼容 |
|------|------|------|
| JPG | 100% | 全部 |
| WebP | 60% | 现代浏览器 |
| AVIF | 40% | 2024+ 浏览器 |

</details>

## 第 2 步 · 增加一行读取，为什么可能变慢

如果一千次写入都在同一段同步代码里完成，浏览器有机会等到最后再统一计算布局。现在让代码每次写完都追问“此刻有多高”。只要尺寸可能受影响，浏览器就可能需要提前计算。

### 重排 / 重绘 / 合成

| 阶段 | 触发什么 | 性能 |
|------|----------|------|
| **Layout（重排 reflow）** | 元素大小、位置、文档结构变化 | 💸 最贵 |
| **Paint（重绘 repaint）** | 颜色、阴影、可见性变化 | 中等 |
| **Composite（合成）** | transform / opacity 变化 | ⚡ 最便宜 |

#### 触发清单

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

#### 性能口诀

> 动画用 `transform` 和 `opacity`，永远别用 `top/left`。

❌ 卡顿写法：

左边改 `left` 每帧触发 Layout→Paint→Composite（重排重绘），右边 `transform: translateX` 直接走 GPU 图层合成跳过前两步，60fps 每帧预算只有约 16.7ms，少重排才不卡。示例细节坑：改 `left` 要求元素 position 非 `static`（静态定位改了根本不动），而 transform 不受定位方式限制。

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

#### will-change 提示

`will-change: transform` 提前把元素提升为独立 GPU 合成层，避免动画第一帧临时建层卡顿。但每个合成层都要吃显存（一个 1920×1080 RGBA 层约 8MB），几百个列表项常驻 will-change 会让显存暴涨反而更卡。只给真要动的元素用，最好动画前加、结束后移除。

```css
.animated {
  will-change: transform;  /* 预告浏览器：我要动了，提前准备 GPU 层 */
}
```

⚠️ 只在**真要动的元素**用，滥用反而吃内存。

### 机制串讲 · 渲染管线把“工具类、字体、图片、Web Vitals”串成一条链

把渲染过程沿时间排开。HTML 和 CSS 解析成 DOM 与 CSSOM → 算每个元素的最终样式 → 布局算出每个盒子的大小和坐标（重排）→ 绘制画出文字边框阴影像素（重绘）→ 合成把不同图层按顺序叠到屏幕。改颜色、透明度通常只需要重绘甚至只合成，改宽高、字体、布局位置一定会重排；JavaScript 里同步长任务一旦卡住主线程，上面这五步一步也走不了。

把后面的指标和优化手段挂到这条链上就能推出来：LCP（最大内容绘制）关心首屏大图和关键文本什么时候画出来，所以图片压缩、`next/image`、字体子集化与 `font-display: swap`（先用系统字体显示文字，字体到了再换）都是在缩短它；CLS（布局偏移）关心画面稳不稳，给图片预留 width/height 空间就是为了避免图片加载完把下面的文字顶下去；INP（交互响应）关心点击后下一次画面更新快不快，主线程别被大 JS 任务和长脚本占着。Web Vitals 不是另一张需要背的指标表，而是用户视角给这条渲染管线出的三道体检题。

### 原理推演 · 测量尺寸为什么反过来拖慢页面？

循环里先修改一张卡片的宽度，再读它的 offsetHeight。浏览器为了返回最新高度，可能要提前完成布局。若每一轮都这样交替，就很难合并工作。需要新高度时，先批量写入全部宽度，再集中读取高度。把两段实现放在相同数据量下比较 Layout 次数，并检查换行后的高度仍然正确。

让文字所在的区域有固定宽度，每次写完读取 `offsetHeight`。再试全部写完只读一次。在性能面板里分别数 Layout，比较脚本耗时和最后显示的文本。把“测量”本身也当成一个变量。

## 第 3 步 · 把页面的变化写成能复用的规则

先列出容器宽度、间距、长词换行、加载中颜色四个需求。将稳定的布局交给样式，脚本只负责改变内容和状态。

### 安装与配置

#### Vite 项目

Tailwind v4 用 `@tailwindcss/vite` 插件直接嵌进 Vite 管线，不再需要旧的 `tailwind.config.js` 和 PostCSS 配置。但两处必须配对：`src/index.css` 写 `@import "tailwindcss";`（不是 v3 的三行 `@tailwind` 指令），且 `src/main.js` 要 `import './index.css'`。改完 config 需重启 `npm run dev`。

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

#### 验证

`text-3xl`（约 30px）、`font-bold`、`text-blue-600` 让字大、粗、蓝。之所以不能直接拿裸 `<h1>` 测，是 Tailwind 的 Preflight 重置把 h1 默认字号字重清成了继承值。若加了类还是普通黑字，按顺序查三处：css 里 `@import "tailwindcss";`、main.js 是否 import css、Vite 插件是否配置并重启了 dev。

```html
<h1 class="text-3xl font-bold text-blue-600">Hello Tailwind</h1>
```

如果字大、加粗、蓝色，就成了。

### 工具类思维

<details>
<summary>速查手册：间距类（spacing） · 用到再查，不必背</summary>

**间距类（spacing）**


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

</details>

<details>
<summary>速查手册：颜色 · 用到再查，不必背</summary>

**颜色**


```html
<div class="bg-blue-500 text-white">
<div class="text-red-600">
<div class="border border-gray-300">
```

每种颜色有 50/100/200/.../900 共 11 档（数字越大越深）。

</details>

<details>
<summary>速查手册：排版 · 用到再查，不必背</summary>

**排版**


```html
<p class="text-sm">小字</p>
<p class="text-base">正常</p>
<p class="text-lg">大字</p>
<p class="text-2xl font-bold">大标题</p>
<p class="leading-relaxed tracking-wide">行高与字距</p>
```

</details>

<details>
<summary>速查手册：Flex / Grid 速写 · 用到再查，不必背</summary>

**Flex / Grid 速写**


```html
<!-- flex 居中 -->
<div class="flex items-center justify-center h-screen">

<!-- 网格 -->
<div class="grid grid-cols-3 gap-4">

<!-- 自适应 -->
<div class="grid grid-cols-[repeat(auto-fit,minmax(240px,1fr))] gap-4">
```

</details>

### 响应式

加前缀切换断点：

移动优先指无前缀类在手机到桌面都生效，`md:` 表示“宽度 ≥ 768px 时覆盖”，`lg:` 是 ≥1024px（min-width 媒体查询）。所以断点类要写在前缀类后面覆盖，别把基础 `text-sm` 写到 `md:text-base` 后面盖掉大屏样式（CSS 同特异性比书写顺序）。`gap-4` 是 16px 网格间距，断点值可用 `@theme` 自定义。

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

### 状态前缀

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

<details>
<summary>按需展开 · 组件抽离 @apply</summary>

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

</details>

<details>
<summary>按需展开 · shadcn/ui 简介</summary>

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

</details>

### 机制串讲 · Tailwind 的本质是“构建期生成普通 CSS”，复用靠组件而不是堆样式

Tailwind 经常被误解成一个像 Bootstrap 那样的运行时框架，其实它是纯构建期工具：构建时扫描你模板里出现的完整类名（例如 `flex items-center p-4`），去生成对应的普通 CSS 规则，没出现的类根本不会出现在产物里。这就解释了两个看似无关的现象：动态拼字符串类名（`bg-${color}-500`）为什么失效（源码里没写完整字符串，扫描器看不到）；不同工具类的优先级冲突怎么处理（靠合并类名或明确的样式顺序，而不是层层加 !important）。而响应式、状态前缀（`hover:`、`md:`）只是在类名前加断点或伪类条件，生成的仍是普通媒体查询和伪类 CSS。

为什么 Tailwind 官方和社区倾向抽成 React 组件（比如 shadcn/ui 把组件源码复制进项目）而不是到处写 `@apply`？因为复用的真正单位是“结构 + 行为 + 样式”整体：抽成一个 `Button` 组件后，改一处类名所有按钮一起变，还能顺带复用 onClick、disabled、loading 行为；`@apply` 只是把一堆类名又塞回一个自定义 CSS 类里，绕了一圈反而失去了原子类组合的直观和死代码检测。

把长答复换成短答复再测一次。工具类能减少重复样式，是否减少布局工作仍要由时间线回答。

### 本课大实战

#### 用 Tailwind 复刻 shadcn/ui 卡片

卡片不圆角穿帮靠 `overflow-hidden` 把方形图裁进圆角框；图片 `object-cover` 保持宽高比填满裁边，不把人压变形。注意底部 `<script src="https://cdn.tailwindcss.com">` 是在浏览器现场生成 CSS 的脚本，只适合 Demo——正式项目用它会有无样式闪烁（FOUC）且体积大，要走 Vite 构建。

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

#### 性能挑战：让 Lighthouse 95+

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

<details>
<summary>按需展开 · 自定义主题</summary>

v4 是 CSS-first 配置：主题直接写在 `src/index.css` 的 `@theme` 块里，不再需要 `tailwind.config.js`：

```css
@import "tailwindcss";

@theme {
  --color-brand-50: #eff6ff;
  --color-brand-500: #2563eb;
  --color-brand-900: #1e3a8a;
  --font-sans: "Inter", system-ui, sans-serif;
  --radius-4xl: 2rem;
}
```

之后就能用 `bg-brand-500`、`font-sans`、`rounded-4xl`。

</details>

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 字体加载策略（用到再查）</summary>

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

</details>

<details>
<summary>速查 · Web Vitals（用到再查）</summary>

谷歌官方核心三指标：

| 指标 | 含义 | 优秀 |
|------|------|------|
| **LCP** | 最大内容渲染时间 | < 2.5s |
| **INP** | 交互到反馈延迟 | < 200ms |
| **CLS** | 视觉稳定度（不抖） | < 0.1 |


**Lighthouse**


Chrome DevTools → Lighthouse → 跑分。

得分组成：
- Performance 性能
- Accessibility 可访问性
- Best Practices 最佳实践
- SEO

目标：**95+ 全绿**。


**DevTools**


- **Performance** 面板：录制操作，查看哪一帧卡顿
- **Coverage** 面板：查看 CSS/JS 用了多少（删除未用代码）
- **Network** 面板：看资源加载瀑布图

</details>

<details>
<summary>速查 · 本课常见错误（用到再查）</summary>

| 现象 | 原因 | 解决 |
|------|------|------|
| Tailwind 类名不生效 | 没引入 CSS / 类名拼错 / 动态拼接的类名未被扫描 | 确认已 `@import "tailwindcss"`；类名要完整出现在模板里，必要时用 `@source` 补充扫描路径 |
| 生产打包巨大 | 沿用 v3 思路去找 PurgeCSS 开关 | v4 自动只生成用到的类，无需手动配置 |
| 暗黑模式不切换 | 没在 `<html>` 加 `class="dark"` | 用 JS 切换 |
| CLS 太高 | 图片没设 width/height | 都加上 |
| LCP > 4s | 大图没优化 / 字体阻塞 | WebP + font-display:swap |
| 动画掉帧 | 用 left/top 动画 | 改成 transform |

</details>

<details>
<summary>速查 · 本课小结（用到再查）</summary>

恭喜！你完成了 **HTML/CSS/响应式/动画/Tailwind/性能** 的完整学习。

**你现在能做的事**：
- 写出语义化、可访问、SEO 友好的 HTML 页面
- 不查文档用 Flex/Grid 做任意布局
- 实现暗黑模式、动画、毛玻璃等现代视觉效果
- 用 Tailwind 1 小时搭出精致界面
- 把页面 Lighthouse 跑到 95+

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 学习目标：用 Tailwind 一天写完一周的页面 + 看懂浏览器是怎么把 HTML 变成像素的。

**资源**

- Tailwind 官方：https://tailwindcss.com
- 速查：https://nerdcave.com/tailwind-cheat-sheet
- shadcn/ui：https://ui.shadcn.com
- Web Vitals：https://web.dev/vitals
- 渲染原理：https://developer.mozilla.org/zh-CN/docs/Web/Performance/How_browsers_work
- 图片压缩：https://squoosh.app
- 字体优化：https://fonts.google.com（带 `&display=swap` 参数）

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · Tailwind 类名为什么不能拼字符串**

为什么 `className={"text-" + size}` 这种拼出来的类名可能不生效？怎么改？

**自测 2 · 浏览器渲染管线**

说出触发重排的一次操作，以及只触发合成的一次操作。

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. Tailwind 类名为什么不能拼字符串**

- 直觉：构建时扫描源码中的完整类名字面量生成 CSS；`bg-${color}-500` 这种运行时拼接扫不到。
- 卡点：动态类名被漏生成；用完整映射表或 safelist 解决。

**2. 浏览器渲染管线**

- 直觉：HTML 解析成 DOM、CSS 解析成 CSSOM，合成渲染树，布局算位置，绘制像素，最后合成上屏；CSS 阻塞渲染，同步脚本阻塞解析。
- 卡点：把"重绘"和"重排"混为一谈；以为 JS 一定阻塞渲染。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 工具类 CSS（Tailwind）把样式原子化写在标记里，减少命名与死 CSS，但组件复杂时应抽取组件或 `@apply` 组合，避免一长串类名难维护；构建时只保留用到的类。
- 浏览器渲染管线：解析 HTML 构建 DOM、解析 CSS 构建 CSSOM → 合成渲染树 → Layout 计算几何 → Paint 生成绘制指令 → Composite 分层合成；改变几何触发 Layout，改变颜色触发 Paint，`transform/opacity` 通常只触发 Composite。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**周末 Checklist**

- [ ] 能用 Tailwind 不查文档写完整页面
- [ ] 知道响应式前缀 sm/md/lg
- [ ] 用 `@theme` 自定义过主题（v4 CSS-first）
- [ ] 用过 shadcn/ui 安装组件
- [ ] 能画浏览器渲染管线流程图
- [ ] 知道哪些属性触发 layout/paint/composite
- [ ] 会读 Lighthouse 报告
- [ ] Web Vitals 三大指标背得出

</details>

## 本课验收

在长答复里先逐字更新，再按段更新。记录布局次数与文字可见的延迟。比较结果时固定内容与设备。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

比较首个可读片段出现的时间、最长停顿和布局次数。按段更新若一直等不到换行，可以增加最长等待时间。报告里单列首段延迟，避免只看总耗时。

</details>

---

原作者 Karovia · [W04-Tailwind与渲染原理](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W04-Tailwind%E4%B8%8E%E6%B8%B2%E6%9F%93%E5%8E%9F%E7%90%86.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./39-CSS进阶与动画.md)　·　[主线目录](./index.md)　·　[下一课 · 41 V8引擎与性能优化 →](./41-V8引擎与性能优化.md)
