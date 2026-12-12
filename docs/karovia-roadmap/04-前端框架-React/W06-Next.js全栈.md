---
courseOwned: true
---

# Next.js 的服务端与客户端组件

<!-- course-reading -->

### 搜索结果在哪生成，按钮又在哪响应？

标题在页面打开时就要有，收藏按钮却得等用户点击。这两段代码一定要在同一个地方运行吗？

在 Next.js App Router 中，一个页面可以在服务端读数据，把需要点击的部分交给客户端组件。下面是页面文件里的核心片段，假设项目已提供 `loadHits` 和 `SaveButton`。

```tsx
export default async function Page() {
  const rows = await loadHits()
  return rows.map(row => <SaveButton key={row.id} id={row.id} />)
}
```

服务端组件可调用服务端数据函数。按钮所在模块用 `"use client"` 声明客户端入口，在那里处理点击和本地状态。跨边界传递的属性必须能被框架序列化，所以只把按钮需要的 ID 传过去。

页面首屏可以已有可读内容，交互仍要等相应的客户端代码就绪。把所有组件都放进客户端入口会扩大浏览器需要加载的依赖范围。

**试一试**　用户看不到某个字段，能把完整记录传给按钮，再让按钮只画标题吗？

<details class="course-answer">
<summary>核对思路</summary>

不应这样传。进入客户端的数据可能被读取。服务端先限定可访问记录，再挑出页面所需字段。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 页面内容和交互分别放在哪里</summary>

<!-- course-material -->

## 页面内容和交互分别放在哪里

把“标题”和“收藏”拆成两个组件。服务端读取标题，传给客户端的是一段文字或一个编号。收藏按钮在浏览器里响应点击，保存是否选中的状态。

试着断开脚本加载，只检查已经返回的 HTML。标题在里面，说明首屏文字已经返回。按钮看得见却点不动，说明还要检查交互代码是否加载和执行。

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W06-Next.js%E5%85%A8%E6%A0%88.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
