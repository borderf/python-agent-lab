---
courseOwned: true
---

# 手写渲染器 · 生成页面

<!-- course-reading -->

### 手写一次从描述到页面的转换

如果浏览器只给你一份描述，怎么把其中的文字变成真正的页面？打开控制台，从只能处理标签和文字的版本试起。

```js
function mount(node) {
  if (typeof node === "string") return document.createTextNode(node)
  const el = document.createElement(node.tag)
  for (const child of node.children) el.append(mount(child))
  return el
}
const tree = { tag: "button", children: ["查询"] }
document.body.append(mount(tree))
```

`tree` 只是普通数据。`mount` 先创建按钮，再递归处理孩子。字符串结束递归，成为文本节点，最后才把按钮插入页面。把孩子替换成另一个带 `tag` 和 `children` 的对象，就能创建多层结构。

### 手算一次递归的返回顺序

```js
const label = { tag: "strong", children: ["查询"] }
const button = mount({ tag: "button", children: [label, "资料"] })
console.log(button.outerHTML)
```

先创建外层按钮，再进入粗体标签。文字节点“查询”最早返回，粗体标签随后挂到按钮上，最后再追加“资料”。控制台会显示 `<button><strong>查询</strong>资料</button>`。此时按钮还没有挂到页面上，调用 `document.body.append(button)` 才会出现。

**试一试**　连续执行两次最后一行，会更新同一个按钮吗？

<details class="course-answer">
<summary>核对思路</summary>

会多出一个按钮。每次调用都创建新节点。要更新旧页面，渲染器需要保留旧结构，比较哪些节点能复用。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 如果文字里带有标签</summary>

<!-- course-material -->

## 如果文字里带有标签

传入字符串 `"<b>你好</b>"`。调用 `createTextNode` 得到的是文字节点，页面会显示包括尖括号在内的原文。

如果想要粗体，显式创建 `strong` 元素，把文字节点放进去。这样可以分清哪些是结构，哪些只是要显示的内容。

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W09-%E6%89%8B%E5%86%99mini-react-v1.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
