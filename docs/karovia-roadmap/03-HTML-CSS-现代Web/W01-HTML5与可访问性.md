# W01 · HTML5 与可访问性

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 让读者能点标签，也能按回车搜索

把下面的内容保存为 `index.html`，用浏览器打开。先点“制度名称”，再输入“差旅”并按回车。

```html
<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<title>制度查询</title>
<main>
  <h1>制度查询</h1>
  <form method="get">
    <label for="query">制度名称</label>
    <input id="query" name="q" required>
    <button type="submit">查询</button>
  </form>
</main>
</html>
```

点击标签会把焦点移到输入框，因为 `for` 引用了输入框的 `id`。提交后看看地址栏，查询串里有 `q=`，中文可能显示成编码形式。`name` 决定字段名。现在浏览器已经能发送问题，页面还没有查找答案的程序。

`main` 标记主体，`h1` 给出页面主题。浏览器把这些标签的含义提供给辅助技术。原生按钮还自带焦点和键盘行为，单靠样式很难补全这些细节。

**试一试**　删掉 `name`，保留 `id`，会发生什么？

<details class="course-answer">
<summary>核对思路</summary>

点标签仍然能定位到输入框，但提交时不会带上这个字段。一个属性用来关联页面元素，另一个决定提交的数据。

</details>

**独立练习**　关掉示例再建一个只有标签、输入框和按钮的页面。单击标签能聚焦，按回车后地址含 q。删去 name 再试，观察哪项消失。
<!-- /course-reading -->

<details class="course-reference">
<summary>展开本章详解、原理与练习</summary>

[浏览器怎样认出一个按钮](#原理深挖-1--浏览器怎样认出一个按钮) · [点文字为什么能选中输入框](#原理深挖-2--点文字为什么能选中输入框) · [表格里单独一个数字能说明什么](#原理深挖-3--表格里单独一个数字能说明什么) · [浏览器怎样选图片](#原理深挖-4--浏览器怎样选图片) · [写了角色为什么还不能按回车](#原理深挖-5--写了角色为什么还不能按回车)

<!-- course-material -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W01-HTML5%E4%B8%8E%E5%8F%AF%E8%AE%BF%E9%97%AE%E6%80%A7.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站改编了页面格式和部分讲解，另写了开篇案例与自测。

> 学习目标：能从零写出**结构清晰、对搜索引擎和盲人用户都友好**的网页。

---

## 一、HTML 是什么？

### 1.1 一个比喻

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

### 1.2 第一个 HTML 文件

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

---

## 二、文档结构详解

### 2.1 五大必备元素

```html
<!DOCTYPE html>           <- 告诉浏览器：我是 HTML5
<html lang="zh-CN">       <- 根标签，lang 用于翻译/朗读
  <head>...</head>        <- 头部：元信息（不显示）
  <body>...</body>        <- 身体：可见内容
</html>
```

### 2.2 head 里必装的"五件套"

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

---

## 三、语义化标签全集

### 3.1 什么叫"语义化"？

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

### 3.2 页面骨架图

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

### 3.3 完整对照表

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

### 3.4 通用标签速查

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

---

<!-- course-supplement: 三、语义化标签全集 -->
<a id="原理深挖-1--语义标签从-dom-树到可访问性树的角色映射"></a>

### 原理深挖 1 · 浏览器怎样认出一个按钮

`button` 自带按钮的角色。浏览器把角色、名字和状态等信息整理后交给辅助技术。把 `div` 画得和按钮一样，屏幕阅读器却未必能认出它，更不会自动获得按钮的键盘操作。

用 Python 树模拟这套映射规则，对比顶层 header 与 article 内 header、有名与无名 section 的角色差异。这是机制模拟，浏览器行为以 MDN/HTML 标准为准。

```python
# 机制模拟：简化的 HTML-AAM 角色映射规则，浏览器行为以 MDN/HTML 标准为准
LANDMARK = {"nav": "navigation", "main": "main", "aside": "complementary",
            "article": "article", "button": "button"}
SECTIONING = {"article", "aside", "main", "nav", "section"}

def el(tag, name=None, children=(), level=None):
    return dict(tag=tag, name=name, children=list(children), level=level)

def role_of(node, ancestors):
    tag = node["tag"]
    if tag in ("div", "span"):
        return "generic"
    if tag == "section":
        return "region" if node["name"] else "generic"
    if tag in ("header", "footer"):
        if any(a["tag"] in SECTIONING for a in ancestors):
            return "generic"
        return "banner" if tag == "header" else "contentinfo"
    if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
        return "heading(level=%d)" % node["level"]
    return LANDMARK.get(tag, "generic")

def walk(node, ancestors=()):
    yield node, role_of(node, ancestors)
    for child in node["children"]:
        yield from walk(child, ancestors + (node,))

page = el("body", children=[
    el("header", children=[el("h1", name="张三", level=1)]),
    el("nav", name="主菜单"),
    el("main", children=[
        el("article", children=[
            el("header", children=[el("h2", name="工作经历", level=2)]),
            el("section", name="关于我"),
            el("section"),
        ]),
    ]),
    el("div"),
])

roles = [(n["tag"], r) for n, r in walk(page)]
for tag, role in roles:
    print(tag, "->", role)
assert ("header", "banner") in roles
assert roles.count(("header", "generic")) == 1
assert ("section", "region") in roles and ("section", "generic") in roles
assert ("div", "generic") in roles
```

```text
body -> generic
header -> banner
h1 -> heading(level=1)
nav -> navigation
main -> main
article -> article
header -> generic
h2 -> heading(level=2)
section -> region
section -> generic
div -> generic
```

两个 header 得到不同角色：顶层的是 banner 地标，article 内的退化为 generic；两个 section 一个成为 region、一个仍是 generic，差别只在有没有名字；`div` 无论 class 叫什么都进不了地标列表。

语义标签不改变外观——它们默认独占一行来自浏览器内置样式表，属于 CSS 层，可以随意改。"换了语义标签就等于做好了可访问性"是误区：语义只解决"这是什么"，不解决"能不能操作"，键盘可达性要靠原生交互元素与 tabindex（见第七节）。角色映射表是标准承诺，但各屏幕阅读器对地标跳转、region 的支持程度是实现细节，老版本读屏可能不认某些角色，重要内容不要只依赖地标传达。


<!-- /course-supplement -->

## 四、表单 form

表单是"用户输入" → "数据提交到后端"的关键。

### 4.1 基础结构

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

### 4.2 input 的 10 种 type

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

### 4.3 校验属性

```html
<input type="text" required>                      <!-- 必填 -->
<input type="number" min="0" max="100">           <!-- 数字范围 -->
<input type="text" pattern="[0-9]{6}">            <!-- 6 位数字 -->
<input type="email">                              <!-- 自动校验邮箱格式 -->
<textarea minlength="10" maxlength="500"></textarea>
```

校验失败时浏览器会自动弹出红框提示，**0 行 JS**。

### 4.4 select / textarea / fieldset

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

### 4.5 动手任务 1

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

---

<!-- course-supplement: 四、表单 form -->
<a id="原理深挖-2--label-关联forid-查表与隐式嵌套的判定"></a>

### 原理深挖 2 · 点文字为什么能选中输入框

`label` 的 `for` 指向输入框的 `id`，点击文字时浏览器就知道该激活哪个控件。也可以把输入框直接写在标签里面。若重复使用同一 ID，标签就可能连到错误的控件。

用 Python 模拟关联判定与点击转发，覆盖显式配对、隐式嵌套和两种失败写法。这是机制模拟，浏览器行为以 MDN/HTML 标准为准。

```python
# 机制模拟：label 关联判定与点击转发，浏览器行为以 MDN/HTML 标准为准
LABELABLE = {"input", "select", "textarea", "button"}

def el(tag, id=None, for_=None, text="", children=()):
    return {"tag": tag, "id": id, "for": for_, "text": text, "children": list(children)}

def descendants(node):
    for child in node["children"]:
        yield child
        yield from descendants(child)

def find_control(label, root):
    if label["for"]:  # 显式：按 id 全文档查找，且目标必须可标记
        hit = next((n for n in descendants(root) if n["id"] == label["for"]), None)
        return hit if hit and hit["tag"] in LABELABLE else None
    # 隐式：子树中第一个可标记后代
    return next((n for n in descendants(label) if n["tag"] in LABELABLE), None)

agree = el("input", id="agree")
form = el("form", children=[
    el("label", for_="name", text="姓名："),
    el("input", id="name"),
    el("label", text="同意协议", children=[agree]),
    el("label", for_="ghost", text="幽灵字段"),
    el("label", for_="box", text="假目标"),
    el("div", id="box"),
])

for label in [n for n in form["children"] if n["tag"] == "label"]:
    ctrl = find_control(label, form)
    print(label["text"], "->", ctrl["id"] if ctrl else "关联失败")

agree["checked"] = False
ctrl = find_control(form["children"][2], form)  # 点击"同意协议"文字
if ctrl is not None:
    ctrl["checked"] = not ctrl["checked"]       # 激活行为转发给复选框
print("checkbox:", agree["checked"])
assert find_control(form["children"][0], form)["id"] == "name"
assert find_control(form["children"][2], form) is agree
assert find_control(form["children"][3], form) is None
assert find_control(form["children"][4], form) is None
assert agree["checked"] is True
```

```text
姓名： -> name
同意协议 -> agree
幽灵字段 -> 关联失败
假目标 -> 关联失败
checkbox: True
```

显式与隐式两条路径都找到了控件；for 指向不存在的 id 或指向 div 时静默失败；点击 label 文字后，复选框状态被翻转，证明激活行为发生了转发。

placeholder 不是 label——它输入后即消失、对比度低，且不能可靠地充当可访问名称，铁律"label 必须配 input"不能用它绕过。一个 label 只关联一个控件：隐式写法取第一个可标记后代，把两个 input 包进同一个 label，第二个就是无名控件。可标记元素名单与激活转发是 HTML 标准的承诺。点击命中区域的绘制、聚焦样式则是实现细节。


<!-- /course-supplement -->

## 五、表格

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

---

<!-- course-supplement: 五、表格 -->
<a id="原理深挖-3--表格表头屏幕阅读器如何知道这格属于哪列"></a>

### 原理深挖 3 · 表格里单独一个数字能说明什么

听到“20%”无法判断它属于哪一项。用 `th scope="col"` 标出列名，用 `th scope="row"` 标出行名，辅助技术才有依据把数据和对应的表头一起读出来。

用 Python 模拟网格的表头推断，生成三种表格的朗读文本。这是机制模拟，浏览器行为以 MDN/HTML 标准为准。

```python
# 机制模拟：表格网格与 scope=auto 表头推断（简化规则），浏览器行为以 MDN/HTML 标准为准
def headers_for(grid, r, c):
    hs = []
    if grid[0][c][0] == "th":            # 首行 th 覆盖同列
        hs.append(grid[0][c][1])
    if r > 0 and grid[r][0][0] == "th":  # 首列 th 覆盖同行
        hs.append(grid[r][0][1])
    return hs

def read_data_cell(grid, r, c):
    return " ".join(headers_for(grid, r, c) + [grid[r][c][1]])

with_th = [[("th", "姓名"), ("th", "年龄")],
           [("td", "张三"), ("td", "25")],
           [("td", "李四"), ("td", "30")]]
all_td = [[("td", "姓名"), ("td", "年龄")],
          [("td", "张三"), ("td", "25")]]
row_head = [[("th", "城市"), ("th", "人口")],
            [("th", "北京"), ("td", "2189")]]

print(read_data_cell(with_th, 1, 1))
print(read_data_cell(all_td, 1, 1))
print(read_data_cell(row_head, 1, 1))
assert read_data_cell(with_th, 1, 1) == "年龄 25"
assert read_data_cell(all_td, 1, 1) == "25"
assert read_data_cell(row_head, 1, 1) == "人口 北京 2189"
```

```text
年龄 25
25
人口 北京 2189
```

同一个"25"，有 th 时带着列上下文，全 td 时只剩裸值；首行首列都是 th 时，数据格同时带上列头与行头两份上下文。

用 table 做排版是本节明令禁止的旧习，机制上的代价是：读屏会先报出"表格 N 行 M 列"再逐格朗读，布局格子全是噪音——排版请交给 CSS 的 Flex/Grid。默认推断只覆盖简单表格，colspan/rowspan 或多行表头必须显式写 scope，否则关联会悄悄算错。表头的朗读措辞与先后顺序是各读屏的实现细节，网格与 scope 算法才是 HTML 标准的承诺。视觉上的 sticky 表头是 CSS 的事，不影响语义关联。


<!-- /course-supplement -->

## 六、多媒体

### 6.1 图片优化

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

### 6.2 视频和音频

```html
<video src="movie.mp4" controls width="600" poster="cover.jpg"></video>
<audio src="music.mp3" controls></audio>
```

`controls` 显示播放器、`poster` 是封面图。

---

<!-- course-supplement: 六、多媒体 -->
<a id="原理深挖-4--srcset-与-alt浏览器选图的计算与替代文本的去留"></a>

### 原理深挖 4 · 浏览器怎样选图片

图片显示宽度为 300 个 CSS 像素，屏幕每个方向的像素密度为两倍时，约 600 像素宽的图片就能匹配。浏览器结合 `sizes` 和 `srcset` 中的候选选择资源。图片有信息时用 `alt` 说明含义，纯装饰图可以写 `alt=""`。

用 Python 模拟选图计算与 alt 三态的名称结果。这是机制模拟，浏览器行为以 MDN/HTML 标准为准。

```python
# 机制模拟：srcset(w 描述符) 选图算法与 alt 三态语义，浏览器行为以 MDN/HTML 标准为准
def pick_source(candidates, layout_px, dpr):
    scored = [(url, w / layout_px) for url, w in candidates]  # 有效密度
    enough = [(url, d) for url, d in scored if d >= dpr]
    if enough:
        return min(enough, key=lambda x: x[1])[0]  # 够清晰的最小候选
    return max(scored, key=lambda x: x[1])[0]      # 都不够清晰时取最大

candidates = [("cat-400.jpg", 400), ("cat-800.jpg", 800), ("cat-1600.jpg", 1600)]
print(pick_source(candidates, 400, 1))  # 布局 400px，普通屏
print(pick_source(candidates, 400, 2))  # 同布局宽度，视网膜屏
print(pick_source(candidates, 300, 3))  # 小屏高密度
assert pick_source(candidates, 400, 1) == "cat-400.jpg"
assert pick_source(candidates, 400, 2) == "cat-800.jpg"
assert pick_source(candidates, 300, 3) == "cat-1600.jpg"

def img_name(attrs):
    if "alt" not in attrs:
        return "image: " + attrs["src"]  # 缺失 alt：读屏退回文件名
    if attrs["alt"] == "":
        return None                      # 装饰图：跳过
    return "image: " + attrs["alt"]

print(img_name({"src": "cat.jpg", "alt": "一只橘猫"}))
print(img_name({"src": "cat.jpg", "alt": ""}))
print(img_name({"src": "cat.jpg"}))
```

```text
cat-400.jpg
cat-800.jpg
cat-1600.jpg
image: 一只橘猫
None
image: cat.jpg
```

布局宽度不变、DPR 从 1 变 2，选中的文件就从 400 跳到 800；alt 三态分别产出有意义的名字、跳过信号（None）和文件名噪音。

"alt 是加载失败时的显示文字"只是副作用，它的主职是可访问名称。往 alt 里堆关键词，读屏会原样念给用户，堆砌关键词同时伤害搜索体验与读屏用户。选图规则是标准承诺，但浏览器可能因缓存、省流模式调整具体选择，属实现细节，不要在测试里断言"必然下载某文件"。loading="lazy" 用在首屏主图上会推迟最大内容绘制（LCP），反而拖慢性能指标——懒加载只给视口外的图。


<!-- /course-supplement -->

## 七、可访问性 a11y

> 全球约 15% 人口（约 12 亿）有某种残障。a11y = accessibility（11 个字母在中间）。

### 7.1 五条铁律

1. **每张 `<img>` 都要有 `alt`**（装饰图填空字符串 `alt=""`）
2. **`<label>` 必须配 `<input>`**
3. **按钮就用 `<button>`，链接就用 `<a>`**（不要用 `<div onclick>`）
4. **键盘必须能用**（按 Tab 应能逐个聚焦）
5. **颜色不是唯一信息源**（红色错误提示也要带 ✗ 图标）

### 7.2 ARIA 属性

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

### 7.3 自我测试

- 拔掉鼠标，只用 **Tab / Shift+Tab / Enter** 操作整个页面
- macOS：`Cmd + F5` 开 VoiceOver
- Windows：装 NVDA（免费）

---

<!-- course-supplement: 七、可访问性 a11y -->
<a id="原理深挖-5--aria-的边界改语义不改行为名字有优先级"></a>

### 原理深挖 5 · 写了角色为什么还不能按回车

`role="button"` 告诉辅助技术这个元素是按钮，但没增加键盘响应或焦点行为。优先用原生按钮。给按钮起名时也要留意，`aria-labelledby` 引用的文字可能比按钮内的文字更先被用作名称。

用 JavaScript 模拟名称优先级链，并对比 role 改造前后"行为包"的有无。这是机制模拟，浏览器行为以 MDN/WAI-ARIA 标准为准。

```javascript
// 机制模拟：可访问名称优先级与"role 只改语义"，浏览器行为以 MDN/WAI-ARIA 标准为准
const assert = require('node:assert');

function accessibleName(el, byId) {
  if (el['aria-labelledby']) {
    return el['aria-labelledby'].split(/\s+/)
      .map(id => (byId[id] ? byId[id].text : '')).join(' ');
  }
  if (el['aria-label']) return el['aria-label'];
  return el.text || '';  // 原生命名来源：元素自身文本
}

const byId = { 'search-label': { text: '搜索商品' } };
const both = { tag: 'input', 'aria-labelledby': 'search-label', 'aria-label': '搜索' };
console.log(accessibleName(both, byId));
console.log(accessibleName({ tag: 'input', 'aria-label': '搜索' }, byId));
console.log(accessibleName({ tag: 'button', text: '提交', 'aria-label': '关闭' }, byId));
assert.equal(accessibleName(both, byId), '搜索商品');

function makeElement(tag, role) {
  const native = tag === 'button';
  return {
    role: role || (native ? 'button' : 'generic'),
    focusable: native,      // 原生 button 天然在 Tab 顺序里
    keyActivates: native,   // Enter/Space 原生触发 click
  };
}
const fake = makeElement('div', 'button');
const real = makeElement('button');
console.log(fake.role, fake.focusable, fake.keyActivates);
console.log(real.role, real.focusable, real.keyActivates);
assert.equal(fake.role, 'button');
assert.equal(fake.focusable, false);
assert.equal(real.keyActivates, true);
```

```text
搜索商品
搜索
关闭
button false false
button true true
```

两个命名属性并存时 labelledby 胜出；可见文字"提交"被 aria-label 覆盖成"关闭"；div 加 role 后身份变了，聚焦与键盘激活两项行为仍是 false。

"加了 ARIA 就等于可访问"是最常见误区，ARIA 第一规则就是"能用原生元素就别用 ARIA"。role 对部分强原生语义的覆盖受规范限制，不是想改就能改。aria-hidden 不要用在可聚焦元素上：看得见、Tab 得到、读屏却沉默，等于给键盘用户埋了幽灵焦点。名称优先级链是 AccName 标准的承诺，各读屏对属性的支持程度是实现细节，上线前用 NVDA/VoiceOver 实测。


<!-- /course-supplement -->

## 八、SEO 基础

### 8.1 robots.txt

放在网站根目录 `/robots.txt`：

```
User-agent: *
Allow: /
Disallow: /admin/
Sitemap: https://example.com/sitemap.xml
```

### 8.2 sitemap.xml

告诉搜索引擎你有哪些页面：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://example.com/</loc></url>
  <url><loc>https://example.com/about</loc></url>
</urlset>
```

### 8.3 Open Graph（分享卡片）

```html
<meta property="og:title" content="张三的简历">
<meta property="og:description" content="全栈工程师">
<meta property="og:image" content="https://example.com/cover.png">
<meta property="og:url" content="https://example.com">
```

### 8.4 JSON-LD（结构化数据）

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

---

## 九、本周大实战：语义化简历页

### 任务

写一份完整简历页，包含个人信息、工作经历、项目、联系表单。

### 完整答案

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

---

## ✅ 周末 Checklist

- [ ] 能解释 HTML / CSS / JS 三层职责
- [ ] head 里能背出五件套
- [ ] 不再用 `<div>` 当 header / nav / footer
- [ ] 每张 `<img>` 都有 `alt`
- [ ] 表单有 `<label for>` 配对
- [ ] 知道 input 的 10 种 type
- [ ] 用 Tab 能走完整个页面
- [ ] 写完了简历页

## 🐛 本周常见错误

| 现象 | 原因 | 解决 |
|------|------|------|
| 中文乱码 | 没写 `<meta charset="UTF-8">` | 头部加上 |
| 手机上字超小 | 没写 viewport | 加 `viewport` meta |
| `<img>` 显示叉 | 路径错或没有 alt | 检查路径，加 alt |
| 表单提交后页面消失 | form 没 action | 加 action 或 `onsubmit="return false"` |
| Tab 不到自定义按钮 | 用了 `<div onclick>` | 改成 `<button>` |
| `<h1>` 用了好几个 | 滥用 | 一页 1 个 h1 |

## 📚 资源

- MDN HTML 参考：https://developer.mozilla.org/zh-CN/docs/Web/HTML
- W3C 校验：https://validator.w3.org/
- 可访问性自查工具：axe DevTools（Chrome 扩展）
- Schema.org：https://schema.org/
- HTML 模板生成：emmet 速记法（VS Code 自带）

下周开始上"妆"——CSS 见！

</details>
