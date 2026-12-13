# 第 82 课　提示词、示例与结构化输出

告诉模型“提取条件”，它可能返回一句话、一张表或一段代码。程序若要把结果填进筛选框，得先约定字段、类型、单位和缺失值的含义。

## 从句子中提取条件

“我只有半小时，地点随意”里明确的是时长上限 30 分钟。没有提到价格。“免费”与“没说价格”不能合并。先写一份给人的标注说明，再给模型一正一反两个例子。下面是可以直接使用的系统提示词。

```text
你负责提取活动条件。输入是一段用户原话。只返回一个 JSON 对象。
minutes 是时长上限，以整分钟计。free_only 表示是否只看免费活动。
没有明确说明的字段填 null。不要把时间点当作时长。
输入：半小时以内，只看免费的
输出：{"minutes":30,"free_only":true}
输入：下午三点开始，收费的也行
输出：{"minutes":null,"free_only":false}
```

用第 81 课的 generate 函数，把这段作为 system，把“周日下午有一小时”作为 prompt。和只写“提取条件”的版本比较。固定模型、参数和问题，分别记录能否解析、字段是否齐全、含义是否正确。提供少量输入输出示例的写法叫少样本提示。

## 在程序里检查结果

在第 47 课的项目环境运行下面的例子。这里用事先写好的字符串代替模型响应，故意混入一些错误。

```python
from pydantic import BaseModel, ConfigDict, Field, ValidationError

class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    minutes: int | None = Field(ge=1, le=1440)
    free_only: bool | None

def parse(text):
    try:
        return Filters.model_validate_json(text)
    except ValidationError:
        return None

for output in [
    '{"minutes":60,"free_only":null}',
    '{"minutes":"60","free_only":null}',
    '{"minutes":60}',
    '{"minutes":60,"free_only":true,"buy":true}',
    '{"minutes":180,"free_only":true}',
]:
    print(parse(output))
```

第一行和第五行通过格式检查。限定范围能挡住 -1，严格模式要求整数写成数字，额外字段也会报错。`int | None` 允许字段值为空，缺少这个字段仍然是错。对“周日下午有一小时”，第五行同时改错了时间和价格，程序只看格式发现不了。

## 从结果到交互

将解析结果放到可以修改的输入框里，给用户看“最长 60 分钟，价格不限”。解析失败时保留原文，显示手动筛选入口。用户的“不要超过一小时”和“至少一小时”方向相反，当前结构只能表示上限，应当让用户重选或扩充结构。

## 练习

增加一个室内偏好字段。怎样表示“室内外均可”“只去户外”和“没提到地点”？怎样测试一个不支持的取值？

<details>
<summary>参考解答</summary>

可选择字符串枚举。把下列导入放在类定义前，再将字段放进 Filters。旧示例也要补齐这个必填字段。

```python
from typing import Literal

class Place(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    setting: Literal["indoor", "outdoor", "any"] | None
```

分别填 `"any"`、`"outdoor"` 和 `null`。用 `{"setting":"maybe"}` 验证会得到 ValidationError。决定是否追问时，明确表示均可和完全没提过可以采取不同策略。

</details>
