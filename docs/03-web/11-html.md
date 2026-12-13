# 11　用 HTML 表达内容和操作

上一课的朋友得先打开终端才能选课。这次把输入预算改成在网页上选“仅免费”，把 y 或 n 换成一个复选框。先只关心人能看到什么、操作什么。

## 给内容安排层级

在 `weekend-lab` 下新建 `web` 文件夹，把第 9 课的 events.json 复制进去。另建 `web/index.html`。保留第 1 课的同名文件，它在上一层。

```html
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>周末去哪儿 · 活动选择</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <main>
    <h1>周末去哪儿</h1>
    <section aria-labelledby="heading">
      <h2 id="heading">本周活动</h2>
      <div class="bar">
        <label>费用
          <select id="budget">
            <option value="999">全部价格</option>
            <option value="0">仅免费</option>
          </select>
        </label>
        <label><input type="checkbox" id="inside"> 只看室内</label>
      </div>
      <p id="notice" role="status"></p>
      <div class="grid" id="events">
        <article>
          <h3>室内速写</h3>
          <p>周日 · 图书馆 · 60 分钟 · 免费</p>
          <button type="button">查看清单</button>
        </article>
      </div>
    </section>
  </main>
</body>
</html>
```

双击这个新文件。样式文件下节才写，眼下只看到浏览器默认样式。用鼠标点“只看室内”四个字，方框也应该勾上。把鼠标放下，用 Tab 移动到下拉框，方向键选择，继续 Tab，再用空格切换复选框。此时列表还不会变。

## 像读目录一样读页面

main 是主要内容。h1 给整页起名，h2 是一组活动，h3 是一场活动。article 包含一张独立的卡片。section 用 aria-labelledby 指向真正说明这组内容的标题。按层级选标签后，样式再决定大小。

id 像房间号，在同一页只能出现一次。class 像分类标签，可以贴在很多元素上。用浏览器的“检查”工具展开 main，看子元素往右缩进的树状结构。浏览器解析出来的这棵树叫 DOM，脚本能在运行中改它。

## 把文字和机器读到的值分开

用户看到“仅免费”，JavaScript 从 select 读到的是字符串 `"0"`。999 是我们针对当前三条数据设置的上限。如果产品以后出现千元课程，“全部价格”这个标签就不准确了。需要和后端约定省略上限的含义。

label 把可见名称和控件绑在一起。动态提示留一个 role 为 status 的段落。稍后把结果写入它，使用辅助技术的人也有机会听到变化。

## 练习

在 section 之后加一个“问活动助手”的表单。问题必填，最多 200 个字符，并且点击标题文字能把光标放进输入框。用空内容提交一次。

<details>
<summary>做完再看参考解法</summary>

```html
<form>
  <label for="question">问活动助手</label>
  <input id="question" name="text" required maxlength="200">
  <button type="submit">提问</button>
</form>
```

这里 label 和 input 分开，for 的值和 id 一致即可关联。空提交时浏览器会提示填写。输入普通文字后表单默认会导航，第 34 课会接管提交动作。别在练习表单里输入隐私信息。

</details>
