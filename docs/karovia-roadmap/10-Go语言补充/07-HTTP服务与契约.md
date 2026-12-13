---
courseOwned: true
---

# 第07章　HTTP服务与契约

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 怎样验证 Go 接口返回了什么？

怎样在不开端口的情况下，知道处理器究竟返回了什么？

在 `practice/go_reconcile` 中打开[处理器](../../../practice/go_reconcile/handler.go)和[测试](../../../practice/go_reconcile/reconcile_test.go)。先跟踪正常请求怎样从 JSON 进入对账函数，再跟踪坏输入在哪里被拒绝。

`httptest.NewRequest` 构造请求，`httptest.NewRecorder` 保存响应。把两者交给处理器，就可以在测试里读取状态码和正文，无需另开端口。接口层负责解释请求与错误，对账函数继续只处理数据。

### 让三个错误各走一条路径

先对不存在的路径发 GET，预期 404。再对 `/reconcile` 发 GET，预期 405，响应头 `Allow` 给出 POST。最后向正确路径发 POST，正文只放一个左花括号，才会进入解析失败的分支。

把三个请求的路径、方法、正文并排记下来。用错误方法测试坏 JSON 时，程序在读正文前就返回了。若断言只写“请求失败”，这种测错分支的情况也会通过。

**试一试**　同一笔金额差异，经 CLI 和 HTTP 得到的分类不同，先查哪里？

<details class="course-answer">
<summary>核对思路</summary>

先比两个入口交给对账函数的数据是否相同，再比较响应编码。让两个入口共用同一个纯函数和同一组期望结果。

</details>

<details class="course-practice">
<summary>独立练习</summary>

对同一接口测试正常、缺参和未命中。核对状态码和响应内容，再与 Python 版逐项比较。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 完整讲解与更多例子</summary>

[中间件怎样包住处理器](#原理深挖-1--中间件怎样包住处理器) · [不启动服务器也能测试 HTTP 吗](#原理深挖-2--不启动服务器也能测试-http-吗) · [请求超时为什么还有查询在运行](#原理深挖-3--请求超时为什么还有查询在运行)

<!-- course-material -->

**前置**　会解释一个批次的有效性、差异与失败。现在把同一比较函数供浏览器或 Python 服务调用。

## 一个请求中的四层判断

Handler 先检查路径和方法，然后限制请求体、调用 Decode，最后调用 Compare。正常输入即使有差异，比较也已经成功，应返回 200 和差异数组；空数组表示成功且无差异。字段类型错、解码失败用 400；成功解码但金额为负或同号金额冲突用 422。服务仅监听本机。请求体上限 1 MiB，超限读取返回 413；解码器若先遇到语法错误，会先报告该错误。[HTTP 实现](../../../practice/go_reconcile/handler.go)

<!-- course-supplement: 一个请求中的四层判断 -->

<a id="原理深挖-1--handler-接口与中间件链函数组合出的洋葱"></a>

### 原理深挖 1 · 中间件怎样包住处理器

中间件接收一个 Handler，返回另一个 Handler。外层可以先记录开始时间，调用里面的 `ServeHTTP`，等它返回后计算耗时。若身份检查失败，直接写响应并返回，里面的处理器就不会执行。

两层中间件包一个核心，对比有无凭证的进出顺序（进程内，不占端口）。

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

中间件顺序是包裹顺序而非「注册顺序」，Go 没有注册表，包错顺序语义就变。FastAPI 的 Depends 是另一机制：按签名逐请求解析值注入参数（W02 原理深挖 3）。Go 中间件不改函数签名，给内层传值要靠 r.Context() 或闭包。误解「中间件能在响应后改状态码」：内层一旦 Write 响应已提交（下一节），外层只能观察、不能改写。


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

<a id="原理深挖-2--httptest-进程内测试不起端口也能打请求"></a>

### 原理深挖 2 · 不启动服务器也能测试 HTTP 吗

用 `httptest.NewRequest` 构造请求，`httptest.NewRecorder` 接收响应，直接调用处理器。这样能测试路由、参数和返回内容。要检查真实连接的读写和超时行为，还需要带网络的测试。

三种正文加一个错误路径，断言状态码与响应体。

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

被跳过的正是测不到的：Server 的 ReadTimeout/WriteTimeout、TLS、chunked 传输、连接复用都不在这条链路上，所以正文要求「实际端口、传输和服务超时则要用启动服务后的请求验证」。httptest.NewServer 会监听真实本机端口，供需要真实客户端时使用，与 NewRecorder 是两种工具。误解「recorder 的 200 说明 Handler 显式返回了 200」：Code 初始值就是 200，从未写响应也是它，断言状态码区分不出这两种情况。


<a id="原理深挖-3--超时与-context连接级期限与请求级取消"></a>

### 原理深挖 3 · 请求超时为什么还有查询在运行

HTTP 服务器的读写时限约束连接操作。数据库查询能否及时结束，还取决于程序有没有把请求的 context 传给支持取消的查询方法。只给客户端设置等待时间，无法保证服务端同时停止。

断连、预算耗尽、TimeoutHandler 三条路径。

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

「设了 WriteTimeout，Handler 就会按时结束」不成立：它只管连接写期限，限制计算时长要用 TimeoutHandler 或自己的 WithTimeout。「cancel 能停掉任何代码」也不成立：不检查 ctx 的代码会跑到底，实验第三条的内层正是如此。httptest 链路不经过 Server，超时字段测不到——这正是正文要启动真实服务的原因。


<!-- /course-supplement -->

**迁移判断**　若扩成多租户服务，先决定由哪层得到可信身份、怎样给账单范围授权、日志可保留什么。当前单机样本演示输入到报告的行为。带真实账单上线时，这些决定会直接改变存储键、权限校验和验收样本。

</details>
