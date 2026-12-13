# 第 37 课　ES 模块与 TypeScript 入门

程序变大后，可以把数据处理、网页操作和网络访问拆成独立模块。浏览器可以直接加载使用 export 和 import 的 JavaScript 文件。

## 导出与导入

在新的练习文件夹中建立三个文件。第一个文件名为 `price.js`。

```js
export function total(prices) {
  return prices.reduce((sum, value) => sum + value, 0)
}
```

第二个文件名为 `main.js`。

```js
import { total } from "./price.js"
document.querySelector("output").textContent = total([6, 9])
```

在 `index.html` 中指定模块入口。

```html
<!doctype html>
<meta charset="utf-8">
<output></output>
<script type="module" src="./main.js"></script>
```

在这个文件夹按第 36 课方式启动静态服务，打开首页会看到 15。模块有自己的作用域。import 后面的相对地址基于导入它的文件计算。把文件移入子目录时要检查相对地址。

## 静态检查

`total([6, "9"])` 在 JavaScript 中可能得到字符串 `"69"`。TypeScript 允许提前声明输入和返回类型。另建空目录，在里面的 `price.ts` 中写入以下程序。编译器会生成 price.js，与前一节的文件同名。

```ts
type Book = { title: string; price: number; note?: string }

function totalOf(books: Book[]): number {
  return books.reduce((sum, book) => sum + book.price, 0)
}

console.log(totalOf([{title: "城南", price: 19}]))
```

问号说明 note 可以省略。数字类型写作 number，数组写作 `Book[]`。用已安装 Node.js 和 npm 的练习目录执行以下命令。Windows 可用 npm.cmd 和 npx.cmd。

```sh
npm init -y
npm install --save-dev typescript
npx tsc --strict --target es2020 price.ts
node price.js
```

把 19 改成带引号的字符串，再用 `npx tsc --strict --noEmit price.ts` 检查。编译器会指出类型不匹配。类型信息在生成普通 JavaScript 时会被移除，网络返回的数据仍要检查。

## 练习

如何表示“库存未查到”和“库存为零”？给类型增加字段，并为两个状态写不同文案。

<details>
<summary>参考解答</summary>

字段定义为 `stock: number | null`，显示时用 `book.stock === null ? "待确认" : String(book.stock)`。数字零不会落入未知分支。

</details>
