---
courseOwned: true
---

# Day35.2 · 响应式页面

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 搜索框在手机上挤成一团怎么办？

把窗口慢慢缩窄。输入框已经能缩小，可小到看不清字时怎么办？让表单改成上下排列。在页面头部加入 `<meta name="viewport" content="width=device-width, initial-scale=1">`，再把这段规则放在原有样式之后。

```css
button { transition: transform 150ms; }
button:active { transform: translateY(2px); }
@media (max-width: 32rem) {
  form { flex-direction: column; align-items: stretch; }
}
@media (prefers-reduced-motion: reduce) {
  button { transition: none; }
  button:active { transform: none; }
}
```

把窗口拖窄，满足媒体条件时，标签、输入框和按钮从横排变成竖排。同一属性有多条规则时，浏览器会考虑来源、层叠层、优先级等条件。这里两个 `form` 选择器权重相同，后写的对齐规则生效。

按下按钮时，`transform` 改变绘制位置，周围元素仍按原来的位置排布。若改成增加按钮高度，下面的结果就可能被挤动。

### 怎样选出合适的切换点

先把查询按钮改成“查询最近更新的制度”，逐渐缩窄窗口。记下标签开始换行或输入框小到读不清内容时的宽度。换回两个字的按钮，这个宽度很可能变了。这就是为什么要拿实际内容来试。

如果浏览器初始字号是 16 像素，媒体查询里的 `32rem` 对应 512 像素。分别试 511、512、513 像素。前两次命中 `max-width`，第三次回到横排。打开开发者工具选中表单，核对最终生效的 `flex-direction`。

竖排时主轴也跟着转了方向。原来用于分宽度的 `flex` 现在影响高度。若想让输入框保持自然高度，可以把 `input { flex: none; }` 放进窄屏规则里，再检查横排是否仍然能填满。

### 一个很容易漏掉的设置

检查文档头部有没有 `<meta name="viewport" content="width=device-width, initial-scale=1">`。在移动设备上，这会影响浏览器用于布局的视口宽度。若页面整体像被缩成了缩略图，先检查这行，再调字号。

把模拟视口宽度改到断点前后各一个像素，分别输入一长串连续字母、把浏览器文字放大、用键盘走过整个表单。长标题可以换行，按钮文字要完整，当前焦点仍要看得见。若只有某个宽度出现滚动条，逐个查看输入框、标签与间距的实际宽度。

### 课后练习

**试一试**　想知道断点应该定在哪，先测什么？

<details class="course-answer">
<summary>核对思路</summary>

用最长标签、窄窗口和放大后的文字试排。找到控件开始重叠或难以点击的宽度，在那之前切换布局。设备名称不能替你确定这个值。

</details>

**阶段验收**　把窗口缩到 320 像素，再放大文字。标签和按钮应完整可见，键盘仍能提交。保存这个页面，后面只给它加行为。

<!-- /course-reading -->

<details class="course-reference">
<summary>深入阅读 · 同一个颜色变量为什么能显示不同颜色、同一张卡片放进侧栏就变窄怎么办等</summary>

<!-- course-material -->

<a id="原理深挖-1--自定义属性继承与求值时替换"></a>

## 原理深挖 1 · 同一个颜色变量为什么能显示不同颜色

<!-- course-supplement: 原理深挖 1 · 同一个颜色变量为什么能显示不同颜色 -->
在根元素定义 `--ink`，子元素通常会继承它。在某个区域重新定义，里面的 `color: var(--ink)` 就用这个区域的值。把默认色写成 `var(--ink, black)` 可以处理变量缺失。

用纯 Python 模拟继承链与 var() 替换，验证局部覆盖、根节点改动传播与兜底值。这是机制模拟，浏览器行为以 CSS 规范/MDN 为准。

```python
# 机制模拟：自定义属性的继承链与求值时替换，浏览器行为以 CSS 规范/MDN 为准
def inherit(decls, parent_values):
    values = dict(parent_values)   # 先继承父元素的计算值
    values.update(decls)           # 自身声明参与级联，覆盖同名变量
    return values

def var(name, values, fallback=None):
    if name in values:
        return values[name]
    return fallback if fallback is not None else "unset"  # 求值时失效 → unset

root = inherit({"--gap": "16px"}, {})          # :root
card = inherit({"--gap": "24px"}, root)        # .card 局部覆盖
compact = inherit({"--gap": "12px"}, card)     # .card.compact 再覆盖
button = inherit({}, root)                     # 无声明，纯继承

print(var("--gap", card), var("--gap", compact), var("--gap", button))
assert (var("--gap", card), var("--gap", compact), var("--gap", button)) == ("24px", "12px", "16px")

root = inherit({"--gap": "20px"}, root)        # JS 改 :root，下游沿继承链重算
print(var("--gap", inherit({}, root)))
assert var("--gap", inherit({}, root)) == "20px"

print(var("--missing", root), var("--missing", root, "8px"))
assert var("--missing", root) == "unset"
assert var("--missing", root, "8px") == "8px"
```

```text
24px 12px 16px
20px
unset 8px
```

同一条继承链上三个元素各取各的值；改根节点后纯继承的 button 立刻跟着变；未定义变量无兜底时得到 unset，有兜底则用兜底值。

最常见的误解是把 var() 当成 Sass 那种编译期文本替换——Sass 变量编译后就消失，CSS 变量运行时活着，能被媒体查询覆盖、被 JS 读写。自定义属性名区分大小写，`--Gap` 与 `--gap` 是两个变量。未注册的自定义属性做动画时只能离散跳变（默认在 50% 处直接切换），想平滑插值需用 `@property` 注册类型，这是较新的标准能力，用前查兼容性。继承与替换时机是规范承诺。重算的批处理与性能优化属于浏览器实现细节。
<!-- /course-supplement -->

<a id="原理深挖-2--容器查询查询对象从视口换成最近容器"></a>

## 原理深挖 2 · 同一张卡片放进侧栏就变窄怎么办

<!-- course-supplement: 原理深挖 2 · 同一张卡片放进侧栏就变窄怎么办 -->
媒体查询看到的是窗口宽度，侧栏变窄时窗口可能没变。给外层设置 `container-type: inline-size`，里面的卡片就能通过 `@container` 查询符合条件的祖先容器宽度，再选择横排或竖排。

用 Python 模拟"沿树向上找最近容器"与视口查询，对比同款组件在两个容器里的答案。这是机制模拟，浏览器行为以 CSS 规范/MDN 为准。

```python
# 机制模拟：容器查询沿 DOM 向上找最近容器，浏览器行为以 CSS 规范/MDN 为准
tree = {
    "viewport": {"parent": None,       "width": 1280, "container": False},
    "sidebar":  {"parent": "viewport", "width": 300,  "container": True},
    "main":     {"parent": "viewport", "width": 800,  "container": True},
    "card_a":   {"parent": "sidebar",  "width": None, "container": False},
    "card_b":   {"parent": "main",     "width": None, "container": False},
    "inner":    {"parent": "card_b",   "width": None, "container": False},
}

def nearest_container(node):
    cur = tree[node]["parent"]                 # 查询对象永远是祖先，不能是自己
    while cur is not None:
        if tree[cur]["container"]:
            return cur
        cur = tree[cur]["parent"]
    return None

def container_query(node, min_width):
    c = nearest_container(node)
    return c is not None and tree[c]["width"] >= min_width

def media_query(min_width):
    return tree["viewport"]["width"] >= min_width   # 媒体查询只看视口，全页一个答案

print(media_query(400), media_query(400))
print(container_query("card_a", 400), container_query("card_b", 400))
assert media_query(400) is True
assert container_query("card_a", 400) is False      # 侧栏里的同款卡片
assert container_query("card_b", 400) is True       # 主区里的同款卡片

print(nearest_container("inner"))                   # 嵌套元素找"最近"的容器
assert nearest_container("inner") == "main"

tree["main"]["container"] = False                   # 撤销 container-type 声明
print(container_query("card_b", 400))
assert container_query("card_b", 400) is False
```

```text
True True
False True
main
False
```

媒体查询对两张卡片给同一个 True；容器查询在侧栏给 False、主区给 True；嵌套的 inner 找到的是最近的 main；撤销容器声明后查询立刻失效。

`container-type: size` 会同时包含两个轴，块轴尺寸也变得与内容无关——不显式给高度时元素会塌缩成 0，这是最常见的翻车点。`inline-size` 只包含行轴，高度仍由内容撑开，多数场景优先用它。容器查询不取代媒体查询：页面级布局、`prefers-color-scheme` 这类环境偏好仍归 `@media` 管。另外"最近"按 DOM 祖先关系判定，与视觉位置无关。containment 斩断循环依赖是规范承诺。求值结果的缓存与失效策略是实现细节。
<!-- /course-supplement -->

<a id="原理深挖-3--transform-与渲染管线为什么不触发重排"></a>

## 原理深挖 3 · 移动按钮会挤走旁边的文字吗

<!-- course-supplement: 原理深挖 3 · 移动按钮会挤走旁边的文字吗 -->
改宽度可能迫使后面的文字重新换行。`transform: translateX(10px)` 改变按钮的显示位置，布局仍保留原来的空间。因此移动后的按钮也可能盖住邻居。

用阶段计数器统计 60 帧里各阶段的失效次数，对比 left 动画与独立层 transform 动画。这是机制模拟，浏览器行为以 CSS 规范/MDN 为准。

```python
# 机制模拟：渲染管线阶段计数器，浏览器行为以 CSS 规范/MDN 为准
STAGES = ["style", "layout", "paint", "composite"]

def frames_for(prop, own_layer):
    counts = dict.fromkeys(STAGES, 0)
    for _ in range(60):                        # 模拟 60 帧
        if prop == "transform" and own_layer:
            counts["composite"] += 1           # 合成器线程改层矩阵，主线程零工作（理想情况）
            continue
        counts["style"] += 1
        if prop in ("left", "width"):
            counts["layout"] += 1              # 几何变化 → 重排
            counts["paint"] += 1               # 像素失效 → 重绘
        elif prop == "transform":
            counts["paint"] += 1               # 无独立层时仍可能重绘
        counts["composite"] += 1
    return counts

left = frames_for("left", own_layer=False)
transform = frames_for("transform", own_layer=True)
print(left)
print(transform)
assert left["layout"] == 60 and left["paint"] == 60
assert transform["layout"] == 0 and transform["paint"] == 0 and transform["style"] == 0
assert transform["composite"] == 60

# transform 不改布局盒：文档流位置不动，只有视觉位置偏移
layout_box = {"x": 100, "y": 40}
visual = {"x": layout_box["x"] + 120, "y": layout_box["y"]}   # translateX(120px)
print(layout_box, visual)
assert layout_box == {"x": 100, "y": 40}
```

```text
{'style': 60, 'layout': 60, 'paint': 60, 'composite': 60}
{'style': 0, 'layout': 0, 'paint': 0, 'composite': 60}
{'x': 100, 'y': 40} {'x': 220, 'y': 40}
```

left 动画每帧四阶段全跑；理想的独立层 transform 只动合成；布局盒仍在 (100,40)，视觉位置已到 (220,40)——"不影响文档流"直接可见。

"transform 一定快"是误解：是否提升为独立层由浏览器决定，这是实现细节而非规范承诺。未提升时 transform 变化仍可能触发重绘（实验里 `own_layer=False` 的分支）。`will-change: transform` 是提前提升的提示，但每层都占内存，全局滥用是反模式——应在动画即将开始时加、结束后移除。另一个易踩的边界：transform 会创建层叠上下文，并成为 fixed/absolute 后代的包含块——给祖先加了 transform，内部 `position: fixed` 的元素会相对它定位而不是视口。四阶段划分是主流浏览器的共同模型。具体提升策略以各浏览器实现为准。
<!-- /course-supplement -->

<a id="原理深挖-4--过渡插值与-cubic-bezier进度映射而非速度曲线"></a>

## 原理深挖 4 · 过渡动画怎样算出中间值

<!-- course-supplement: 原理深挖 4 · 过渡动画怎样算出中间值 -->
从 0 移到 100 像素，匀速过渡到一半时位置是 50。若缓动函数在这一刻给出的进度是 0.8，位置就是 80。贝塞尔曲线把时间进度换成属性进度，曲线的斜率反映变化快慢。

用 Python 实现 cubic-bezier 求值（二分法解 x(u)=t），断言端点与单调性，再采样一次过冲过渡。这是机制模拟，浏览器行为以 CSS 规范/MDN 为准。

```python
# 机制模拟：cubic-bezier 求值与过渡采样，浏览器行为以 CSS 规范/MDN 为准
def bezier(p1, p2, u):
    # 端点固定 P0=(0,0)、P3=(1,1)；B(u) = 3(1-u)^2*u*P1 + 3(1-u)*u^2*P2 + u^3
    x1, y1 = p1
    x2, y2 = p2
    x = 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u * u * x2 + u ** 3
    y = 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u * u * y2 + u ** 3
    return x, y

def timing(p1, p2, t):
    # t 是时间进度：二分找参数 u 使 x(u)=t，再取 y(u) 作为值进度
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if bezier(p1, p2, mid)[0] < t:
            lo = mid
        else:
            hi = mid
    return bezier(p1, p2, (lo + hi) / 2)[1]

linear = ((0.0, 0.0), (1.0, 1.0))
ease_out = ((0.0, 0.0), (0.58, 1.0))
bounce = ((0.68, -0.55), (0.27, 1.55))

for curve in (linear, ease_out, bounce):
    assert abs(timing(*curve, 0.0)) < 1e-9          # 端点承诺：0 -> 0
    assert abs(timing(*curve, 1.0) - 1.0) < 1e-9    # 端点承诺：1 -> 1
print("端点断言通过：三条曲线都是 0->0、1->1")

print(round(timing(*linear, 0.5), 3), round(timing(*ease_out, 0.5), 3))
assert timing(*ease_out, 0.5) > 0.5                 # 半程时间已走过大半路程

ys = [timing(*bounce, i / 100) for i in range(101)]
print(min(ys) < 0, max(ys) > 1)
assert min(ys) < 0 and max(ys) > 1                  # y 越界 → 值会"冲过头"

# 过渡采样：scale 1 -> 1.1，过冲曲线中途超过终点再回落
start, end = 1.0, 1.1
samples = [start + (end - start) * timing(*bounce, i / 10) for i in range(11)]
print([round(v, 3) for v in samples])
assert max(samples) > end
assert abs(samples[-1] - end) < 1e-9
```

```text
端点断言通过：三条曲线都是 0->0、1->1
0.5 0.685
True True
[1.0, 0.993, 0.991, 0.995, 1.014, 1.06, 1.094, 1.107, 1.109, 1.106, 1.1]
```

ease-out 半程时间走了 68.5% 的路程；弹跳曲线的 scale 先缩到 0.991（低于起点，"下蹲"），再冲到 1.109（超过终点），最后精确落回 1.1——端点承诺不受过冲影响。

控制点 x 超出 [0,1] 会让整条时间函数非法（回退为 ease），而不是"更夸张"。y 越界合法，但属性自身是否允许越界值是另一回事——scale 可以过冲，opacity 会在 0–1 处被钳制。过渡中途反向（鼠标移开）时规范定义了 reversing 行为：按当前位置缩短时长折返，而不是从头再来。不要把 ease-in 读成"启动快"：in 是慢进、out 是慢出。`@starting-style` 与 `transition-behavior: allow-discrete` 是较新的标准，正在放开"入场动画"的限制，用前查兼容性。插值公式与端点保证是规范承诺。帧调度与重定目标的细节属于实现。
<!-- /course-supplement -->

<a id="原理深挖-5--关键帧动画分段插值与-fill-mode-的语义"></a>

## 原理深挖 5 · 动画结束为什么又跳回去

<!-- course-supplement: 原理深挖 5 · 动画结束为什么又跳回去 -->
关键帧只规定动画期间在各时刻采用的值。动画结束后默认重新使用普通样式。`animation-fill-mode: forwards` 会保留最后生效的关键帧效果，反向播放时最后停下的可能是起始帧。

用 Python 模拟关键帧采样、分段缓动、fill-mode 与 alternate 反向。这是机制模拟，浏览器行为以 CSS 规范/MDN 为准。

```python
# 机制模拟：关键帧采样、分段缓动与 fill-mode，浏览器行为以 CSS 规范/MDN 为准
bounce = [(0.0, 0), (0.5, -30), (1.0, 0)]   # translateY(px)
rise = [(0.0, 0), (1.0, -30)]

def sample(progress, keyframes, easing=lambda p: p):
    for (t0, v0), (t1, v1) in zip(keyframes, keyframes[1:]):
        if progress <= t1:
            local = (progress - t0) / (t1 - t0)    # 段内局部进度
            return v0 + (v1 - v0) * easing(local)  # 缓动作用于每一段内部
    return keyframes[-1][1]

print(sample(0.25, bounce), sample(0.75, bounce))
assert sample(0.25, bounce) == -15 and sample(0.75, bounce) == -15

ease = lambda p: p * p * (3 - 2 * p)               # 用 smoothstep 近似"慢-快-慢"
print(round(sample(0.25, bounce, ease), 3), round(sample(0.125, bounce, ease), 3))
assert sample(0.25, bounce, ease) == -15.0         # 段中点仍是中点
assert sample(0.125, bounce, ease) != -7.5         # 但段内四分之一点不再是线性值

# fill-mode：动画结束后，none 回到基础值，forwards 保留最后一帧
base = 0
def after_end(fill_mode, last):
    return last if fill_mode in ("forwards", "both") else base

print(after_end("none", rise[-1][1]), after_end("forwards", rise[-1][1]))
assert after_end("none", rise[-1][1]) == 0
assert after_end("forwards", rise[-1][1]) == -30

# alternate：第 2 次迭代（奇数轮）整体进度反向
p = 1 - 0.25
print(sample(p, rise))
assert sample(p, rise) == -22.5
```

```text
-15.0 -15.0
-15.0 -4.688
0 -30
-22.5
```

线性采样两段的中点都是 -15；加分段缓动后段中点不变、段内四分之一点从线性的 -7.5 偏到 -4.688（起步慢）；结束后 none 回 0、forwards 留 -30；第 2 次迭代走到 25% 时间等于正向 75% 的位置。

缺 0% 或 100% 关键帧时，浏览器用基础计算样式自动补齐，所以"只写 50%"合法。最大的误解是把 forwards 读成"停在最后一帧"：时钟已正常走完，只是值继续应用。`infinite` 永不结束，forwards 永远没机会生效，想真正定格画面用 `animation-play-state: paused`。动画值在活跃期覆盖普通作者声明（但低于 `!important`），"为什么改类名改不动颜色"常是动画还在应用值。关键帧插值与 fill 语义是规范承诺。能否 off-main-thread 合成优化是实现细节。
<!-- /course-supplement -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W03-CSS%E8%BF%9B%E9%98%B6%E4%B8%8E%E5%8A%A8%E7%94%BB.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
