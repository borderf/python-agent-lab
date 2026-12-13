# 第 07 课　分支与循环的应用

下面四道例题分别使用试除、枚举、递推和逐位取数。做题时先写出变量的含义，再判断哪些变量会在下一轮变化。

## 例题一　判断一个整数是不是素数

素数是大于 1 且只有 1 和自身两个正因数的整数。若 n 可以写成两个大于 1 的整数相乘，其中较小的一个一定不超过 n 的平方根。两个因数都大于平方根时，乘积就会超过 n。

```python
from math import isqrt

for n in (-1, 0, 1, 2, 4, 17, 49):
    prime = n >= 2
    if prime:
        for divisor in range(2, isqrt(n) + 1):
            if n % divisor == 0:
                prime = False
                break
    print(n, prime)
```

只有 2、17 对应 True。isqrt 返回非负整数平方根的向下取整结果。49 要试到 7，range 的终点必须加一。1 没有需要尝试的除数，却也不属于素数，所以一开始就要处理下界。import 的作用是引入其他模块提供的功能。

## 例题二　两种邮票

有 2 元和 5 元两种邮票，每种数量不限，凑成 18 元有多少种方法？

```python
for five in range(18 // 5 + 1):
    left = 18 - five * 5
    if left % 2 == 0:
        print(five, left // 2)
```

五元票最多三张。每固定一个张数，剩余金额就决定了两元票的张数。得到两组解，分别为 0 张和 9 张、2 张和 4 张。可以枚举两个变量的题目，若有等式约束，常能少枚举一层。

## 例题三　递推

一段楼梯每次可以登一级或两级。到第 n 级的最后一步，只可能从 n-1 或 n-2 级出发，两组方法没有重叠。把到达第 0 级的空走法计为一种。

```python
previous, current = 1, 1
for step in range(2, 7):
    previous, current = current, previous + current
    print(step, current)
```

右边两个值都用更新前的数据算出。走到第 2 至第 6 级的方法数为 2、3、5、8、13。

## 例题四　判断回文数

把非负整数从右向左读，若结果与原数相等，就称它为回文数。以 12021 为例。每次取出个位，接到新数的末尾，再把原来工作用的数去掉个位。

```python
original = 12021
number = original
reverse = 0
while number > 0:
    digit = number % 10
    reverse = reverse * 10 + digit
    number //= 10
print(original, reverse, original == reverse)
```

| 取出的数位 | 1 | 2 | 0 | 2 | 1 |
| --- | --- | --- | --- | --- | --- |
| 拼成的新数 | 1 | 12 | 120 | 1202 | 12021 |
| 剩余的数 | 1202 | 120 | 12 | 1 | 0 |

original 保留最初的输入。若直接修改 original，结束时只剩下 0，最后的比较就失去了依据。再用 0 和 120 验证。0 不进入循环，初值恰好满足条件。120 得到 21，最前面的 0 在整数里没有保留。

## 练习

统计从 2 到 100 一共有多少个素数。再将邮票题改成两种都至少买一张，列出结果。

<details>
<summary>参考解答</summary>

素数题把外层输入改为 `range(2, 101)`，循环前写 `count = 0`，内层判定结束后用 `if prime: count += 1`，最后得到 25。邮票题从 1 开始枚举五元票，并要求 left 为正偶数，唯一解为两张五元、四张两元。

</details>
