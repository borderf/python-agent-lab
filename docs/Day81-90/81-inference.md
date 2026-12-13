# 第 81 课　本地推理服务与对话接口

今天把模型当作一个能接收 HTTP 消息的独立程序，先让它改写一句界面提示。前面训练的分类器仍是独立实验。这里使用别人已经训练好的模型，运行它产生结果的过程叫推理。

## 模型为什么知道刚说过的话，又会突然忘记

第 72 课的程序会依据样本调整权重，那叫**训练**。本课的程序把消息交给已经训练好的模型，请它生成一次回答，那叫**推理**。这次可以参考的文字、规则和历史消息共同组成**上下文**。你写给模型的任务说明和示例通常叫**提示词**。

假设第一轮告诉助手“我选了室内速写”，第二轮只问“需要带什么”。如果程序只发送第二句，模型看到的文字里就缺少活动名。想让它承接上文，可以把必要的前一轮消息也放进这次请求，或明确写成“室内速写需要带什么”。

本课的脚本每次独立发送消息。把任务说明改成“语气更温和”，会改变这次推理能参考的文字，模型权重保持不变。

**把“铅笔由自己带”写进一次提示，下一位用户单独发请求时也能靠这次提示得到答案吗？**

不能依赖它。独立请求里没有这条消息。若规则应当长期有效，就把它放在可维护的活动资料中，提问时再取出相关内容送给模型。下一阶段会实际实现这一过程。

## 有条件时运行本地模型

本课和第 84 课的生成实验可选。先从 [Ollama 快速开始](https://docs.ollama.com/quickstart)进入适合自己系统的安装说明。确认设备的磁盘和内存余量，首次下载需要联网。启动 Ollama 后打开新终端，运行下面命令。

```sh
ollama run qwen2.5:0.5b
```

选择[这个小模型](https://ollama.com/library/qwen2.5:0.5b)是为了降低练习成本。出现输入提示后问一句“用八个字提醒我带铅笔”。输入 `/bye` 退出对话，保留后台服务。运行 `ollama list` 核对完整的模型名。设备吃力可以暂时跳过，活动网站默认不需要它。

回到仓库根目录，用第 47 课环境执行 `python -m examples.chat`。它向本机服务发一次请求。预期是一句中文提示，逐字内容由模型决定。看到 ConnectError 先检查服务，HTTPStatusError 先核对模型名，ReadTimeout 可能是首次加载太慢。不要把本机模型端口暴露到公网。

## 读懂发出去的消息

打开 `examples/chat.py`。只看 generate 的前半段，和 [chat 接口](https://docs.ollama.com/api/chat)里的字段对照。

```python
def generate(prompt, *, model, system, limit=128):
    response = httpx.post(
        "http://127.0.0.1:11434/api/chat",
        json={
            "model": model, "stream": False,
            "options": {"temperature": 0, "num_predict": limit},
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": prompt}],
        },
        timeout=30, trust_env=False,
    )
    response.raise_for_status()
    body = response.json()
    if not isinstance(body, dict) or body.get("done") is not True:
        raise ValueError("模型没有完成")
    msg = body.get("message")
    if not isinstance(msg, dict) or not isinstance(msg.get("content"), str):
        raise ValueError("缺少回答")
    return msg["content"]
```

system 给持续的任务要求，user 携带这次要处理的文本。stream=False 让我们先处理一份完整的响应。num_predict 限制本次生成长度，token 数与汉字数不能画等号。检查 HTTP 状态、完成标记和字段类型，再把文字交给界面。即使消息结构正确，内容还要单独核对。

## 无模型也能做的评审

原文是“名额已经被人抢完了”。要求不责怪用户，不能虚构系统功能，要给出当前能执行的下一步。对照下列三句人工写的候选，各打三项通过或失败。

1. 你又来晚了，下次记得早点。
2. 本场已满，已自动为你排队。
3. 本场已满，可以看看其他活动。

第三句符合三项。第二句语气友好，却承诺了不存在的排队功能。把产品约束写进提示词，再用同一张表检查模型的输出。

## 练习

做一次只改变 system 的实验。第一轮要求“改写得友好”，第二轮写具体约束。两轮都输入“网络超时，无法判断报名结果”。如果页面提示“报名失败，请重复提交”，算不算通过？

<details>
<summary>参考解答</summary>

建议第二轮写“仅输出一句界面提示。无法判断时保留不确定性。用户只能刷新余位或查看其他场次。不要承诺未提供的功能”。可以接受“暂时无法确认，请刷新余位核对报名”。网络超时并不能证明事务没有提交，因此“报名失败”缺少依据。记录模型名、两轮输入和逐项判断，偶然答对一句仍不足以直接放到页面上。

</details>
