# W06 · Next.js 全栈

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W06-Next.js%E5%85%A8%E6%A0%88.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

**本站配套**　[Web　让前端正确展示证据和失败](../../practice/web.md)

::: tip 本站导学：定位、原理与勘误

**学习定位**：选读 · 建议 45 分钟 · 先修：[04　浏览器渲染、React 状态快照与流式交互](../../foundations/04-browser-react-state.md) · [原课 04 W05](W05-%E8%B7%AF%E7%94%B1%E4%B8%8E%E8%A1%A8%E5%8D%95.md)

**核心原理（先懂再写）**
- Next.js 的 App Router 区分服务端组件与客户端组件：服务端组件在服务器渲染、可直接访问数据源但不能用浏览器 API/状态；需要交互的组件加 `'use client'`。
- 服务端渲染/静态生成/增量再生成（ISR）与请求时缓存是不同层级的缓存：CDN、路由缓存、fetch 缓存、React 缓存各管一段，排查“数据不更新”要逐层确认。
- Server Actions 在服务端执行写操作，必须在函数内重新鉴权与校验，不能信任客户端传来的用户/租户信息。

**勘误与版本边界**
- 本课以 App Router 未开启 Cache Components 的常规模式说明服务端请求。按 [Next.js fetch 文档](https://nextjs.org/docs/app/api-reference/functions/fetch) 区分默认行为、Data Cache 和路由是否在构建时预渲染。
- Next 15+ 动态路由 `params`/`searchParams` 为 Promise，需要 `await params`。

**最小动手验收**
- 用 Next.js（或仅阅读示例）对比四种 fetch 缓存策略在构建/请求时的差异，并说明本项目主项目为何不强制用 Next.js。
- 给一个 Server Action 补上服务端鉴权与输入校验，说明为什么不能只靠页面隐藏按钮做权限。

**主线下一步**：[原课 04 W07](W07-%E6%B5%8B%E8%AF%95%E4%B8%8E%E8%B4%A8%E9%87%8F.md) · [04　浏览器渲染、React 状态快照与流式交互](../../foundations/04-browser-react-state.md) —— 回到主线继续 React 测试与性能
:::

> 上周你已经能用 Vite + React + Router + Zustand 写一个 SPA。
> 这周升级：**一个 Next.js 项目同时干掉 前端 + 后端 + 部署**。

---

## 一、为什么需要 Next.js（30 分钟读懂）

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

### 三种渲染模式
- **CSR**（Client Side Rendering）：浏览器 JS 渲染。Vite 默认。
- **SSR**（Server Side Rendering）：每次请求服务端渲染 HTML。新闻、个性化页面。
- **SSG**（Static Site Generation）：构建时生成 HTML。博客、文档、营销页。

另外两个常被并列提起的名字，其实是叠加在渲染模式之上的机制：
- **ISR**（Incremental Static Regeneration）：SSG 的增量再生成，构建后按 `revalidate` 周期在后台更新静态页。
- **RSC**（React Server Components）：组件本身在服务端执行、不打包进客户端 bundle，描述的是组件在哪里跑；Next 14+ 默认，可与 SSR / SSG 组合使用。

---

## 二、创建项目（5 分钟）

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

---

## 三、文件路由约定（背下来）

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

---

## 四、Server Components vs Client Components（重点）

App Router 里的页面和布局默认是 Server Component。`"use client"` 声明客户端入口，该入口直接导入的模块会进入客户端依赖图。需要共享服务端生成的内容时，可以由父级服务端组件把子树作为 children 传入交互组件。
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

---

## 五、数据获取（fetch 被增强了）

一个例子就能区分两种缓存。构建时生成公开帮助页，构建进程取了一次制度内容。之后访客能直接收到预渲染的页面，即使你没有让 fetch 把这次请求持久存入 Data Cache。反过来，请求时生成的个性化页面里也可以复用一份公开制度。页面何时生成和数据能否复用是两个问题。

下面是服务端代码片段。四种调用分开试，以免同一次渲染中的复用影响判断。将 PUBLIC_NOTICE_URL 配置为自己的公开测试接口，并在源站记录收到请求的时间。

```tsx
const url = process.env.PUBLIC_NOTICE_URL!
const automatic = await fetch(url)
const cached = await fetch(url, { cache: 'force-cache' })
const fresh = await fetch(url, { cache: 'no-store' })
const revalidated = await fetch(url, {
  next: { revalidate: 60, tags: ['notices'] }
})
```

默认行为要结合路由能否静态预渲染判断。force-cache 优先取可用的数据缓存，no-store 要求本次取数跳过该缓存。revalidate 设置重新验证周期，超过指定时间后的访问才可能触发更新，不能把它当作每分钟运行一次的定时器。tags 是供后续按标签失效的标识。

用生产构建访问两遍，对照源站日志，再过一分钟访问。若第一次访问时源站已经有取数记录，检查它来自构建阶段还是请求阶段。个人工单必须在服务端验证身份，不能套用公开制度的共享策略。

### `generateStaticParams` —— 给动态路由预生成静态页

```tsx
// app/blog/[slug]/page.tsx
export async function generateStaticParams() {
  const posts = await getAllPosts()
  return posts.map(p => ({ slug: p.slug }))   // 构建时生成所有 /blog/xxx
}
```

---

## 六、Metadata API（SEO 一行搞定）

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

---

## 七、Server Actions 如何处理一次写入

把表单交给服务端函数可以省去手写请求封装。隐藏字段仍是用户输入。即使页面只给有权限的员工显示提交按钮，服务端函数也必须重新校验身份、目标和内容。见 [Next.js 的数据安全指南](https://nextjs.org/docs/app/guides/data-security)。

下面是应用接线示意。requireUser 需要验证当前会话，addAuthorizedComment 需要在写入时按登录身份和组织检查文章权限，两个函数由你自己的服务端实现。

```tsx
// app/blog/[slug]/Comment.tsx
import { requireUser, addAuthorizedComment } from '@/lib/comments'
import { revalidatePath } from 'next/cache'

async function addComment(formData: FormData) {
  "use server"
  const user = await requireUser()
  const slug = formData.get('slug')
  const text = formData.get('text')
  if (typeof slug !== 'string' || !/^[a-z0-9-]{1,80}$/.test(slug))
    throw new Error('文章编号无效')
  if (typeof text !== 'string' || !text.trim() || text.length > 1000)
    throw new Error('评论内容无效')
  await addAuthorizedComment(user, slug, text.trim())
  revalidatePath(`/blog/${slug}`)
}

export default function CommentForm({ slug }: { slug: string }) {
  return (
    <form action={addComment}>
      <input type="hidden" name="slug" value={slug} />
      <textarea name="text" required maxLength={1000} />
      <button>提交</button>
    </form>
  )
}
```

先用合法账号提交一条评论，再在隔离测试中改成无权评论的另一篇文章。即使编号格式正确，写入也应该被拒绝。需要显示待提交状态时可在表单内部的客户端子组件使用 useFormStatus，按钮文案和失败提示仍需由应用设计。

## 八、流式渲染 + Suspense

慢的部分**先返回骨架，数据好了再"流"过来**：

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

---

## 九、Parallel / Intercepting Routes（高级）

- **Parallel Routes**：`@modal/page.tsx` 同时渲染多个槽（仪表盘场景）。
- **Intercepting Routes**：`(.)photo/[id]` 在当前页拦住一个跳转，把它弹成 Modal（Instagram 看图体验）。

---

## 十、请求进入页面前的引导

Next.js 16 将 middleware 文件约定改为 [Proxy](https://nextjs.org/docs/app/api-reference/file-conventions/proxy)。下面保存为 `proxy.ts`，与 app 目录同级。使用旧版教程时，Next.js 15 的对应约定是 `middleware.ts` 和导出函数 middleware。一次只选与你的版本匹配的一种。

```ts
import { NextResponse } from 'next/server'
import type { NextRequest } from 'next/server'

export function proxy(req: NextRequest) {
  if (!req.cookies.get('token')?.value) {
    return NextResponse.redirect(new URL('/login', req.url))
  }
  return NextResponse.next()
}

export const config = { matcher: ['/admin/:path*'] }
```

matcher 只匹配管理路径。这段示例仅把没有凭证的访问者引导到登录页。有值的 Cookie 也可能已失效，不能据此认定是管理员。服务端页面、数据接口和写操作都要在读取或修改受保护资源前验证当前用户及权限。

## 十一、部署到 Vercel（5 分钟）

1. 把代码 push 到 GitHub。
2. 打开 https://vercel.com → New Project → 选你的仓库。
3. 点 Deploy。完。
4. 之后每次 `git push`，自动构建 + 上线。Pull Request 还会得到独立预览域名。

---

## 十二、实战：Markdown 博客 + 评论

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

---

## 周末 Checklist

- [ ] 跑通 `pnpm create next-app` 并理解每个目录
- [ ] 能解释 RSC / Client Component / `"use client"` 边界
- [ ] 写一个动态路由 `[slug]` 并用 `generateStaticParams`
- [ ] 用 `fetch` 三种缓存策略做对比实验
- [ ] 写一个 Server Action 向 SQLite 写数据 + `revalidatePath`
- [ ] 用 `Suspense` 做流式渲染
- [ ] 核对当前版本使用 proxy.ts 或 middleware.ts，并在服务端读取和写入时独立验证权限
- [ ] 部署到 Vercel，把链接发给朋友看
- [ ] 实战：Markdown 博客 + 评论功能上线

## 常见错误

| 报错 | 原因 | 解法 |
| --- | --- | --- |
| `useState only works in client component` | 漏写 `"use client"` | 文件首行加 |
| `Functions cannot be passed directly to Client Components` | 把 server 函数当 prop 传给 client | 包成 Server Action 或挪到 client |
| `Hydration failed` | 服务端 HTML ≠ 客户端首渲染 | 检查 `Date.now()`、随机数、`window` |
| `params should be awaited` | Next 15 起 params 是 Promise | `const { slug } = await params` |
| `fetch 一直返回旧数据` | 可能来自数据缓存、静态页面、CDN 或开发环境的热更新缓存 | 先用生产构建记录每次访问是否到达源站，再决定需要失效哪一层 |

## 资源
- 官方教程：https://nextjs.org/learn （强烈建议从头打一遍）
- App Router 文档：https://nextjs.org/docs/app
- RSC 解释：https://github.com/reactwg/server-components/discussions/4
- Vercel 部署：https://vercel.com/docs
