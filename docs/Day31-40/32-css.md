# 第 32 课　CSS 选择器、盒模型与布局

CSS 的基本写法是 `选择器 { 属性: 值; }`。一条规则可以有多项声明。把样式放进独立的 style.css 中，HTML 通过 link 引入，多个页面就可以共享样式。

## 选择器

| 选择器 | 被选中的元素 |
| --- | --- |
| `p` | 所有段落 |
| `.note` | class 中包含 note 的元素 |
| `#summary` | id 为 summary 的元素 |
| `article p` | article 内所有层次的段落 |
| `article > p` | article 的直接子段落 |
| `input:checked` | 当前勾选的控件 |
| `button:hover` | 鼠标悬停的按钮 |

文字颜色和字体等属性通常可以从父元素继承，边框和内边距一般不会继承。第 31 课的 article 可以复制两次，分别修改标题，观察三张卡片的排列。

## 先处理一个盒子

新建 `web/style.css`，和这一版 index.html 放在一起。浏览器靠 link 标签的 href 找到它。

```css
* { box-sizing: border-box; }
body {
  margin: 0;
  background: #f7f4ed;
  color: #1c3043;
  font: 1rem/1.65 system-ui, sans-serif;
}
main { max-width: 62rem; margin: auto; padding: 1rem; }
article {
  background: white;
  border: 1px solid #c8d4d9;
  border-radius: 1rem;
  padding: 1.25rem;
}
button, select { font: inherit; padding: .5rem 1rem; }
button { background: #164694; color: white; border-radius: .65rem; border: 0; }
:focus-visible { outline: 3px solid #ab4300; outline-offset: 4px; }
```

选择器决定“改谁”，大括号内每一项声明决定“改什么”。用检查工具选中 article，找到盒模型图。最里层是内容，往外是内边距 padding、边框 border、外边距 margin。`border-box` 让指定宽度包含边框和内边距。否则两个宽度 50% 又有内边距的盒子可能挤不进一行。

rem 跟随根元素字号。若根字号是 16 像素，1.25rem 就是 20 像素。试着在开发者工具里去掉 main 的 margin，看宽屏上容器的位置。

## 两条样式都选中按钮，哪条生效

**选择器**描述哪些元素受规则影响。`button` 选所有按钮，`.grid button` 选 class 包含 grid 的容器里的按钮。中间的空格表示向内部找，隔着一层 article 也能找到。

在 style.css 末尾临时加两行，先猜卡片按钮会是什么颜色。

```css
.grid button { background: #146449; }
button { background: #164694; }
```

同一个属性收到多个设置时，浏览器按照**层叠**规则选出最终值。这里两条规则都来自同一个普通样式表，第一条还指定了一个类，优先级更高，所以卡片按钮是绿的。第二条若也改成 `.grid button`，两条优先级相同，后写的蓝色才会胜出。试完撤销这两行。

**绿色规则只写了背景色，原来的白字和圆角会消失吗？**

会保留。浏览器对每个属性分别挑选生效的声明。检查工具里如果某个属性被划掉，可以顺着同名属性找到胜出的规则。

## 一行控件和多列卡片

在文件底部接着写。

```css
.bar {
  display: flex;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
  margin-bottom: 1rem;
}
.grid {
  display: grid;
  gap: 1rem;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
}
article { display: flex; flex-direction: column; }
article button { margin-top: auto; }
@media (max-width: 30rem) {
  .bar { align-items: stretch; flex-direction: column; }
}
```

点开 `.grid` 的网格标记。最小列宽取容器宽度和 16rem 中更小的一个，auto-fit 表示看看能放下几列，1fr 表示剩余空间均分。假设可用宽度为 34rem，两列和一个间隔共需 33rem，正好放得下。缩到 32rem 时会变成一列。

Flex 帮助一条轴上的内容对齐。bar 默认水平排，空间不够允许换行。卡片内部改为竖排，按钮上方的自动外边距拿走剩余空间，底边自然对齐。

## 练习

把一个标题改成一长串连写的英文字母。在 320 像素宽的窗口检查横向滚动，再将页面放大到 200%。修复溢出，同时保留完整标题和键盘焦点。

<details>
<summary>参考解答</summary>

```css
article { min-width: 0; overflow-wrap: anywhere; }
```

min-width 允许项目收窄，overflow-wrap 允许在必要时把长词断开。不要直接裁掉标题。再用 Tab 走一遍，如果焦点轮廓被挡住，检查父元素是否设置了 overflow 为 hidden。

</details>
