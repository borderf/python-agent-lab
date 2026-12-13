---
courseOwned: true
---

# 手写渲染器 · 保存状态

<!-- course-reading -->

### 重新渲染后，状态为什么还在？

函数每次执行都会重新创建局部变量，组件怎么还记得上一次的状态？先把值放到函数外面的数组里，每次渲染从头读取。这里只模拟一个组件。

```js
const slots = []
let cursor = 0
function state(initial) {
  const i = cursor++
  if (!(i in slots)) slots[i] = initial
  return [slots[i], value => { slots[i] = value }]
}
function render() {
  cursor = 0
  const [page, setPage] = state(1)
  console.log(page)
  return setPage
}
const change = render()
change(2)
render()
```

先输出 1，再输出 2。更新函数记住的是槽位 `i`。下次渲染重置游标，保留数组，因此同一位置能读取新值。真实 React 还要区分不同组件实例、安排更新和提交 DOM，这个模型只演示调用顺序。

### 试着增加第二个状态

在读取页码后面再调用一次 `state("全部")`。第一次执行时槽位 0 存页码，槽位 1 存筛选条件。打印 `slots` 就能看到两个值。

假如下一次渲染时跳过了读取页码的调用，筛选条件便会读到槽位 0 里的数字。把两次调用固定放在函数开头，只在决定显示什么时使用条件分支，槽位与变量的对应关系就能保持稳定。

**试一试**　在第一个 `state` 前有条件地插入一次调用，原页码会从哪里读取？

<details class="course-answer">
<summary>核对思路</summary>

条件成立时第二个调用会读槽位 1，原页码仍在槽位 0。这解释了为什么普通状态 Hook 要保持每次调用顺序一致。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 两个组件各有一个计数器</summary>

<!-- course-material -->

## 两个组件各有一个计数器

假设 A、B 共用同一个数组，每次渲染前又都把游标重置为 0。A 把第一格改成 3，B 再来读取时也会看到 3。

为每个组件实例单独保存一份数组，再按调用位置取值，就能分开这两份计数。这个例子只模拟状态的归属和顺序，省略了框架的更新调度。

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W10-%E6%89%8B%E5%86%99mini-react-v2.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
