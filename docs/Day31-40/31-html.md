# 第 31 课　HTML 文档、标签与表单

HTML 用元素描述网页内容。浏览器解析文档后得到一棵由节点组成的树。CSS 负责样式，JavaScript 可以读取和修改这些节点。

## 文档结构

新建 `demo.html`，用浏览器打开。

```html
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>阅读记录</title>
</head>
<body>
  <h1>本月书单</h1>
  <p>已经读完 <strong>两本</strong> 书。</p>
  <ol><li>山海</li><li>清晨</li></ol>
  <a href="#end">跳到末尾</a>
  <p id="end">记录结束</p>
</body>
</html>
```

文档声明让浏览器按标准模式解析。html 是根元素，head 提供编码和标签页标题，body 放可见内容。开始标签中可以写属性，例如 `lang="zh-CN"` 说明文档语言。元素要按嵌套顺序闭合。

| 标签 | 用途 | 关键属性或子元素 |
| --- | --- | --- |
| h1 到 h6、p | 不同层次标题、段落 | 按文档层级选择 |
| a、img | 超链接、图片 | href 指向目标，src 指向图片，alt 描述图片意义 |
| ul、ol | 无序、有序列表 | li 表示每一项 |
| table | 表格 | tr 为行，th 为表头，td 为数据格 |
| nav、main、article | 导航、主体、独立内容 | 便于按区域阅读 |
| form | 提交表单 | action 指定地址，method 指定方法 |

## 控件

```html
<form method="get" action="./demo.html">
  <label for="word">书名</label>
  <input id="word" name="q" required>
  <button type="submit">搜索</button>
</form>
```

放进 body 内，输入 abc 后提交。地址末尾会增加 `?q=abc`。name 决定提交的字段名，id 用于在页面内定位元素。这里只观察表单如何编码参数，尚未实现搜索。

## 示例　活动列表页面

下面的完整文件供第 32、35、36、40 课使用。单独学习前端时可以从仓库复制 `examples/web/events.json`。

## 给内容安排层级

在 `weekend-lab` 下新建 `web` 文件夹，把第 27 课的 events.json 复制进去。另建 `web/index.html`。它和本课开头的 demo.html 是两个独立页面。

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

## 浏览器怎样理解一张活动卡

**语义**指一个元素在页面中承担的角色。把“活动名称”写在 `h3` 里，浏览器就能把它识别为标题。把同样的文字放在普通段落里再加粗，视觉上可以很像，按标题导航的人却找不到这个段落。

再看页面里的**父子关系**。`article` 里面依次有 `h3`、`p` 和 `button`，这三个子元素并列。浏览器可以先定位到一张卡，再在它内部找按钮。后面出现三个同名的“报名”按钮时，这种层级就能帮你辨认每个按钮属于哪场活动。

**为什么一个画得很像按钮的普通段落，按 Tab 时可能直接被跳过？**

原生按钮带有键盘聚焦和激活行为。普通段落默认用于阅读，改变边框、颜色和圆角都不会给它补上这些行为。需要一个按钮时，直接用 `button` 最简单。

## 把文字和机器读到的值分开

用户看到“仅免费”，JavaScript 从 select 读到的是字符串 `"0"`。999 是我们针对当前三条数据设置的上限。如果产品以后出现千元课程，“全部价格”这个标签就不准确了。需要和后端约定省略上限的含义。

label 把可见名称和控件绑在一起。动态提示留一个 role 为 status 的段落。稍后把结果写入它，使用辅助技术的人也有机会听到变化。

## 练习

在 section 之后加一个“问活动助手”的表单。问题必填，最多 200 个字符，并且点击标题文字能把光标放进输入框。用空内容提交一次。

<details>
<summary>参考解答</summary>

```html
<form>
  <label for="question">问活动助手</label>
  <input id="question" name="text" required maxlength="200">
  <button type="submit">提问</button>
</form>
```

这里 label 和 input 分开，for 的值和 id 一致即可关联。空提交时浏览器会提示填写。输入普通文字后表单默认会导航，第 88 课会接管提交动作。别在练习表单里输入隐私信息。

</details>
