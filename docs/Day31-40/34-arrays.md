# 第 34 课　JavaScript 函数、数组与对象

JavaScript 函数可以用 function 声明，也可以写成箭头函数。函数是值，可以作为参数传给其他函数。

## 函数

```js
function area(width, height = width) {
  return width * height
}
const twice = x => x * 2
const label = name => ({name: name, active: true})
console.log(area(3), area(3, 4), twice(5), label("小李"))
```

有花括号的函数体需要显式 return。箭头右侧是一个表达式时返回它的值。要直接返回对象字面量，可以像上面那样用圆括号包住它。

## 对象与数组

```js
const books = [
  {id: 1, title: "城南", price: 28},
  {id: 2, title: "石桥", price: 16},
  {id: 3, title: "春雨", price: 20}
]
const {title, price} = books[0]
const changed = {...books[0], price: 25}
console.log(title, price, changed.price)  // 城南 28 25
```

对象用属性名查值。`books[0].title` 和 `books[0]["title"]` 等价。解构赋值把同名属性取到变量中。展开语法只复制外层，后写的属性覆盖前面的同名属性。const 变量指向的数组仍可增删成员。

## 常用数组方法

```js
const fares = [0, 39, 0]
function affordable(price) {
  return price <= 30
}
console.log(fares.filter(affordable))           // [0, 0]
console.log(fares.map(p => p + 5))              // [5, 44, 5]
console.log(fares.find(p => p > 50))            // undefined
console.log(fares.reduce((sum, p) => sum + p, 0)) // 39
```

filter 筛选原来的项，map 逐项产生新值，find 取得第一个匹配项，reduce 用初始值和各项依次累积。push 和 pop 会改变数组，sort 也会原地排序。数值排序请显式提供比较器。

```js
const nums = [2, 10, 1]
console.log([...nums].sort())                  // [1, 10, 2]
console.log([...nums].sort((a, b) => a - b))   // [1, 2, 10]
```

默认排序按字符串比较。复制后排序不会改变原来的 nums。

## 方法中的 this

```js
const shelf = {
  count: 2,
  add(n) {
    this.count += n
    return this.count
  }
}
console.log(shelf.add(3))
const other = {count: 10, add: shelf.add}
console.log(other.add(3))
console.log(shelf.count)
```

依次显示 5、13、5。在这两次调用中，普通方法里的 this 由调用点决定。虽然复用了同一个函数，`other.add(3)` 改变的却是 other。把方法取出来单独调用时，原来的对象不会自动跟随。可以用 `const addToShelf = shelf.add.bind(shelf)` 显式绑定后再传给别的函数。

箭头函数使用它所在外层环境的 this。若需要在对象的方法里遍历数组并访问当前对象，常把外层写成普通方法，遍历时用箭头函数。

```js
const order = {
  discount: 0.5,
  prices: [8, 20],
  reduced() {
    return this.prices.map(p => p * this.discount)
  }
}
console.log(order.reduced())  // [4, 10]
```

map 在稍后调用传入的箭头函数，箭头函数仍能从外层方法找到 order。不要直接把 reduced 换成对象字面量中的箭头函数，再期待 this 自动指向 order。

## 练习

从本课 books 取出不超过 20 元的书名，再求这些书的合计。若没有满足条件的书，合计应为 0。

<details>
<summary>参考解答</summary>

```js
const selected = books.filter(b => b.price <= 20)
console.log(selected.map(b => b.title))  // 石桥、春雨
console.log(selected.reduce((s, b) => s + b.price, 0))  // 36
```

</details>
