# 01　做出第一个能点击的网页

先给自己十分钟。你将做一张活动卡，点一下“查看准备清单”，卡片下方就出现提示。你现在只需要一台电脑、一个浏览器和一个能保存纯文本的编辑器。

## 先让页面出现

在桌面上新建一个叫 `weekend-lab` 的文件夹。Windows 可以用记事本，macOS 可以用“文本编辑”，在“格式”菜单里选“制作纯文本”。输入下面的内容，保存为 `index.html`。Windows 保存时选择文件类型“所有文件”，编码用 UTF-8。注意文件名末尾不能还有一个 `.txt`。

```html
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>我的周末</title>
</head>
<body>
  <h1>室内速写</h1>
  <p>周日，图书馆，免费。</p>
  <button type="button">查看准备清单</button>
  <p id="tip"></p>
</body>
</html>
```

在文件夹里双击它。浏览器标签页上写着“我的周末”，页面中最大的字是“室内速写”。按钮可以按，却还不会做事。先让它保持这样。

试着只改 `title` 里的文字。保存文件，回到浏览器，按 Ctrl+R 刷新，Mac 用 Command+R。哪几个字变了？这个小实验说明，`head` 里放页面信息，`body` 里放读者看到的内容。`h1` 表示一级标题，`p` 表示段落。尖括号包起来的是标签，带斜杠的结束标签告诉浏览器这一段到哪儿结束。

## 给按钮一个动作

在 `</body>` **之前**插入下面这段。保留刚才的所有内容，保存再刷新。

```html
<script>
  const button = document.querySelector("button")
  button.addEventListener("click", () => {
    document.querySelector("#tip").textContent = "请带一支铅笔，现场提供纸张。"
  })
</script>
```

再点一次。提示应该出现在按钮下面。程序先找到页面上的按钮，给它取个名字 `button`，再登记一件事，等有人点击时才执行大括号内的语句。`#tip` 表示找 `id="tip"` 的元素。最后把提示文字填进去。

先不用背符号。试试在同一页按三次按钮。提示仍然只有一行，因为每次都在给同一段文字赋值。刷新后提示消失，因为文件里那个段落仍然是空的。你刚刚接触了一个贯穿全课的区别，屏幕上现在的样子和保存下来的数据可以不同。

## 让它更好读

在 `</head>` 前插入这段样式。`px` 是页面常用的尺寸单位。

```html
<style>
  body { max-width: 480px; margin: 60px auto; padding: 16px; color: #182c42; }
  button { padding: 12px 18px; background: #214dba; color: white; }
</style>
```

`max-width` 限制文字区域的最大宽度，`auto` 让左右空白自动分配。缩小浏览器窗口，观察宽度怎样变化。至此，你用 HTML 放好了内容，用 CSS 调整外观，用 JavaScript 响应点击。这三样合起来就是我们要学的网页前端。

## 遇到问题先看哪里

| 现象 | 先查一件事 |
| --- | --- |
| 双击打开了一堆代码 | 在文件属性里确认扩展名是 .html |
| 网页和修改前一样 | 确认保存，再对照浏览器地址中的文件路径 |
| 有按钮，点击没反应 | 按 F12 或右键检查，打开 Console，找第一条红字 |
| 提示找不到元素 | 对照 HTML 的 tip 和脚本的 #tip，检查脚本是否放在元素下方 |

配套仓库中 `docs/public/first.html` 是加好样式的完整示例，可以直接双击。先做一次自己的版本，再对照它找差异。

## 练习

把活动改成“河岸观鸟”，按钮改成“查看集合地点”。触发后出现“周六早上在北桥集合”。再让按钮上的字变成“已查看”。

<details>
<summary>做完再看参考解法</summary>

```html
<h1>河岸观鸟</h1>
<button type="button">查看集合地点</button>
<p id="tip"></p>
<script>
  const button = document.querySelector("button")
  button.addEventListener("click", () => {
    document.querySelector("#tip").textContent = "周六早上在北桥集合"
    button.textContent = "已查看"
  })
</script>
```

把上面这组元素和脚本换进原来的 `body`。如果在原脚本下面又粘贴了一遍，浏览器会抱怨重复声明了 `button`。保留一份就好。

</details>
