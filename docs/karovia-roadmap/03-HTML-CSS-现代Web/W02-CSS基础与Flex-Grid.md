---
courseOwned: true
---

# Day35.1 · 盒模型与弹性布局

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 让搜索框占满按钮旁边的空间

给输入框写死 300 像素，窗口一窄就放不下。能不能让按钮和标签先占好位置，剩下的全给输入框？接着用上一课的表单，把这三条规则加在已有的 `</style>` 前面。

```css
form { display: flex; gap: 8px; align-items: center; }
input { flex: 1 1 0; min-width: 0; padding: 8px; }
button { flex: none; }
```

容器宽 360 像素，假设标签和按钮的外宽分别为 64 和 60，两处间隔共 16，输入框的外宽就还有 220 像素。`flex` 让浏览器沿主轴分配空间。输入框可以伸缩，按钮保留自身尺寸。`min-width: 0` 允许输入框缩到内容默认宽度以下。

**盒子到底多宽？** 默认 `width` 表示内容宽，内边距和边框另算。改用 `box-sizing: border-box`，指定的宽度就包含内边距和边框。

若下面有多行结果，每行的日期都要对齐，用网格给整组结果设置 `display: grid; grid-template-columns: 1fr auto`，标题分剩余空间，日期按内容定宽。

### 给元素量一次宽度

选中输入框，打开开发者工具里的盒模型图。从里到外依次是内容区、内边距、边框、外边距。为了单独观察盒子，在开发者工具里临时给输入框应用下面的样式。

```css
input {
  flex: none;
  width: 160px;
  padding: 8px;
  border: 1px solid;
  box-sizing: content-box;
}
```

`content-box` 下的 160 只算内容。左右内边距加上两条边框，边框到边框一共 178 像素。只把最后一行改成 `box-sizing: border-box`，外面量到的宽度变成 160，留给文字的只剩 142。两种计算都不包含外边距。

撤销临时规则，再读 `flex: 1 1 0`。三项按顺序是有剩余时的增长比例、放不下时的收缩因子和分配前的基础尺寸。这里唯一需要吃掉剩余空间的是输入框。把按钮也改成同样的 `flex`，观察多出来的宽度会分给谁。

### 从一行控件扩展到多行结果

表单里的元素沿一条轴排列，用 Flex 很方便。若想让几行结果的第二列也对齐，可以为整个列表定义共同的网格。

```html
<div class="results">
  <span>采购制度</span><time>07-01</time>
  <span>异地出差费用报销细则</span><time>06-30</time>
</div>
```

```css
.results {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 6px 12px;
  overflow-wrap: anywhere;
}
```

把 CSS 放进样式表，标记放在表单之后。第二列按日期需要的宽度分配，第一列得到剩下的空间。`minmax(0, 1fr)` 允许第一列缩小，`overflow-wrap` 让没有空格的长串也能断行。缩窄窗口，检查第二个标题换行后日期是否依旧对齐。

### 课后练习

**试一试**　给每一行单独设置 Flex，为什么中间的列仍可能错开？

<details class="course-answer">
<summary>核对思路</summary>

每一行都独立分配空间。把需要对齐的单元格放进同一个 Grid，才能共享同一组列宽。

</details>

**独立练习**

将两个间隔都加宽 4 像素。总宽不变时，输入框应少 8 像素。用浏览器布局面板核对外宽。

<!-- /course-reading -->

<details class="course-reference">
<summary>深入阅读 · 两条样式谁生效、宽度写了 100 为什么占了 124 像素等</summary>

<!-- course-material -->

<a id="原理深挖-1--层叠与特异性三元组比较不是十进制求和"></a>

## 原理深挖 1 · 两条样式谁生效

<!-- course-supplement: 原理深挖 1 · 两条样式谁生效 -->
同一来源、层和重要性下，先比较 ID 选择器的个数，再比较类、属性和伪类，最后比较标签和伪元素。排在前面的项目已经分出高低，就不再看后面。条件都相同时，后写的规则生效。

用 Python 实现三元组计算与层叠排序，验证"12 个类压不过 1 个 ID"与"同分后写赢"。这是机制模拟，浏览器层叠以 CSS 规范为准。

```python
# 机制模拟：特异性三元组与层叠排序，浏览器层叠以 CSS 规范为准
def spec(tokens):
    a = b = c = 0
    for t in tokens:
        if t == '*' or t in ('>', '+', '~'):
            continue                      # 通用选择器与组合符不计入
        if t.startswith('#'): a += 1      # ID
        elif t[0] in '.[:': b += 1        # 类/属性/伪类
        else: c += 1                      # 标签/伪元素
    return (a, b, c)

def winner(rules):
    # rules: (选择器 token 列表, 声明值, 源码顺序)；同来源、无 !important
    return max(rules, key=lambda r: (spec(r[0]), r[2]))[1]

twelve_classes = ['.x'] * 12
one_id = ['#app']
print(spec(twelve_classes), spec(one_id))
assert spec(twelve_classes) == (0, 12, 0)
assert 12 * 10 > 1 * 100                  # 十进制求和会误判类赢
assert winner([(twelve_classes, 'red', 0), (one_id, 'blue', 1)]) == 'blue'

print(winner([(['.btn'], 'red', 0), (['button', '.btn'], 'blue', 1)]))
assert spec(['button', '.btn']) > spec(['.btn'])

print(winner([(['.btn'], 'red', 0), (['.btn'], 'green', 1)]))
assert winner([(['.btn'], 'red', 0), (['.btn'], 'green', 1)]) == 'green'
assert spec(['*']) == (0, 0, 0)
```

```text
(0, 12, 0) (1, 0, 0)
blue
green
```

`(0,12,0)` 字典序小于 `(1,0,0)`，尽管 12×10>100；加标签名、后写源码各在自己的比较档位上取胜。

最常见的误解是把特异性当十进制求和——规范承诺的是逐位字典序比较，各分量没有上限也不进位。`!important` 不是加特异性，而是把声明挪进更高的比较档位，所以能"核平"行内样式。行内样式在真实规范里是独立于所有选择器的更高档位，表中"1,0,0,0"只是教学写法。`:is()`/`:not()` 取参数里最高的特异性，`:where()` 恒为 (0,0,0)——这正是 2.5 说它"优先级为 0"的机制。组合符 `>`、`+`、`~` 与 `*` 本身不计数。现代 CSS 还有层叠层（`@layer`）排在特异性之前参与排序，遇到时以 MDN 的层叠文档为准。
<!-- /course-supplement -->

<a id="原理深挖-2--box-sizingwidth-到底规定的是哪一层的宽度"></a>

## 原理深挖 2 · 宽度写了 100 为什么占了 124 像素

<!-- course-supplement: 原理深挖 2 · 宽度写了 100 为什么占了 124 像素 -->
假设左右内边距各 10 像素、边框各 2 像素。默认内容宽度为 100 时，外宽就是 `100 + 20 + 4 = 124`。设为 `border-box` 后，同样的 100 包含边框和内边距，内容还剩 76。

用 Python 实现两种 sizing 模式的尺寸记账，验证 244/200/156 与钳制边界。这是机制模拟，浏览器布局以 CSS 规范为准。

```python
# 机制模拟：两种 box-sizing 的尺寸记账，浏览器布局以 CSS 规范为准
def content_width(width, padding, border, sizing):
    if sizing == 'content-box':
        return width                      # width 记在内容层
    return max(0, width - 2 * padding - 2 * border)  # 记在边框层，内容反推且不为负

def footprint(width, padding, border, sizing):
    return content_width(width, padding, border, sizing) + 2 * padding + 2 * border

print(footprint(200, 20, 2, 'content-box'))
print(footprint(200, 20, 2, 'border-box'))
print(content_width(200, 20, 2, 'border-box'))
assert footprint(200, 20, 2, 'content-box') == 244
assert footprint(200, 20, 2, 'border-box') == 200
assert content_width(200, 20, 2, 'border-box') == 156

print(footprint(200, 120, 2, 'border-box'))
assert footprint(200, 120, 2, 'border-box') == 244   # 内容钳到 0，仍然溢出

parent_content = 500
print(parent_content * 50 // 100)                    # width:50% 相对父内容宽
assert parent_content * 50 // 100 == 250
```

```text
244
200
156
244
250
```

content-box 占地 244；border-box 占地回到 200、内容只剩 156；padding 120 时内容钳到 0、占地 244 照样溢出。

误解一："border-box 把 padding 变没了"——没有，它只改记账口径，视觉内边距一点没少。误解二：把 margin 算进宽度——margin 在盒子之外，纵向相邻外边距还会折叠取最大值而非相加，这正是文末常见错误表第 4 行。`* { box-sizing: border-box }` 是用通用选择器直接命中每个元素而不是继承（box-sizing 本身不继承），所以连伪元素也覆盖。组件库常见的 `html` 设值加 `*` 继承写法效果类似但机制不同。百分比高度比宽度更苛刻：父高度不确定时 `height: %` 无法解析，这是"居中失败"除了"父元素没设高度"之外的另一层原因。
<!-- /course-supplement -->

<a id="原理深挖-3--行盒与格式化上下文inline-为什么设不了宽高img-为什么有空隙"></a>

## 原理深挖 3 · 图片下面为什么常有一条缝

<!-- course-supplement: 原理深挖 3 · 图片下面为什么常有一条缝 -->
普通行内文字按基线排列，基线下面要给字母下伸的部分留空间。行内图片默认也参与这种排列。单独展示的图片可以设为 `display: block`，就不再占用这一行的基线空间。

用 Python 模拟行盒高度记账与 inline 宽度规则。这是机制模拟，浏览器布局以 CSS 规范为准。

```python
# 机制模拟：行盒高度记账与 inline 宽度规则，浏览器布局以 CSS 规范为准
def line_box_height(parts):
    # parts: 每个行内参与者的 (ascent, descent)，相对基线
    return max(a for a, _ in parts) + max(d for _, d in parts)

text = (14, 4)             # 16px 字体：基线上 14、下 4（留给 g/y 尾巴）
img_baseline = (100, 0)    # vertical-align:baseline：图片底边坐在基线上
h_inline = line_box_height([text, img_baseline])
h_block = 100              # display:block：退出行布局，高度就是自身
print(h_inline, h_block, h_inline - h_block)
assert h_inline == 104 and h_inline - h_block == 4   # 空隙恰好等于降部

def inline_width(content_w, declared_w):
    return content_w       # 非替换 inline：width 声明不适用，被忽略

def block_width(declared_w, parent_w):
    return declared_w if declared_w is not None else parent_w

print(inline_width(40, 200), block_width(200, 500))
assert inline_width(40, 200) == 40
assert block_width(None, 500) == 500   # block 不设宽默认填满父内容区
```

```text
104 100 4
40 200
```

行盒 104 = 图片 100 + 降部 4，空隙恰好等于降部；inline 宽度无视声明的 200 取内容 40，block 不设宽则填满父级 500。

空隙不是 margin/border/padding，开发者工具的盒模型面板全是 0，必须从行盒机制推理。inline 元素的纵向 padding/border 会绘制但不撑开行高，可能压到相邻行——"不适用"只针对宽高，别推广成"inline 什么盒模型都没有"。替换元素是例外：img、input、video 虽是行内级却可设宽高。还有一条容易漏掉的规则：父元素设 `display: flex` 或 `grid` 后，子项的 display 会被"块化"，子项上写的 inline 被忽略，所以 Flex 容器里不存在"设不了宽高"的问题。
<!-- /course-supplement -->

<a id="原理深挖-4--包含块与层叠上下文absolute-相对谁z-index-跟谁比"></a>

## 原理深挖 4 · 层级很高为什么还被挡住

<!-- course-supplement: 原理深挖 4 · 层级很高为什么还被挡住 -->
绝对定位先要找到计算坐标的参照区域，常见的是最近的定位祖先。谁盖住谁还要看层叠上下文。两个父元素各成一层时，先比较父层，下面那一层的孩子再大也无法单靠 `z-index` 跑到上层前面。

用 Python 模拟包含块查找与层叠链比较。这是机制模拟，浏览器行为以 CSS 规范为准。

```python
# 机制模拟：包含块查找与层叠链比较，浏览器行为以 CSS 规范为准
def containing_block(ancestors, position):
    # ancestors 由近到远: (名字, position, 是否有 transform)
    if position == 'fixed':
        for name, pos, tf in ancestors:
            if tf:                     # transform 祖先劫持 fixed 的包含块
                return name
        return 'viewport'
    for name, pos, tf in ancestors:
        if pos != 'static' or tf:      # 不止 relative：任何非 static 都算
            return name
    return 'initial(root)'

ancestors = [('card', 'static', False), ('panel', 'relative', False), ('body', 'static', False)]
print(containing_block(ancestors, 'absolute'))
assert containing_block(ancestors, 'absolute') == 'panel'
print(containing_block(ancestors, 'fixed'))
assert containing_block(ancestors, 'fixed') == 'viewport'
tf_ancestors = [('card', 'static', True), ('body', 'static', False)]
print(containing_block(tf_ancestors, 'fixed'))
assert containing_block(tf_ancestors, 'fixed') == 'card'

child = (1, 999)   # 父上下文 z=1，子元素在内部 z=999
sibling = (2,)     # 兄弟上下文 z=2
print(child < sibling)
assert child < sibling   # 字典序先比所属上下文的层级：子元素画在下面
```

```text
panel
viewport
card
True
```

absolute 找到 panel；fixed 正常解析到视口、出现 transform 祖先后解析到 card；`(1,999) < (2,)` 证明子元素飞不出父上下文。

"z-index 只对定位元素生效"是简化口诀：规范同时允许 Flex/Grid 子项使用 z-index（即使 position 是 static），这是标准明文规定的例外。建立层叠上下文的属性远不止 z-index——transform、opacity<1、filter 等都会，本节 `.modal` 居中示例用的 transform 本身就建立了一个上下文。sticky 不脱离文档流、原位保留，与 absolute 的"飘走"不同。调试"z-index 不生效"时，先沿祖先链找意外的层叠上下文，而不是盲目加大数字。
<!-- /course-supplement -->

<a id="原理深挖-5--flex-主轴分配growshrinkbasis-的三步记账"></a>

## 原理深挖 5 · 弹性布局怎样分余下的宽度

<!-- course-supplement: 原理深挖 5 · 弹性布局怎样分余下的宽度 -->
两项起始宽度各 100，容器宽 500，空余 300。增长系数分别为 1 和 2，在没有其他限制时就各分到 100 和 200。空间不足时则要结合收缩系数和各自的基础尺寸计算，还会受最小宽度限制。

用 Python 实现这三步记账（单趟简化版），验证比例分配、加权收缩与 min 钳制。这是机制模拟，浏览器布局以 CSS 规范为准。

```python
# 机制模拟：Flex 主轴尺寸协商（单趟简化版），浏览器布局以 CSS 规范为准
def flex_main_sizes(container, items, gaps=0):
    # items: (basis, grow, shrink, min_size)
    free = container - sum(b for b, g, s, m in items) - gaps
    sizes = [b for b, g, s, m in items]
    if free > 0:
        total = sum(g for b, g, s, m in items)
        if total:
            sizes = [b + free * g / total for b, g, s, m in items]
    elif free < 0:
        weights = [s * b for b, g, s, m in items]    # shrink 按 basis 加权
        total = sum(weights)
        if total:
            sizes = [max(m, b + free * w / total)
                     for (b, g, s, m), w in zip(items, weights)]
    return sizes

r = flex_main_sizes(600, [(200, 1, 1, 0), (100, 1, 1, 0), (100, 2, 1, 0)])
print(r)                                # 剩余 200 按 1:1:2 分
assert r == [250.0, 150.0, 200.0]

r = flex_main_sizes(600, [(0, 1, 1, 0)] * 3)
print(r)                                # flex:1 → basis 0，三等分与内容无关
assert r == [200.0, 200.0, 200.0]

r = flex_main_sizes(300, [(400, 0, 1, 0), (200, 0, 1, 0)])
print(r)                                # 溢出 300 按 2:1 扣，不是平摊
assert r == [200.0, 100.0]

r = flex_main_sizes(240, [(400, 0, 1, 180), (200, 0, 1, 0)])
print(r)                                # min 钳制：160 被抬回 180
assert r == [180, 80.0] and sum(r) == 260 > 240   # 收不下去 → 溢出
```

```text
[250.0, 150.0, 200.0]
[200.0, 200.0, 200.0]
[200.0, 100.0]
[180, 80.0]
```

剩余 200 按 1:1:2 分得 250/150/200；basis 0 时三等分 200；溢出 300 按 2:1 扣得 200/100；min 180 钳制后总和 260 超出容器 240，复现"收不下去就溢出"。

`flex: 1` 是 `1 1 0%` 而不是 `1 1 auto`，混用是"平分不等宽"的高频来源。真实规范对 min/max 违例有"冻结违例项再重新分配"的循环，实验是单趟简化版，极端数值会与浏览器有出入，但加权方向一致。gap 在分配前就被扣掉，所以"剩余空间"不是容器宽。`justify-content` 只在分配完还有剩余空间时起作用——grow 把剩余吃光后它就无事可做，这解释了"设了 flex:1 之后 space-between 失效"的困惑。
<!-- /course-supplement -->

<a id="原理深挖-6--grid-轨道尺寸frauto-fit-与网格线编号"></a>

## 原理深挖 6 · 网格里的 1fr 有多宽

<!-- course-supplement: 原理深挖 6 · 网格里的 1fr 有多宽 -->
容器宽 620，先扣除 20 的列间距。若剩下两列是 `1fr 2fr` 且内容最小宽度不妨碍分配，600 就按一比二分成 200 和 400。用 `auto-fit` 配合 `minmax` 还能根据可用宽度决定一行放几列。

用 Python 模拟 fr 记账、auto-repeat 计数与 auto-fit 塌缩。这是机制模拟，浏览器布局以 CSS 规范为准。

```python
# 机制模拟：Grid 轨道尺寸与 auto-repeat 计数，浏览器布局以 CSS 规范为准
def resolve_fr(container, fixed, frs, gap):
    free = container - sum(fixed) - gap * (len(fixed) + len(frs) - 1)
    total = sum(frs)
    return [free * f / total for f in frs]

r = resolve_fr(800, [200, 100], [1], 16)
print(r)                                # 1fr = 468，不是 800/3
assert r == [468.0]

def auto_repeat_count(container, min_track, gap):
    # N 条轨道 + N-1 个 gap 塞得下：N*(min+gap) <= container+gap
    return (container + gap) // (min_track + gap)

n = auto_repeat_count(1000, 240, 16)
print(n)
assert n == 3                           # 4 条需 4*240+3*16=1008 > 1000

fill = (1000 - 2 * 16) / 3              # auto-fill：保留 3 条轨道平分
fit = (1000 - 16) / 2                   # auto-fit：空轨道与相邻 gap 塌缩，2 条分
print(round(fill, 2), round(fit, 2))
assert fit == 492.0 and fit > fill

def span(start, end):                   # n 列有 n+1 条线，1/3 跨 2 列
    return end - start
print(span(1, 3))
assert span(1, 3) == 2
```

```text
[468.0]
3
322.67 492.0
2
```

1fr 解析为 468 而非 800/3；1000px 塞下 3 条 240 轨道；两张卡时 auto-fit 各得 492、宽于 auto-fill 的 322.67；`1/3` 跨 2 列。

把 fr 当百分比是最常见误解——它只分扣掉固定轨道与 gap 后的剩余。auto-fit 与 auto-fill 在轨道被占满时行为完全相同，差异只在出现空轨道时显现。minmax 的下限是硬承诺，容器比 240 还窄时轨道照样溢出，响应式还要配合容器最小宽处理。线号可以为负：`-1` 是最后一条线，`1 / -1` 表示跨满整行，这是规范保证的稳定写法，不受列数变化影响。
<!-- /course-supplement -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W02-CSS%E5%9F%BA%E7%A1%80%E4%B8%8EFlex-Grid.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
