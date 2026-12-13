# 第 38 课　Vue 的响应式数据与模板

用原生 DOM 写程序时，需要决定何时重新渲染。Vue 允许在模板里声明数据与界面之间的关系。响应式数据改变后，框架安排相应界面更新。

## 运行示例

本课使用 Vue 3 的浏览器版本。准备一个新的目录，安装 [Node.js](https://nodejs.org/)，进入该目录后执行 `npm init -y` 和 `npm install vue@3`。Windows 可用 npm.cmd。新建 index.html，在此目录用第 36 课的命令启动仅本机可访问的静态服务。

```html
<!doctype html>
<meta charset="utf-8">
<div id="app">
  <label>最低分 <input type="number" v-model.number="limit"></label>
  <p v-if="selected.length === 0">无匹配记录</p>
  <ul>
    <li v-for="row in selected" :key="row.id">
      {{ row.name }} · {{ row.score }}
    </li>
  </ul>
  <button @click="limit = 0">显示全部</button>
</div>
<script type="module">
  import {createApp, ref, computed} from "./node_modules/vue/dist/vue.esm-browser.js"
  createApp({
    setup() {
      const limit = ref(80)
      const rows = ref([
        {id: 1, name: "甲", score: 75},
        {id: 2, name: "乙", score: 92}
      ])
      const selected = computed(() =>
        rows.value.filter(r => r.score >= limit.value)
      )
      return {limit, selected}
    }
  }).mount("#app")
</script>
```

初始只显示乙。把最低分改为 93，出现空状态。点击“显示全部”，甲乙重新出现。

## 指令和计算属性

v-model 把输入值和变量联系起来，.number 尝试把输入转换为数字。v-if 控制节点是否存在。v-for 重复一段模板。`:key` 提供稳定标识，`@click` 登记点击事件。

ref 返回响应式引用，在脚本里用 .value 取值。模板里这些顶层引用会自动解包。computed 根据读取到的响应式数据计算结果，依赖没有变化时可以复用缓存。无需另外存一套可见名单并在每种操作后手动同步。

参考 [Vue 快速上手](https://vuejs.org/guide/quick-start.html)了解脚本引入与构建工具的区别。

## 一次输入会引起哪些变化

把最低分从 80 改成 75。浏览器先把输入事件交给 Vue，v-model 修改 limit。由于计算 selected 时读过 limit，旧的计算结果需要更新。模板下一次取 selected 时得到两条记录，Vue 根据新旧列表更新相应节点。只写一次筛选规则，名单、人数和空状态就能保持一致。

| limit | selected 中的名字 | 空状态 |
| ---: | --- | --- |
| 75 | 甲、乙 | 不显示 |
| 76 | 乙 | 不显示 |
| 92 | 乙 | 不显示 |
| 93 | 空列表 | 显示 |

清空文本框时，.number 有可能留下空串。本例中数字与空串比较会把空串转换为 0，正好相当于显示全部。若业务要求空输入时提示用户，可把计算函数改为下面的写法，并把空串的提示放在无结果提示前面。

```js
const selected = computed(() => {
  if (limit.value === "") return []
  return rows.value.filter(row => row.score >= limit.value)
})
```

如果只把当前下标作为 key，筛选前的第一行和筛选后的第一行可能代表两个不同的人。尤其当每行包含可编辑输入框时，用稳定编号能帮助框架识别原来的那一行。

## 练习

添加一行显示符合条件的人数，试试临界值 75、76、92、93。为什么不需要在输入事件里再写一次计数？

<details>
<summary>参考解答</summary>

模板加入 `<p v-text="selected.length"></p>`。四个结果是 2、1、1、0。人数本身能从筛选结果推导，直接读取同一个计算属性即可。

</details>
