---
courseOwned: true
---

# 第07章　HTTP服务与契约

[上一章](06-并发与取消.md) · [本册目录](教材目录.md) · [下一章](08-性能与架构取舍.md)

**前置**　会解释一个批次的有效性、差异与失败。现在把同一比较函数供浏览器或 Python 服务调用。

## 一个请求中的四层判断

Handler 先检查路径和方法，然后限制请求体、调用 Decode，最后调用 Compare。正常输入即使有差异，比较也已经成功，应返回 200 和差异数组；空数组表示成功且无差异。字段类型错、解码失败用 400；成功解码但金额为负或同号金额冲突用 422。服务仅监听本机。请求体上限 1 MiB，超限读取返回 413；解码器若先遇到语法错误，会先报告该错误。[HTTP 实现](../../../practice/go_reconcile/handler.go)

## 状态码的提交时机

ResponseWriter 的 Header 是待发送响应头。首次 WriteHeader 或 Write 会提交响应，第一次 Write 默认提交 200。若先写“正在核对”，再发现批次冲突，就无法改发 422。因此这里先完成计算，再写 JSON。流式接口刻意提前提交响应，后续失败需要在流协议中表达；这是 TypeScript 册先做普通搜索、后学 SSE 的原因。[TS 流式协议](../05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md#深入精讲httpsse-与流式-ai-响应)

## 同一个样本经过真实 HTTP

先在模块目录启动 `go run ./cmd/reconcile serve`。在同目录的另一个 PowerShell 终端执行：

```powershell
$response = Invoke-WebRequest -Method Post -Uri http://127.0.0.1:8766/reconcile -ContentType application/json -InFile testdata/day.json
$response.StatusCode
$response.Content
```

期望 200，正文是与 CLI 相同的三条记录。按 Ctrl+C 结束服务。再执行 `go test -run TestHTTP -v`。httptest.NewRequest 构造入站请求，ResponseRecorder 记录 Handler 写下的状态、头与正文。它能定位 400 与 422 的分界；实际端口、传输和服务超时则要用启动服务后的请求验证。[httptest 包文档](https://pkg.go.dev/net/http/httptest)

**迁移判断**　若扩成多租户服务，先决定由哪层得到可信身份、怎样给账单范围授权、日志可保留什么。当前单机样本演示输入到报告的行为。带真实账单上线时，这些决定会直接改变存储键、权限校验和验收样本。
