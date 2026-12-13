# 第 39 课　组件、属性和自定义事件

组件把界面中的一块结构、数据和行为组织到一起。例如一个购物清单有多个商品行。每行接收商品信息，点击时向父组件报告商品编号，父组件据此修改清单。

## 组件注册

沿用第 38 课安装 Vue 的目录，另存为 `cart.html`，通过本地静态服务打开。

```html
<!doctype html>
<meta charset="utf-8">
<div id="app">
  <item-row v-for="item in items" :key="item.id"
    :item="item" @remove="removeItem"></item-row>
  <p>共 {{ items.length }} 件</p>
</div>
<template id="row">
  <p>{{ item.name }} <button @click="$emit('remove', item.id)">移除</button></p>
</template>
<script type="module">
  import {createApp, ref} from "./node_modules/vue/dist/vue.esm-browser.js"
  const app = createApp({
    setup() {
      const items = ref([{id: 1, name: "笔"}, {id: 2, name: "纸"}])
      function removeItem(id) {
        items.value = items.value.filter(x => x.id !== id)
      }
      return {items, removeItem}
    }
  })
  app.component("item-row", {
    template: "#row",
    props: {item: {type: Object, required: true}},
    emits: ["remove"]
  })
  app.mount("#app")
</script>
```

## 数据传递

props 声明父组件提供的输入。`:item="item"` 的左侧是子组件属性名，右侧是父组件中的变量。去掉冒号后传入的是固定文字 item。子组件通过 emit 发出名为 remove 的事件，第二个参数是本次移除的编号。

点第一行时，父组件收到了 1，filter 保留编号不同于 1 的项。新数组只剩纸，模板重新显示一行和总数 1。这里把清单保存在父组件，因为每行和总数都依赖这份数据。

## 练习

再增加两件同名商品，测试删除其中一件。为什么要传编号？刷新页面后商品为什么恢复？

<details>
<summary>参考解答</summary>

给它们不同的 id。如果按名称过滤，所有同名项都会被移除。当前数据只存在浏览器内存里，刷新时 setup 从初值重新开始。要跨刷新保存，需要另行读写本地存储或服务器。

</details>
