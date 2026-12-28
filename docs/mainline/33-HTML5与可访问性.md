# 33 HTML5与可访问性

> JavaScript 与浏览器　·　主课　·　本课焦点：用键盘完成问答　·　含验收约 2 小时

## 引子 · 鼠标能提问，键盘为什么不行？

如果逻辑只绑在一个可点击的 div 上，按 Tab 可能根本到不了它。先不用鼠标，尝试把问题从输入框送出去。

**学到什么程度**　能用键盘操作表单，并解释控件名称与提交值来自哪里。完整标签表可查。

**本课主线**　HTML 不是给浏览器画像素用的标签清单，而是给整棵 DOM 树标注“每个部分扮演什么角色”。读屏软件、键盘导航、搜索引擎看的都是这棵树的语义角色，不看颜色好不好看。抓住这一点，标签、表单、无障碍和 SEO 就不再是四张背诵表。

## 第 1 步 · 从一次完全不用鼠标的提交开始

把下面几行保存为 UTF-8 编码的 `ask.html`，用浏览器打开。尖括号内是元素名和属性，`form` 包住一次提交所需的控件，`method="get"` 会把输入写进地址。用 Tab 找到输入框，输入 VPN 并回车。只使用练习文字，观察地址栏中新增了哪个参数。
```html
<form method="get">
  <label for="q">问题</label>
  <input id="q" name="question" required>
  <button type="submit">提问</button>
</form>
```

### 案例推演 · 先预测结果，再看演示

让 `<label for="q">问题</label>` 对应 `<input id="q">`，与 `<button type="submit">提问</button>` 一起放在 form 内。把请求集中在表单提交事件里。这样点击按钮和在单行框里按回车会经过同一个入口。

<details>
<summary>按需展开 · HTML 是什么？</summary>

**1.1 一个比喻**


打开一份 Word 简历，里面有：标题、姓名、工作经历、联系方式。这些"内容块"如果脱掉样式（字体、颜色），剩下的就是"结构"。

**HTML 就是网页的结构层 / 骨架 / 简历的 Word 模板**。

```
┌─────────────────────────┐
│  [标题] 张三的简历         │  <- h1
│  [段落] 我是后端工程师...   │  <- p
│  [列表] · Python          │  <- ul > li
│         · JavaScript      │
│  [按钮] 联系我             │  <- button
└─────────────────────────┘
       结构（HTML）
+ 化妆（CSS）+ 行为（JS）= 网页
```

| 层 | 角色 | 类比 |
|----|------|------|
| HTML | 结构 / 内容 | 简历的文字内容 |
| CSS | 样式 / 外观 | 字体颜色排版 |
| JS | 行为 / 交互 | 点击按钮发邮件 |


**1.2 第一个 HTML 文件**


打开 VS Code，新建 `hello.html`，输入下面内容（敲 `!` 然后按 Tab，VS Code 会自动生成骨架）：

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <title>我的第一个网页</title>
</head>
<body>
  <h1>你好，世界！</h1>
  <p>这是我用 HTML 写的第一行字。</p>
</body>
</html>
```

保存后，**双击文件**或在文件管理器中"用浏览器打开"。你应该看到一个标题加一段文字。

> 💡 提示：`.html` 文件本质就是文本文件，浏览器会按 HTML 规则把它"解码"为可视化页面。

</details>

<details>
<summary>按需展开 · 文档结构详解</summary>

**2.1 五大必备元素**


```html
<!DOCTYPE html>           <- 告诉浏览器：我是 HTML5
<html lang="zh-CN">       <- 根标签，lang 用于翻译/朗读
  <head>...</head>        <- 头部：元信息（不显示）
  <body>...</body>        <- 身体：可见内容
</html>
```


**2.2 head 里必装的"五件套"**


```html
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>张三的个人主页 | 全栈工程师</title>
  <meta name="description" content="张三的简历与作品集，专注 Python/Web 开发。">
  <meta property="og:image" content="https://example.com/cover.png">
</head>
```

| 标签 | 作用 | 不写的后果 |
|------|------|-----------|
| `charset=UTF-8` | 中文编码 | 中文乱码🀄→???? |
| `viewport` | 移动端缩放 | 手机上字超小 |
| `title` | 浏览器标签文字 | 显示文件名 |
| `description` | 搜索引擎摘要 | 谷歌随机截一段 |
| `og:image` | 微信/Twitter 分享卡片 | 分享只有链接没图 |

</details>

<details>
<summary>按需展开 · 表格</summary>

```html
<table>
  <thead>
    <tr><th>姓名</th><th>年龄</th></tr>
  </thead>
  <tbody>
    <tr><td>张三</td><td>25</td></tr>
    <tr><td>李四</td><td>30</td></tr>
  </tbody>
</table>
```

```
┌──────┬──────┐
│ 姓名 │ 年龄 │   <- thead
├──────┼──────┤
│ 张三 │ 25   │   <- tbody > tr
│ 李四 │ 30   │
└──────┴──────┘
```

**注意**：表格用于**展示数据**，不要用于排版（那是 1999 年的事）。

</details>

<details>
<summary>按需展开 · 多媒体</summary>

**6.1 图片优化**


```html
<!-- 基础 -->
<img src="cat.jpg" alt="一只橘猫" width="400" height="300" loading="lazy">

<!-- 响应式（不同屏幕加载不同尺寸） -->
<img src="cat-800.jpg"
     srcset="cat-400.jpg 400w, cat-800.jpg 800w, cat-1600.jpg 1600w"
     sizes="(max-width: 600px) 100vw, 50vw"
     alt="橘猫">

<!-- 不同格式（浏览器选最优） -->
<picture>
  <source srcset="cat.avif" type="image/avif">
  <source srcset="cat.webp" type="image/webp">
  <img src="cat.jpg" alt="橘猫">
</picture>
```

| 属性 | 作用 |
|------|------|
| `alt` | 图加载失败时显示的文字 + 屏幕阅读器朗读 |
| `loading="lazy"` | 滚到附近才加载，**首屏快 50%** |
| `srcset` | 自动选合适尺寸 |
| `width/height` | 防止"加载时跳动"（CLS） |


**6.2 视频和音频**


```html
<video src="movie.mp4" controls width="600" poster="cover.jpg"></video>
<audio src="music.mp3" controls></audio>
```

`controls` 显示播放器、`poster` 是封面图。

</details>

## 第 2 步 · 为什么看得见的值没有送出去

依次只删除 name、只删除 id，每次从原例重新开始。观察提交参数和点击标签能否聚焦。这两件事依靠不同的属性。

### 表单 form

表单是"用户输入" → "数据提交到后端"的关键。

#### 基础结构

```html
<form action="/submit" method="POST">
  <label for="name">姓名：</label>
  <input id="name" name="name" type="text" required>

  <label for="email">邮箱：</label>
  <input id="email" name="email" type="email" required>

  <button type="submit">提交</button>
</form>
```

> `label` 的 `for` 必须等于 `input` 的 `id`，点击文字时聚焦输入框（**对盲人极其重要**）。

<details>
<summary>速查手册：input 的 10 种 type · 用到再查，不必背</summary>

**4.2 input 的 10 种 type**


| type | 用途 | 移动端键盘 |
|------|------|------------|
| `text` | 普通文本 | 字母键盘 |
| `password` | 密码（屏蔽显示） | 字母键盘 |
| `email` | 邮箱（自动校验 @） | 带 @ 键 |
| `tel` | 电话 | 数字键盘 |
| `url` | 网址 | 带 .com 键 |
| `number` | 数字（带 min/max） | 数字键盘 |
| `date` | 日期选择器 | 日历 |
| `color` | 颜色选择器 | 调色板 |
| `file` | 文件上传 | 系统选择器 |
| `range` | 滑块 | 拖动条 |

</details>

#### 校验属性

浏览器原生约束校验点提交时自动拦截并弹提示，但三个坑要知道：`required` 只查长度大于 0，输入三个空格 `"   "` 照样过（需 trim 后自校验）；`pattern` 默认是**整段完全匹配**（自动包一层首尾锚定），`[0-9]{6}` 就是严格 6 位数字；前端校验只改善体验，Postman 或改 DOM 都能绕过，后端必须再验一遍。

```html
<input type="text" required>                      <!-- 必填 -->
<input type="number" min="0" max="100">           <!-- 数字范围 -->
<input type="text" pattern="[0-9]{6}">            <!-- 6 位数字 -->
<input type="email">                              <!-- 自动校验邮箱格式 -->
<textarea minlength="10" maxlength="500"></textarea>
```

校验失败时浏览器会自动弹出红框提示，**0 行 JS**。

#### select / textarea / fieldset

最易想当然的一点：`<option value="bj">北京</option>` 提交给后端的是 `city=bj`（`value` 属性的编码）而不是“北京”文字，只有不写 `value` 时才提交标签文字——后端要按编码映射。`<textarea>` 是成对标签不能自闭合，初值写标签中间；`<fieldset>` 配 `<legend>` 不只是加边框，读屏器读组内控件前会先念出组名“个人信息”。

```html
<fieldset>
  <legend>个人信息</legend>

  <label>城市：
    <select name="city">
      <option value="bj">北京</option>
      <option value="sh">上海</option>
    </select>
  </label>

  <label>留言：
    <textarea name="msg" rows="4"></textarea>
  </label>
</fieldset>
```

`fieldset + legend` 把相关字段视觉上"圈一起"，对屏幕阅读器极友好。

#### 动手任务 1

写一个登录表单：邮箱 + 密码 + "记住我" 勾选 + 登录按钮。要求邮箱必填且必须是邮箱格式。

<details>
<summary>点击查看答案</summary>

```html
<form>
  <label>邮箱：<input type="email" name="email" required></label><br>
  <label>密码：<input type="password" name="pwd" required minlength="6"></label><br>
  <label><input type="checkbox" name="remember"> 记住我</label><br>
  <button type="submit">登录</button>
</form>
```
</details>

### 机制串讲 · 同一份 HTML，浏览器同时维护两棵树

看到“语义化标签全集”容易误以为只是换几个标签名好看，其实浏览器解析 HTML 后，不只为画像素建 DOM 树，还会并行构造无障碍树（accessibility tree）：它把节点翻译成“角色（按钮、导航、主区域、文本框）、名称（按钮叫什么）、状态（是否禁用、是否选中、是否展开）”交给屏幕阅读器和辅助技术。`<button>` 自带按钮角色、键盘 Tab 可聚焦、回车空格自动触发点击，`<div onclick>` 一个都没有——所以用语义标签不是洁癖，而是省下自己补键盘事件和 ARIA 角色的成本。

表单这一节也按“结构与状态”理解：form 本身不是按钮盒子，而是一组控件的数据提交边界（把 name 值打包成请求体）；input 的 type、required、pattern 这类 HTML 属性告诉浏览器校验规则，浏览器会在提交时跑原生约束校验并弹出提示，但这只是提升体验的“第一道关”，服务端仍然必须再校验一次（前端约束可以用 curl 绕过）。label 关联 for/id 则是把文本纳入控件的可访问名称，让读屏器读得出“这个框是干什么的”。

### 原理推演 · 能看见输入值，为什么提交后取不到？

`<label for="q">问题</label>` 里的 for 与控件 id 关联，让读屏和点击标签都能找到控件。浏览器构造表单数据时却用 name 作为字段名。给输入框保留 `id="q"`，再加 `name="question"`，用 `new FormData(form).get('question')` 查看。若先把控件设为 disabled 再取值，它通常不会出现在提交数据里。

## 第 3 步 · 提交后，如何让用户知道结果变了

### 可访问性 a11y

> 全球约 15% 人口（约 12 亿）有某种残障。a11y = accessibility（11 个字母在中间）。

#### 五条铁律

1. **每张 `<img>` 都要有 `alt`**（装饰图填空字符串 `alt=""`）
2. **`<label>` 必须配 `<input>`**
3. **按钮就用 `<button>`，链接就用 `<a>`**（不要用 `<div onclick>`）
4. **键盘必须能用**（按 Tab 应能逐个聚焦）
5. **颜色不是唯一信息源**（红色错误提示也要带 ✗ 图标）

#### ARIA 属性

ARIA 只补语义不改视觉：纯 `×` 按钮加 `aria-label="关闭对话框"` 让读屏器不念“乘号”；旁边文字不在 `<label>` 里时用 `aria-labelledby="search-label"` 引用其 id 朗读。第三段 `tabindex` 是 roving 模式：选中项 `0` 进 Tab 顺序，未选中项 `-1` 不进 Tab 但支持方向键聚焦——避免用户连按十几次 Tab 才能跳过一排标签页。

```html
<!-- 没有可见文字的图标按钮 -->
<button aria-label="关闭对话框">×</button>

<!-- 用其他元素标注 -->
<input id="search" aria-labelledby="search-label">
<span id="search-label">搜索商品</span>

<!-- 自定义 tab -->
<div role="tablist">
  <div role="tab" tabindex="0">概览</div>
  <div role="tab" tabindex="-1">详情</div>
</div>
```

| 属性 | 用途 |
|------|------|
| `aria-label` | 给元素一个朗读用的名字 |
| `aria-labelledby` | 用别的元素当名字 |
| `role` | 告诉屏幕阅读器"我是什么" |
| `tabindex="0"` | 加入 Tab 顺序 |
| `tabindex="-1"` | 不被 Tab 聚焦但可被代码聚焦 |

#### 自我测试

纯键盘自测重点看两处：一是焦点高亮框在不在（CSS 写了 `outline: none` 又不给替代样式，键盘用户根本不知道焦点在哪）；二是打开模态框后 Tab 会不会跑到背后的页面上（合格模态框应把焦点锁在框内、Esc 可关、关闭后焦点还回触发按钮）。读屏测试把屏幕背过去只听不看能否完成一次表单提交，更能暴露缺 label 的问题。

- 拔掉鼠标，只用 **Tab / Shift+Tab / Enter** 操作整个页面
- macOS：`Cmd + F5` 开 VoiceOver
- Windows：装 NVDA（免费）

### 机制串讲 · 无障碍、SEO 和可维护 DOM 考的是同一件事

为什么 a11y 和 SEO 放在一节课里一点都不凑巧：屏幕阅读器和搜索引擎爬虫都没有人眼，它们都不看 CSS 画出来的视觉排版，只看 DOM 树的语义结构和文本关系。标题层级（h1–h3）讲清内容提纲，语义标签讲清谁是导航谁是正文，img 的 alt 讲清图片表达什么信息，表单 label 讲清控件含义——同一份结构良好的 DOM，同时让读屏器用户和搜索引擎读懂了页面。

ARIA 属性在这条链里的位置要摆正：它是“当原生 HTML 标签表达不了复杂组件角色时”的补充手段（比如自定义下拉菜单的 `role="combobox"`、`aria-expanded`），而不是越多越好。第一条原则永远是优先用原生 `<button>`、`<a>`、`<label>`，因为它们自带行为和键盘交互；滥用 ARIA 反而会把错误的角色告诉读屏器（记住业界常说：一个错的 ARIA 比没有 ARIA 更糟）。后面的 SEO 基础（robots、sitemap、分享卡片）本质上也是给爬虫和社交平台提供结构化元数据，属于同一类“给非视觉读者看的文本信息”。

在表单下方预先放一个 `<p role="status"></p>`，给后续脚本更新“查询中”和“没有依据”。第一轮用键盘测焦点，第二轮再用读屏软件核对提示。焦点能到按钮只完成了前半段。

### 本课大实战：语义化简历页

#### 任务

建议先合上参考代码按清单默写骨架。结构上用 `<h1>` 全页唯一放姓名，`<main>` 包各 `<section>`（配 `<h2>`），每段经历用 `<article>` 或列表而非满屏 `<div>`。表单最容易漏三处：每个控件配 `<label for>` 关联、写 `name` 属性（**没 name 提交时浏览器根本不带这个字段**）、邮箱写 `type="email"` 加 `required`。最后关掉 CSS 检查裸结构能否读懂。

写一份完整简历页，包含个人信息、工作经历、项目、联系表单。

#### 完整答案

无 CSS 验收先看 head 四行：`<html lang="zh-CN">` 漏写时读屏软件会按英文发音规则念中文（像外语腔拼音）；`<meta charset="UTF-8">` 防乱码；`viewport` 的 `width=device-width, initial-scale=1.0` 最关键——不加这行手机浏览器会按 980px 桌面宽度排版再缩小，字全成蚂蚁大小。再验 `<nav>` 锚点跳转与 label 点击能否聚焦对应输入框。

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>张三 · 全栈工程师</title>
  <meta name="description" content="张三的个人简历与作品集">
</head>
<body>

  <header>
    <h1>张三</h1>
    <p>全栈工程师 · 北京</p>
    <nav>
      <ul>
        <li><a href="#about">关于</a></li>
        <li><a href="#exp">经历</a></li>
        <li><a href="#contact">联系</a></li>
      </ul>
    </nav>
  </header>

  <main>
    <section id="about">
      <h2>关于我</h2>
      <p>5 年经验的全栈工程师，擅长 <mark>Python</mark> 与 <mark>React</mark>。</p>
      <figure>
        <img src="me.jpg" alt="张三的工作照" loading="lazy">
        <figcaption>2024 年于公司年会</figcaption>
      </figure>
    </section>

    <section id="exp">
      <h2>工作经历</h2>
      <article>
        <h3>ABC 公司 · 高级工程师</h3>
        <time datetime="2022-03">2022.03</time> - 至今
        <ul>
          <li>负责后端 API 开发</li>
          <li>带 5 人小组</li>
        </ul>
      </article>
    </section>

    <section id="contact" aria-labelledby="contact-title">
      <h2 id="contact-title">联系我</h2>
      <form action="/submit" method="POST">
        <fieldset>
          <legend>留言</legend>
          <label>姓名：<input type="text" name="name" required></label>
          <label>邮箱：<input type="email" name="email" required></label>
          <label>留言：<textarea name="msg" required minlength="10"></textarea></label>
          <button type="submit">发送</button>
        </fieldset>
      </form>
    </section>
  </main>

  <footer>
    <p>&copy; <time datetime="2026">2026</time> 张三</p>
  </footer>

</body>
</html>
```

把它保存为 `index.html`，浏览器打开。**没有任何样式**也应该结构清晰、可滚动、可点击锚链跳转。

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 语义化标签全集（用到再查）</summary>

**3.1 什么叫"语义化"？**


非语义化（旧写法 ❌）：

```html
<div class="header">...</div>
<div class="nav">...</div>
<div class="content">...</div>
```

语义化（HTML5 ✅）：

```html
<header>...</header>
<nav>...</nav>
<main>...</main>
```

**好处**：搜索引擎能识别区块、屏幕阅读器能正确朗读、代码自己说话。


**3.2 页面骨架图**


```
┌──────────────────────────────────┐
│  <header>  网站标题 / Logo        │
├──────┬───────────────────────────┤
│ <nav>│  <main>                   │
│      │   <article>               │
│ 侧栏  │     <section>子区块       │
│      │     <section>子区块       │
│      │   </article>              │
│      │   <aside>相关链接</aside>   │
├──────┴───────────────────────────┤
│  <footer>  版权 / 联系方式        │
└──────────────────────────────────┘
```


**3.3 完整对照表**


| 标签 | 用途 | 例子 |
|------|------|------|
| `<header>` | 页眉/标题区 | 网站 logo + 导航 |
| `<nav>` | 导航条 | 主菜单 |
| `<main>` | 主内容（每页只能 1 个） | 正文区 |
| `<article>` | 独立成篇的内容 | 一篇博客 |
| `<section>` | 主题分组 | "关于我"小节 |
| `<aside>` | 边栏/相关 | 推荐文章 |
| `<footer>` | 页脚 | 版权信息 |
| `<figure>` | 图+说明 | 配图 |
| `<figcaption>` | 图片说明文字 | "图1: 原理图" |
| `<time>` | 时间 | `<time datetime="2026-06-19">今天</time>` |
| `<mark>` | 高亮 | 像荧光笔涂的黄色 |


**3.4 通用标签速查**


```html
<h1>一级标题</h1> ... <h6>六级</h6>   <!-- 一页只用 1 个 h1 -->
<p>段落文字。</p>
<a href="https://google.com">链接</a>
<a href="mailto:me@x.com">发邮件</a>
<img src="cat.jpg" alt="一只橘猫" />
<br>  <!-- 换行 -->
<hr>  <!-- 水平分割线 -->

<ul>无序列表
  <li>项 1</li>
  <li>项 2</li>
</ul>

<ol>有序列表
  <li>第 1 步</li>
  <li>第 2 步</li>
</ol>

<div>块级容器（无语义）</div>
<span>行内容器（无语义）</span>
```

> 🎯 **div vs span**：`div` 独占一行（像 `<p>`），`span` 跟文字混排。

</details>

<details>
<summary>速查 · SEO 基础（用到再查）</summary>

**8.1 robots.txt**


放在网站根目录 `/robots.txt`：

```
User-agent: *
Allow: /
Disallow: /admin/
Sitemap: https://example.com/sitemap.xml
```


**8.2 sitemap.xml**


告诉搜索引擎你有哪些页面：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://example.com/</loc></url>
  <url><loc>https://example.com/about</loc></url>
</urlset>
```


**8.3 Open Graph（分享卡片）**


```html
<meta property="og:title" content="张三的简历">
<meta property="og:description" content="全栈工程师">
<meta property="og:image" content="https://example.com/cover.png">
<meta property="og:url" content="https://example.com">
```


**8.4 JSON-LD（结构化数据）**


```html
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "Person",
  "name": "张三",
  "jobTitle": "全栈工程师",
  "url": "https://example.com"
}
</script>
```

谷歌看到后能在搜索结果里展示头像、职位等增强信息。

</details>

<details>
<summary>速查 · 本课常见错误（用到再查）</summary>

| 现象 | 原因 | 解决 |
|------|------|------|
| 中文乱码 | 没写 `<meta charset="UTF-8">` | 头部加上 |
| 手机上字超小 | 没写 viewport | 加 `viewport` meta |
| `<img>` 显示叉 | 路径错或没有 alt | 检查路径，加 alt |
| 表单提交后页面消失 | form 没 action | 加 action 或 `onsubmit="return false"` |
| Tab 不到自定义按钮 | 用了 `<div onclick>` | 改成 `<button>` |
| `<h1>` 用了好几个 | 滥用 | 一页 1 个 h1 |

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 学习目标：能从零写出**结构清晰、对搜索引擎和盲人用户都友好**的网页。

**资源**

- MDN HTML 参考：https://developer.mozilla.org/zh-CN/docs/Web/HTML
- W3C 校验：https://validator.w3.org/
- 可访问性自查工具：axe DevTools（Chrome 扩展）
- Schema.org：https://schema.org/
- HTML 模板生成：emmet 速记法（VS Code 自带）

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 语义化标签的价值**

为什么可点击区域应该用 button 而不是 div？至少说出两点。

**自测 2 · label 和表单控件**

为什么表单里的普通按钮要写 type="button"？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 语义化标签的价值**

- 直觉：header、nav、main、article、button 等标签给屏幕阅读器、搜索引擎和键盘用户提供结构；div 没有语义。
- 卡点：用 div 加 onclick 代替 button，失去键盘聚焦与回车触发。

**2. label 和表单控件**

- 直觉：label 的 for 指向控件 id（或包裹控件），点击文字即可聚焦或切换控件，读屏也能读出名称。
- 卡点：placeholder 不能替代 label；按钮默认 type 是 submit，在表单里会意外提交。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 可访问性核心：所有交互用原生语义元素（`button`、`label`、`input`、`form`）优先，键盘可操作、焦点顺序合理、焦点可见、错误可被读屏器感知（`aria-live`/`aria-invalid`/`aria-describedby`）。
- 流式输出的对话区域用 `aria-live="polite"` 让读屏器在内容稳定后播报，避免每来一个 token 就打断；提交按钮在加载时禁用并给出状态文本，防止重复提交。
- 表单不只用 placeholder 当标签（输入后消失且读屏器不可靠），每个输入必须有显式 `label`；错误提示与字段用 `aria-describedby` 关联。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**周末 Checklist**

- [ ] 能解释 HTML / CSS / JS 三层职责
- [ ] head 里能背出五件套
- [ ] 不再用 `<div>` 当 header / nav / footer
- [ ] 每张 `<img>` 都有 `alt`
- [ ] 表单有 `<label for>` 配对
- [ ] 知道 input 的 10 种 type
- [ ] 用 Tab 能走完整个页面
- [ ] 写完了简历页

</details>

## 本课验收

给问题框关联 label，用 form 的 submit 统一按钮和回车。为答复添加可读的状态区。只用 Tab 和回车提交一次，核对焦点位置。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

给答复区预先放一个 `role="status"` 容器，更新里面的文字。只按一次回车，网络面板应只有一次请求，焦点仍在合理的位置。若发了两次，查按钮是否也绑定了请求。

</details>

---

原作者 Karovia · [W01-HTML5与可访问性](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W01-HTML5%E4%B8%8E%E5%8F%AF%E8%AE%BF%E9%97%AE%E6%80%A7.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./32-异步与事件循环.md)　·　[主线目录](./index.md)　·　[下一课 · 34 CSS基础与Flex-Grid →](./34-CSS基础与Flex-Grid.md)
