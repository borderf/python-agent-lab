# 第 33 课　JavaScript 的类型与控制语句

JavaScript 既能在浏览器里运行，也能在 Node.js 等环境中运行。本课在浏览器开发者工具的 Console 里逐段输入代码。Windows 可以按 F12 打开。刷新当前页面会清除这些临时变量。

## 变量与基本类型

```js
const title = "月亮"
let pages = 96
pages += 8
console.log(title, pages, typeof pages) // 月亮 104 number
console.log(typeof true, typeof "3")    // boolean string
```

const 声明的绑定不能再次赋值，let 可以。常用原始类型有 number、string、boolean、undefined、null、bigint 和 symbol。尚未赋值的 let 变量值是 undefined。null 可用来明确表示某处没有对象。判断一个值是否为 null 应直接比较 `v === null`。

## 转换与比较

```js
console.log("3" + 2, Number("3") + 2)    // 32 5
console.log("3" === 3, "3" == 3)         // false true
console.log(Boolean("false"), Boolean("")) // true false
console.log(Number.isNaN(Number("三")))  // true
```

`+` 遇到字符串可以进行拼接。`===` 要求类型也匹配，初学时建议显式转换后再做严格比较。空串转换为数字 0，如果业务要求必填，要先检查 trim 后是不是空字符串。

## 条件和循环

```js
const scores = [75, 58, 90, 61]
let count = 0
for (const score of scores) {
  if (score < 60) continue
  count += 1
}
console.log(count)   // 3
for (let i = 0; i < scores.length; i += 1) {
  console.log(i, scores[i] >= 60 ? "通过" : "未通过")
}
```

for...of 逐项取值。普通 for 的圆括号内依次为初始化、继续的条件和每轮结束后的更新操作。花括号表示代码块。`条件 ? 值一 : 值二` 是条件表达式。逻辑与、或、非依次写作 `&&`、`||`、`!`。

## 空值与零

```js
console.log(0 || 10, 0 ?? 10)       // 10 0
console.log(null ?? 10)              // 10
```

空值合并运算符 `??` 只在左侧为 null 或 undefined 时采用右侧值。价格为零时仍能保留。

## 作用域与比较规则

花括号内用 let 或 const 声明的名字只在相应代码块及其内部可见。内外同名时先找到内层定义。

```js
let price = 10
if (price > 0) {
  const price = 8
  console.log(price)
}
console.log(price)
```

先显示 8，再显示 10。若在代码块第一行、内部声明之前就读取 price，会出现 ReferenceError，不能指望先得到外面的 10。为减少误读，实际程序里可以把第二个名字改成 salePrice。

下面几组结果在从 Python 转到 JavaScript 时尤其容易猜错。

| 表达式 | JavaScript 的结果 | 原因 |
| --- | --- | --- |
| `Boolean([])` | true | 空数组也是对象，判断数组是否为空可看 length |
| `Number("3px")` | NaN | 整段文字无法转换成数字 |
| `Number.isNaN(NaN)` | true | 用专门的方法检查无效数字 |
| `5 / 2` | 2.5 | number 的除法保留小数部分 |
| `-5 % 2` | -1 | 余数与被除数同号，Python 的结果为 1 |

相同原始值可以直接用严格相等比较。两个单独创建的数组即使元素完全相同，`[1,2] === [1,2]` 也为 false，比较的是对象身份。

## 练习

依次检查 `["12", " ", "3", "abc", "0"]`，只累计非空的有效数字。用 count 证明 0 也被保留。

<details>
<summary>参考解答</summary>

```js
let sum = 0, accepted = 0
for (const raw of ["12", " ", "3", "abc", "0"]) {
  const n = Number(raw)
  if (raw.trim() !== "" && Number.isFinite(n)) {
    sum += n
    accepted += 1
  }
}
console.log(sum, accepted) // 15 3
```

</details>
