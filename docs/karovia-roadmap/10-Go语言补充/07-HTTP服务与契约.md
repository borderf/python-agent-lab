---
courseOwned: true
---

# 第07章　HTTP服务与契约

[上一章](06-并发与取消.md) · [本册目录](教材目录.md) · [下一章](08-性能与架构取舍.md)

**前置**　会解释一个批次的有效性、差异与失败。现在把同一比较函数供浏览器或 Python 服务调用。

## 原理主线（先读这里）

本章 3 个原理深挖按"一个 HTTP 服务的三层契约"递进：处理管道 → 进程内验证 → 期限与取消。

| 阶段 | 回答的问题 | 深挖 |
| --- | --- | --- |
| 1 管道 | Handler 与中间件怎样组合成洋葱？ | [Handler 接口与中间件链：函数组合出的洋葱](#原理深挖-1--handler-接口与中间件链函数组合出的洋葱) |
| 2 验证 | 不起端口怎样测一个真实请求？ | [httptest 进程内测试：不起端口也能打请求](#原理深挖-2--httptest-进程内测试不起端口也能打请求) |
| 3 期限 | 连接级与请求级的超时各管什么？ | [超时与 context：连接级期限与请求级取消](#原理深挖-3--超时与-context连接级期限与请求级取消) |

深挖 1 定义请求经过的层，深挖 2 在进程内复现这条路径作为证据，深挖 3 为每一层加上"何时必须放弃"的约束——三者共同构成服务端契约的完整视图。

---

## 一个请求中的四层判断

Handler 先检查路径和方法，然后限制请求体、调用 Decode，最后调用 Compare。正常输入即使有差异，比较也已经成功，应返回 200 和差异数组；空数组表示成功且无差异。字段类型错、解码失败用 400；成功解码但金额为负或同号金额冲突用 422。服务仅监听本机。请求体上限 1 MiB，超限读取返回 413；解码器若先遇到语法错误，会先报告该错误。[HTTP 实现](../../../practice/go_reconcile/handler.go)

<!-- course-supplement: 一个请求中的四层判断 -->

### 原理深挖 1 · Handler 接口与中间件链：函数组合出的洋葱

**问题**：正文的 Handler 依次检查路径、限制请求体、解码、比较。若再加日志与鉴权，难道每个 Handler 都复制一遍？Go 没有框架注册机制，中间件链靠什么组装？

**机制推导**：http.Handler 是单方法接口：ServeHTTP(ResponseWriter, *Request)，任何实现它的类型都能处理请求。http.HandlerFunc 是官方适配器——给函数类型定义这个方法，普通函数便隐式满足接口（第 03 章的结构化类型）。中间件因此是高阶函数 func(http.Handler) http.Handler：接收内层，返回一个「先做点事、再调用内层」的新 Handler。包裹即组合：logging(auth(core)) 中请求先进 logging、再进 auth、最后到 core，响应沿调用栈原路返回——与 FastAPI 洋葱同构（W02 原理深挖 4），差别是 FastAPI 把包裹藏在 add_middleware 的注册顺序里（后添加者在外层），Go 把包裹顺序显式写在代码里。不调用 next 就是短路：auth 直接写 401 返回，core 根本不执行。

**对照实验**：两层中间件包一个核心，对比有无凭证的进出顺序（进程内，不占端口）。

```go
package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"
)

func logging(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		fmt.Println("log: enter", r.URL.Path)
		next.ServeHTTP(w, r)
		fmt.Println("log: leave")
	})
}

func auth(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") == "" {
			w.WriteHeader(http.StatusUnauthorized) // 短路：不调用 next
			return
		}
		next.ServeHTTP(w, r)
	})
}

func main() {
	core := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		fmt.Println("core: compare")
		w.Write([]byte("[]"))
	})
	chain := logging(auth(core)) // logging 在外层

	for _, token := range []string{"", "t1"} {
		req := httptest.NewRequest("POST", "/reconcile", nil)
		if token != "" {
			req.Header.Set("Authorization", "Bearer "+token)
		}
		rec := httptest.NewRecorder()
		chain.ServeHTTP(rec, req)
		fmt.Printf("status: %d body: %q\n", rec.Code, rec.Body.String())
	}
}
```

```text
log: enter /reconcile
log: leave
status: 401 body: ""
log: enter /reconcile
core: compare
log: leave
status: 200 body: "[]"
```

无凭证时没有 core: compare，状态 401；带凭证才走到比较并返回空差异数组。log 的 enter/leave 夹住内层——洋葱就是函数调用与返回。

**边界与常见误解**：中间件顺序是包裹顺序而非「注册顺序」，Go 没有注册表，包错顺序语义就变。FastAPI 的 Depends 是另一机制：按签名逐请求解析值注入参数（W02 原理深挖 3）；Go 中间件不改函数签名，给内层传值要靠 r.Context() 或闭包。误解「中间件能在响应后改状态码」：内层一旦 Write 响应已提交（下一节），外层只能观察、不能改写。

**对应基础知识**：本章「一个请求中的四层判断」就是 core 内部；接口隐式满足见第 03 章「接口记录了动态类型和值」。Python 对照：W02 原理深挖 4 的洋葱实验与本块同构，错误响应同样穿过全部层；依赖注入对照见 W02 原理深挖 3。

<!-- /course-supplement -->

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

<!-- course-supplement: 同一个样本经过真实 HTTP -->

### 原理深挖 2 · httptest 进程内测试：不起端口也能打请求

**问题**：正文说 go test -run TestHTTP 能定位 400 与 422 的分界——不启动服务、不占端口，请求是怎么「到达」Handler 的？这种测试覆盖了什么，又漏掉了什么？

**机制推导**：真实服务的链路是：监听端口 → 把字节流解析成 *http.Request → 调用 ServeHTTP → 把响应写回连接。中间一步只是普通函数调用。httptest.NewRequest 直接在内存里构造解析好的请求对象，跳过 TCP 与报文解析；ResponseRecorder 是内存版 ResponseWriter：WriteHeader 记下状态码，Write 追加进缓冲，Header() 是普通 map。于是测试就是一次同步调用，无网络、无端口冲突、毫秒级完成。对照 FastAPI 的 TestClient（W02）：同样进程内，但 TestClient 走完整 ASGI 应用；这里把 mux 交给 recorder，路由也参与——错误路径得到真实 404。

**对照实验**：三种正文加一个错误路径，断言状态码与响应体。

```go
package main

import (
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
)

func reconcile(w http.ResponseWriter, r *http.Request) {
	var batch struct {
		Amount int `json:"amount"`
	}
	if err := json.NewDecoder(r.Body).Decode(&batch); err != nil {
		http.Error(w, "bad json", http.StatusBadRequest)
		return
	}
	if batch.Amount < 0 {
		http.Error(w, "negative", http.StatusUnprocessableEntity)
		return
	}
	w.Write([]byte("[]")) // 首次 Write 隐式提交 200
}

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("/reconcile", reconcile)
	for _, body := range []string{`{"amount":5}`, `{"amount":-5}`, `{bad`} {
		rec := httptest.NewRecorder()
		mux.ServeHTTP(rec, httptest.NewRequest("POST", "/reconcile", strings.NewReader(body)))
		fmt.Printf("%-14s -> %d %q\n", body, rec.Code, strings.TrimSpace(rec.Body.String()))
	}
	rec := httptest.NewRecorder()
	mux.ServeHTTP(rec, httptest.NewRequest("POST", "/nope", nil))
	fmt.Println("wrong path     ->", rec.Code)
}
```

```text
{"amount":5}   -> 200 "[]"
{"amount":-5}  -> 422 "negative"
{bad           -> 400 "bad json"
wrong path     -> 404
```

合法 JSON 但金额为负是 422 而非 400——解码成功、业务校验失败；语法错误才是 400。200 分支没调 WriteHeader，首次 Write 隐式提交，正是上一节的机制。

**边界与常见误解**：被跳过的正是测不到的：Server 的 ReadTimeout/WriteTimeout、TLS、chunked 传输、连接复用都不在这条链路上，所以正文要求「实际端口、传输和服务超时则要用启动服务后的请求验证」。httptest.NewServer 会监听真实本机端口，供需要真实客户端时使用，与 NewRecorder 是两种工具。误解「recorder 的 200 说明 Handler 显式返回了 200」：Code 初始值就是 200，从未写响应也是它，断言状态码区分不出这两种情况。

**对应基础知识**：本章「同一个样本经过真实 HTTP」的两步验证分工；400/422 分界来自「一个请求中的四层判断」；隐式 200 见「状态码的提交时机」。Python 对照：W02 原理深挖 4 的 TestClient 实验同样进程内离线，但覆盖完整应用流水线。

### 原理深挖 3 · 超时与 context：连接级期限与请求级取消

**问题**：正文把「服务超时」留给真实请求验证——http.Server 的 ReadTimeout/WriteTimeout 到底管什么？客户端断开时，正在比较的 Handler 怎么知道该停？

**机制推导**：超时是分层预算（W01 原理深挖 5）。Server 字段是连接级最后期限：ReadTimeout 限读完请求、WriteTimeout 限写完响应，作用于底层连接的读写期限，到期关闭连接——但不会打断正在执行的 Handler goroutine，计算照样继续。请求级取消走 r.Context()：客户端连接断开时服务器取消这个 context；Handler 把它传进耗时操作，用第 06 章的 select 监听 <-ctx.Done() 才能提前退出。给单个请求加预算用 context.WithTimeout，或中间件 http.TimeoutHandler：到期写 503 并不再等待，但内层 goroutine 只是「被通知」，不会被强杀——取消永远是协作式的。

**对照实验**：断连、预算耗尽、TimeoutHandler 三条路径。

```go
package main

import (
	"context"
	"fmt"
	"net/http"
	"net/http/httptest"
	"time"
)

// compare 在两种条件之一退出：工作完成，或 context 取消（第 06 章的 select）
func compare(ctx context.Context, work <-chan struct{}) error {
	select {
	case <-work:
		return nil
	case <-ctx.Done():
		return ctx.Err()
	}
}

func main() {
	// 1) 客户端断连：服务器会取消请求 context，这里用 cancel 模拟
	ctx, cancel := context.WithCancel(context.Background())
	req := httptest.NewRequest("POST", "/reconcile", nil).WithContext(ctx)
	cancel()
	fmt.Println("客户端断连:", compare(req.Context(), make(chan struct{})))

	// 2) 请求级预算：WithTimeout 到期自动取消
	ctx2, cancel2 := context.WithTimeout(context.Background(), 10*time.Millisecond)
	defer cancel2()
	req2 := httptest.NewRequest("POST", "/reconcile", nil).WithContext(ctx2)
	fmt.Println("预算耗尽:", compare(req2.Context(), make(chan struct{})))

	// 3) TimeoutHandler：到期写 503 不再等待；内层 goroutine 只是被通知，不会被强杀
	blocked := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		<-make(chan struct{}) // 永不完成：模拟不检查取消的比较
	})
	h := http.TimeoutHandler(blocked, 10*time.Millisecond, "budget exceeded")
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest("POST", "/reconcile", nil))
	fmt.Println("TimeoutHandler:", rec.Code, rec.Body.String())
}
```

```text
客户端断连: context canceled
预算耗尽: context deadline exceeded
TimeoutHandler: 503 budget exceeded
```

前两条路径同一个 select 返回不同错误；第三条内层永不完成，TimeoutHandler 仍按时返回 503——预算与执行解耦。

**边界与常见误解**：「设了 WriteTimeout，Handler 就会按时结束」不成立：它只管连接写期限，限制计算时长要用 TimeoutHandler 或自己的 WithTimeout。「cancel 能停掉任何代码」也不成立：不检查 ctx 的代码会跑到底，实验第三条的内层正是如此。httptest 链路不经过 Server，超时字段测不到——这正是正文要启动真实服务的原因。

**对应基础知识**：本章「同一个样本经过真实 HTTP」的验证分工；select 与取消传播见第 06 章「停止等待如何传到执行者」。Python 对照：W01 原理深挖 5 的分层预算与向下传播，本块是它在 Go 服务端的落点；FastAPI 侧连接层超时与请求取消同样分层。

<!-- /course-supplement -->

**迁移判断**　若扩成多租户服务，先决定由哪层得到可信身份、怎样给账单范围授权、日志可保留什么。当前单机样本演示输入到报告的行为。带真实账单上线时，这些决定会直接改变存储键、权限校验和验收样本。
