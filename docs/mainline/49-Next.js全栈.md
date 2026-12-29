# 49 Next.js全栈

> React 与流式交互　·　深入　·　本课焦点：划分服务端和浏览器的职责　·　首轮约 1 小时，精读约 2 小时

## 引子 · 同页上半段是公开制度，下半段是我的工单，能一起共享缓存吗？

想象甲打开页面后，乙请求同一地址。只要共享的响应里含有甲的工单，乙就可能收到它。

**学到什么程度**　能画出请求在哪里执行、哪些结果可以缓存，以及哪些数据进入浏览器。框架版本开关按项目查。

**阅读提示（版本与勘误）**

- 原文示例把 `fetch` 默认行为说成 SSG/force-cache：Next.js 15+ 起 `fetch` 默认不再缓存（no-store 语义），需显式 `{ cache: 'force-cache' }` 或 `{ next: { revalidate } }`；示例中重复声明 `const res` 已改为四个独立变量以便直接复制运行。
- Next 15+ 动态路由 `params`/`searchParams` 为 Promise，需要 `await params`。

## 第 1 步 · 把同一张页面画成两份数据

甲乙拿到相同的制度正文、不同的工单。把只有服务端能读的身份信息留在服务端，圈出需要点击、输入或浏览器接口的组件。

### 创建项目（5 分钟）

create 时若选 `src/` 目录路由就在 `src/app`（与示例根目录 `app/` 保持一致只选一种约定）。App Router 靠文件系统：`app/page.tsx` 是 `/`，`app/[slug]` 这类方括号目录是动态段。`app/layout.tsx` 是必需根布局且必须自己写 `<html>` 和 `<body>`。静态文件放 `public/` 后引用写 `/logo.png`，不要加 `/public` 前缀（会 404）。

```bash
pnpm create next-app@latest my-blog
# 全部按推荐：TypeScript ✅ ESLint ✅ Tailwind ✅ App Router ✅ src/ ❌ alias @/* ✅
cd my-blog
pnpm dev   # http://localhost:3000
```

目录结构：

```
my-blog/
├─ app/                # ← App Router（核心）
│  ├─ layout.tsx       # 根布局（必有）
│  ├─ page.tsx         # 首页 /
│  └─ globals.css
├─ public/             # 静态资源（直接 / 访问）
├─ next.config.ts
└─ package.json
```

### Server Components vs Client Components

**默认所有组件都是 Server Component**（在服务端渲染，不发 JS 到浏览器）。
要用 `useState` / `useEffect` / 浏览器 API，必须在文件**第一行**写：

```tsx
"use client"
```

| 能力 | Server Component | Client Component |
| --- | --- | --- |
| `useState` / `useEffect` | ❌ | ✅ |
| 直接访问数据库 / fs / env | ✅ | ❌ |
| `async` 函数组件 | ✅ | ❌ |
| 监听 DOM 事件 | ❌ | ✅ |
| 体积进 bundle | ❌ | ✅ |

**类比**：Server Component = 厨房（直连仓库），Client Component = 餐厅（招呼客人）。
`"use client"` 是**边界**：边界以内的子组件全部变 client。

```tsx
// app/page.tsx —— Server Component
import Counter from './Counter'
import { db } from '@/lib/db'
export default async function Home() {
  const posts = await db.post.findMany()      // 直接查数据库！
  return (
    <main>
      <h1>共 {posts.length} 篇</h1>
      <Counter />                              {/* 把交互"岛屿"嵌进来 */}
    </main>
  )
}

// app/Counter.tsx —— Client Component
"use client"
import { useState } from 'react'
export default function Counter() {
  const [n, setN] = useState(0)
  return <button onClick={() => setN(n + 1)}>{n}</button>
}
```

### 案例推演 · 先预测结果，再看演示

把两段数据分别取回。公开正文按制度版本复用，个人工单在服务端验证会话后按授权范围读取，避免放入共享响应。服务端组件交给客户端组件的属性也会传到浏览器，只传显示所需字段。

在纸上复制一份页面，把访问者从甲换成乙。凡是必须随之变化的内容，都不能直接拿甲的渲染结果给乙。再把“公开正文”和“个人工单”各画成一条请求。

### 为什么需要 Next.js（30 分钟读懂）

纯 React (CRA / Vite) 的痛点：

| 痛点 | 表现 | Next.js 怎么解决 |
| --- | --- | --- |
| SEO 差 | 首屏空 HTML，爬虫抓不到 | SSR / SSG 直出 HTML |
| 首屏慢 | JS 下载完才渲染 | 服务端预渲染 |
| 路由要装库 | react-router 手动配 | 文件即路由 |
| 图片优化要自己做 | `<img>` 没懒加载 | `<Image>` 自动 webp + lazy |
| 字体闪烁 (FOUT) | 切字体时跳一下 | `next/font` 自托管 |
| 后端要另起 | 还得起 Express | API Routes / Server Actions |
| 部署麻烦 | 配 Nginx / Docker | `git push` → Vercel 上线 |

**类比**：纯 React 像"自己买零件装 PC"，Next.js 像"开箱即用的 Mac"。

#### 三种渲染模式
- **CSR**（Client Side Rendering）：浏览器 JS 渲染。Vite 默认。
- **SSR**（Server Side Rendering）：每次请求服务端渲染 HTML。新闻、个性化页面。
- **SSG**（Static Site Generation）：构建时生成 HTML。博客、文档、营销页。

另外两个常被并列提起的名字，其实是叠加在渲染模式之上的机制：
- **ISR**（Incremental Static Regeneration）：SSG 的增量再生成，构建后按 `revalidate` 周期在后台更新静态页。
- **RSC**（React Server Components）：组件本身在服务端执行、不打包进客户端 bundle，描述的是组件在哪里跑；Next 14+ 默认，可与 SSR / SSG 组合使用。

<details>
<summary>按需展开 · Metadata API（SEO 一行搞定）</summary>

```tsx
// app/blog/[slug]/page.tsx
import type { Metadata } from 'next'
export async function generateMetadata({ params }): Promise<Metadata> {
  const { slug } = await params
  const post = await getPost(slug)
  return {
    title: post.title,
    description: post.excerpt,
    openGraph: { images: [post.cover] },
  }
}
```

</details>

## 第 2 步 · 拆开请求以后，还需要一个等另一个吗

### 数据获取（fetch 被增强了）

Next 给原生 `fetch` 加了**缓存语义**：

```tsx
// 1. SSG（Next 15+ 需显式 force-cache；旧版本默认缓存）：构建时取一次，永远复用
const cached = await fetch('https://api.example.com/posts', { cache: 'force-cache' })

// 2. SSR：每次请求都重取（Next 15+ 默认即不缓存，显式写出更清晰）
const fresh = await fetch(url, { cache: 'no-store' })

// 3. ISR：60 秒后重新生成
const revalidated = await fetch(url, { next: { revalidate: 60 } })

// 4. 带 tag，便于按标签精确刷新
const tagged = await fetch(url, { next: { tags: ['posts'] } })
```

#### `generateStaticParams` —— 给动态路由预生成静态页

```tsx
// app/blog/[slug]/page.tsx
export async function generateStaticParams() {
  const posts = await getAllPosts()
  return posts.map(p => ({ slug: p.slug }))   // 构建时生成所有 /blog/xxx
}
```

<details>
<summary>速查 · 文件路由约定（背下来）</summary>

App Router 用**约定文件名**生成路由：

| 文件 | 作用 | 类比 |
| --- | --- | --- |
| `page.tsx` | 这个 URL 的页面 | 网页 |
| `layout.tsx` | 包裹子页面的布局 | 相框 |
| `loading.tsx` | 加载中骨架 | "加载中…" |
| `error.tsx` | 错误边界 | 备胎 |
| `not-found.tsx` | 404 | 备用门 |
| `template.tsx` | 类似 layout 但每次重新 mount | 一次性相框 |
| `route.ts` | API 路由（GET/POST 函数） | Express handler |

```
app/
├─ layout.tsx                # / 全局
├─ page.tsx                  # /
├─ blog/
│  ├─ layout.tsx             # /blog/* 共享侧边栏
│  ├─ page.tsx               # /blog
│  ├─ loading.tsx
│  └─ [slug]/                # 动态路由 /blog/abc
│     └─ page.tsx
├─ shop/
│  └─ [...slug]/             # 全捕获 /shop/a/b/c
│     └─ page.tsx
├─ (marketing)/              # Route Group：括号文件夹不进 URL
│  ├─ about/page.tsx         # /about
│  └─ pricing/page.tsx       # /pricing
└─ api/
   └─ hello/route.ts         # GET /api/hello
```

```tsx
// app/blog/[slug]/page.tsx
type Props = { params: Promise<{ slug: string }> }   // Next 15 起 params 是 Promise
export default async function Page({ params }: Props) {
  const { slug } = await params
  return <h1>文章：{slug}</h1>
}
```

</details>

### 原理推演 · 服务器渲染为什么也可能产生请求瀑布？

假设读取公开制度需要 80ms，读取已授权的个人列表需要 120ms。若第二个请求在第一个 await 之后才创建，总时长接近 200ms。两者确实独立时可以先发起两个请求，再一起等待。若第二个请求依赖第一个结果中的权限范围，就必须保留依赖顺序，不能为了并发跳过授权。

假设公开正文用 200 毫秒，验证身份用 100 毫秒，随后查个人工单用 300 毫秒。全串行为 600 毫秒。让公开请求和身份校验一起开始，理想耗时就由较慢的 400 毫秒路径决定。

<details>
<summary>按需展开 · Parallel / Intercepting Routes（高级）</summary>

- **Parallel Routes**：`@modal/page.tsx` 同时渲染多个槽（仪表盘场景）。
- **Intercepting Routes**：`(.)photo/[id]` 在当前页拦住一个跳转，把它弹成 Modal（Instagram 看图体验）。

</details>

## 第 3 步 · 先交付公开部分，个人区域如何补齐

### 流式渲染 + Suspense

慢的部分**先返回骨架，数据好了再"流"过来**：

普通 SSR 等全部查询完才发 HTML，慢查询让用户盯白屏；Suspense 让 Next 先流式推 `<Header/>` 和骨架屏立即渲染，慢组件查完再分块流来替换。注意 Header 放 Suspense 外先交付；多个互不依赖慢块各包 Suspense 可并行先到先显，内部串行 await 用 `Promise.all` 防瀑布。安全提醒：涉及个人数据在服务端就要按 cookie 验明身份，不能信客户端传回的 userId。

```tsx
// app/page.tsx
import { Suspense } from 'react'
export default function Home() {
  return (
    <>
      <Header />
      <Suspense fallback={<Skeleton />}>
        <SlowPostList />            {/* 这里 await db.query() 也不会卡住 Header */}
      </Suspense>
    </>
  )
}
```

模拟权限校验失败，确认只显示公开内容和合适提示。再看提交个人操作时，服务器是否重新取身份，避免误信客户端传回的用户编号。

### Server Actions（最革命的特性）

**直接在组件里写一个标了 `"use server"` 的函数，前端可以当事件处理器调它**——Next 自动帮你做"前端 → API → 后端"那一段。

```tsx
// app/blog/[slug]/Comment.tsx
import { db } from '@/lib/db'
import { revalidatePath } from 'next/cache'

async function addComment(formData: FormData) {
  "use server"                                         // ← 关键
  const text = formData.get('text') as string
  await db.comment.create({ data: { text } })
  revalidatePath(`/blog/${formData.get('slug')}`)      // 失效缓存，页面立刻更新
}

export default function CommentForm({ slug }: { slug: string }) {
  return (
    <form action={addComment}>
      <input type="hidden" name="slug" value={slug} />
      <textarea name="text" required />
      <button>提交</button>
    </form>
  )
}
```

无需写 `/api/comment` 接口，无需 `fetch`，无需 `useState` 处理 loading——全部由框架处理。

### 中间件鉴权 `middleware.ts`

放在项目根目录，每个请求先过它一遍：

`matcher: ['/admin/:path*']` 限定只在 admin 路径执行，避免静态资源白跑。最大安全坑：cookie 里有 `token` 不等于有效，用户手动塞 `token=abc` 即可绕过 `!token`——这里只粗筛体验，真正鉴权必须在服务端 API 验签查 exp。middleware 默认跑 Edge Runtime，依赖 Node crypto 的库用不了，验签选 `jose`；别把 `/login` 也圈进 matcher 造成死循环跳转。

```ts
import { NextResponse } from 'next/server'
import type { NextRequest } from 'next/server'

export function middleware(req: NextRequest) {
  const token = req.cookies.get('token')?.value
  if (req.nextUrl.pathname.startsWith('/admin') && !token) {
    return NextResponse.redirect(new URL('/login', req.url))
  }
}

export const config = { matcher: ['/admin/:path*'] }
```

### 实战：Markdown 博客 + 评论

**目标**：
- `/` 列出所有文章（SSG）
- `/blog/[slug]` 渲染 Markdown（SSG + ISR 60s）
- 文章底部有评论框（Server Action 写入 SQLite）

**关键依赖**：
```bash
pnpm add gray-matter remark remark-html better-sqlite3
```

**目录**：
```
content/posts/hello.md   → frontmatter + markdown
lib/posts.ts             → 读 content/、解析 md
lib/db.ts                → better-sqlite3 单例
app/page.tsx             → 列表
app/blog/[slug]/page.tsx → 详情 + Comment 组件
```

`lib/posts.ts` 关键代码：

```ts
import fs from 'node:fs/promises'
import path from 'node:path'
import matter from 'gray-matter'
import { remark } from 'remark'
import html from 'remark-html'

const DIR = path.join(process.cwd(), 'content/posts')
export async function getAllPosts() {
  const files = await fs.readdir(DIR)
  return Promise.all(files.map(async f => {
    const raw = await fs.readFile(path.join(DIR, f), 'utf8')
    const { data, content } = matter(raw)
    return { slug: f.replace(/\.md$/, ''), ...data, content } as any
  }))
}
export async function renderMd(md: string) {
  return (await remark().use(html).process(md)).toString()
}
```

<details>
<summary>按需展开 · 部署到 Vercel（5 分钟）</summary>

1. 把代码 push 到 GitHub。
2. 打开 https://vercel.com → New Project → 选你的仓库。
3. 点 Deploy。完。
4. 之后每次 `git push`，自动构建 + 上线。Pull Request 还会得到独立预览域名。

</details>

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 常见错误（用到再查）</summary>

| 报错 | 原因 | 解法 |
| --- | --- | --- |
| `useState only works in client component` | 漏写 `"use client"` | 文件首行加 |
| `Functions cannot be passed directly to Client Components` | 把 server 函数当 prop 传给 client | 包成 Server Action 或挪到 client |
| `Hydration failed` | 服务端 HTML ≠ 客户端首渲染 | 检查 `Date.now()`、随机数、`window` |
| `params should be awaited` | Next 15 起 params 是 Promise | `const { slug } = await params` |
| `fetch 一直返回旧数据` | Next 15+ 默认不缓存；旧版本默认 force-cache，或显式 force-cache/静态预渲染/CDN 缓存 | 加 `cache: 'no-store'` 或 `next: { revalidate }`，并逐层检查路由缓存/CDN |

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 前面几课你已经学过用 Vite + React + Router + Zustand 搭 SPA。
> 这一课升级：**一个 Next.js 项目同时干掉 前端 + 后端 + 部署**。

**资源**

- 官方教程：https://nextjs.org/learn （强烈建议从头打一遍）
- App Router 文档：https://nextjs.org/docs/app
- RSC 解释：https://github.com/reactwg/server-components/discussions/4
- Vercel 部署：https://vercel.com/docs

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · Server Component 和 Client Component 的边界**

一个页面需要服务端查库又要按钮点击，应该怎么划分两种组件？

**自测 2 · SSR、SSG、ISR、CSR 的区别**

一个每天更新一次的榜单页，用 SSG、ISR 还是 SSR？为什么？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. Server Component 和 Client Component 的边界**

- 直觉：Server Component 在服务器渲染，不进客户端 bundle，不能有 useState 和 useEffect；需要交互就加 "use client"。
- 卡点：Client Component 不能直接 import Server Component，但可以把 Server Component 作为 children 传进去。

**2. SSR、SSG、ISR、CSR 的区别**

- 直觉：SSR 每次请求在服务端生成 HTML；SSG 构建时生成；ISR 构建后按时间或请求再生成；CSR 由浏览器渲染。
- 卡点：把"服务端渲染"当成"没有客户端 JS"；数据缓存策略决定页面新鲜度。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- Next.js 的 App Router 区分服务端组件与客户端组件：服务端组件在服务器渲染、可直接访问数据源但不能用浏览器 API/状态；需要交互的组件加 `'use client'`。
- 服务端渲染/静态生成/增量再生成（ISR）与请求时缓存是不同层级的缓存：CDN、路由缓存、fetch 缓存、React 缓存各管一段，排查“数据不更新”要逐层确认。
- Server Actions 在服务端执行写操作，必须在函数内重新鉴权与校验，不能信任客户端传来的用户/租户信息。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**周末 Checklist**

- [ ] 跑通 `pnpm create next-app` 并理解每个目录
- [ ] 能解释 RSC / Client Component / `"use client"` 边界
- [ ] 写一个动态路由 `[slug]` 并用 `generateStaticParams`
- [ ] 用 `fetch` 三种缓存策略做对比实验
- [ ] 写一个 Server Action 向 SQLite 写数据 + `revalidatePath`
- [ ] 用 `Suspense` 做流式渲染
- [ ] `middleware.ts` 做一个 `/admin` 鉴权
- [ ] 部署到 Vercel，把链接发给朋友看
- [ ] 实战：Markdown 博客 + 评论功能上线

</details>

## 本课验收

给制度正文与个人工单各写一条缓存策略，标明身份校验发生在哪里。检查浏览器收到的内容中没有服务端凭证。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

用两个测试账号交替访问同一地址。检查返回的 HTML、后续数据响应和客户端属性，确认看不到另一人的工单或服务端凭证，更新制度版本后旧正文不再出现。

</details>

---

原作者 Karovia · [W06-Next.js全栈](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W06-Next.js%E5%85%A8%E6%A0%88.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./48-测试与质量.md)　·　[主线目录](./index.md)　·　[下一课 · 50 性能优化 →](./50-性能优化.md)
