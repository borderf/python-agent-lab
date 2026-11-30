import { readFileSync, readdirSync, statSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vitepress'
import { learningPaths } from './learning-paths.mjs'
import { tokenizeSearch } from './search-tokenizer.mjs'

const root = fileURLToPath(new URL('../', import.meta.url))
const repository = 'https://github.com/borderf/python-agent-lab'
const learningRoute = { text: '学习路线', link: '/docs/学习导航' }
const pythonBookDirectory = 'docs/python-book'
const pythonBookLink = `/${pythonBookDirectory}/教材目录`
const roadmapDirectory = 'docs/karovia-roadmap'
const roadmapRoute = { text: '扩展教程', link: `/${roadmapDirectory}/`, activeMatch: `/${roadmapDirectory}/` }

function sidebarPage(directory, name) {
  const content = readFileSync(path.join(root, directory, name), 'utf8')
  const heading = content.match(/^# (.+)$/m)?.[1] ?? name.slice(0, -3)
  return {
    text: heading.replace(/^第\d+章[　\s]*/, ''),
    link: `/${directory}/${name.slice(0, -3)}`
  }
}

function bookSidebar(directory, groups) {
  const files = readdirSync(path.join(root, directory)).filter(name => name.endsWith('.md'))
  const page = name => sidebarPage(directory, name)
  return [
    learningRoute,
    { text: '教材目录', link: `/${directory}/教材目录` },
    page('00-导读与学习方法.md'),
    ...groups.map(([text, first, last]) => ({
      text,
      collapsed: false,
      items: files.filter(name => /^\d\d-/.test(name))
        .filter(name => Number(name.slice(0, 2)) >= first && Number(name.slice(0, 2)) <= last)
        .sort().map(page)
    })),
    { text: '按需查阅', collapsed: true, items: files.filter(name => name.startsWith('附录') && !name.startsWith('附录G-教材核验')).sort().map(page) }
  ]
}

function roadmapSidebar() {
  const directory = path.join(root, roadmapDirectory)
  const entries = readdirSync(directory, { withFileTypes: true })
  const overview = entries.filter(entry => ['README.md', '学习路线全景图.md'].includes(entry.name))
    .map(entry => sidebarPage(roadmapDirectory, entry.name))
  const groups = entries.filter(entry => entry.isDirectory()).map(entry => entry.name).sort()
  return [
    { text: '扩展教程目录', link: roadmapRoute.link },
    { text: 'Python 原理与项目实战', link: pythonBookLink },
    ...overview,
    ...groups.map(group => {
      const chapterDirectory = `${roadmapDirectory}/${group}`
      const pages = readdirSync(path.join(root, chapterDirectory)).filter(name => name.endsWith('.md')).sort()
      return {
        text: group.replace(/^_(?:附录-)?/, '').replace(/^(\d{2})-/, '$1 · '),
        collapsed: true,
        items: pages.map(name => sidebarPage(chapterDirectory, name))
      }
    })
  ]
}

export default defineConfig({
  lang: 'zh-CN',
  title: 'Python 与 AI 开发',
  description: '从 Java 后端到 Python、AI 应用、Agent、软件架构与产品创业的系统学习教程。',
  base: '/python-agent-lab/',
  srcExclude: ['node_modules/**', '.venv/**', '.pytest_cache/**'],
  rewrites: { 'docs/index.md': 'index.md' },
  lastUpdated: true,
  themeConfig: {
    learningPaths,
    siteTitle: 'Python 与 AI 开发',
    nav: [
      learningRoute,
      { text: 'Python 进阶', link: pythonBookLink, activeMatch: `/${pythonBookDirectory}/` },
      { text: 'AI 基础', link: '/docs/ai-foundations/教材目录', activeMatch: '/docs/ai-foundations/' },
      { text: 'TypeScript', link: '/docs/typescript-book/教材目录', activeMatch: '/docs/typescript-book/' },
      { text: '软件架构', link: '/docs/architecture-book/教材目录', activeMatch: '/docs/architecture-book/' },
      { text: '产品与创业', link: '/docs/product-founder-book/教材目录', activeMatch: '/docs/product-founder-book/' },
      roadmapRoute
    ],
    sidebar: {
      [`/${roadmapDirectory}/`]: roadmapSidebar(),
      [`/${pythonBookDirectory}/`]: bookSidebar(pythonBookDirectory, [
        ['原理精讲', 1, 11], ['实战：订单 CLI 与可靠服务', 12, 17],
        ['实战：DocPilot 文档问答', 18, 23], ['实战：ProcureAgent 采购审查', 24, 26],
        ['按需扩展', 27, 28], ['复习与答辩', 29, 30]
      ]),
      '/docs/architecture-book/': bookSidebar('docs/architecture-book', [
        ['约束与结构', 1, 4], ['数据与协作', 5, 7], ['性能与可靠性', 8, 10], ['演进与实战', 11, 14]
      ]),
      '/docs/typescript-book/': bookSidebar('docs/typescript-book', [
        ['类型、异步与流式', 1, 6], ['工程化、React 与流式界面', 7, 10],
        ['Node BFF、数据与 AI 集成', 11, 14], ['测试、观测与交付', 15, 18]
      ]),
      '/docs/ai-foundations/': bookSidebar('docs/ai-foundations', [
        ['从 token 到 Transformer', 1, 4], ['训练、推理与系统', 5, 9]
      ]),
      '/docs/product-founder-book/': bookSidebar('docs/product-founder-book', [
        ['问题与研究', 1, 3], ['设计与交付', 4, 6], ['衡量与迭代', 7, 9], ['商业化与创业', 10, 14]
      ]),
      '/': [
        learningRoute,
        roadmapRoute,
        { text: '核心知识依赖图', link: '/docs/核心知识依赖图' },
        { text: '从实验到项目交付', link: '/docs/project-practice/从实验到项目交付' },
        { text: '阶段自测与复习', link: '/docs/python-book/附录H-阶段自测与复习' },
        { text: 'Python 与 AI 工程进阶', link: pythonBookLink },
        { text: 'AI 基础原理', link: '/docs/ai-foundations/教材目录' },
        { text: 'TypeScript 与 AI 交付', link: '/docs/typescript-book/教材目录' },
        { text: '软件架构', link: '/docs/architecture-book/教材目录' },
        { text: '产品与创业', link: '/docs/product-founder-book/教材目录' },
        { text: '项目规格', link: '/docs/project-practice/项目实践规格' },
        { text: '最小全栈切片', link: '/docs/project-practice/最小全栈切片' },
        { text: '阶段整合任务', link: '/docs/project-practice/阶段整合任务' },
        { text: '源码阅读与改造', link: '/docs/project-practice/源码阅读与改造' },
        { text: '毕业项目与交付验收', link: '/docs/project-practice/毕业项目与交付验收' },
        { text: '评测与故障演练', link: '/docs/project-practice/评测与故障演练' },
        { text: '配套练习', link: '/practice/python_ai_course/练习说明' },
        { text: '网站构建与发布', link: '/docs/文档网站使用说明' }
      ]
    },
    outline: { level: [2, 3], label: '本页内容' },
    sidebarMenuLabel: '章节目录',
    outlineTitle: '本页内容',
    returnToTopLabel: '回到顶部',
    darkModeSwitchLabel: '切换深浅模式',
    darkModeSwitchTitle: '切换深色模式',
    lightModeSwitchTitle: '切换浅色模式',
    skipToContentLabel: '跳到正文',
    docFooter: { prev: '全书上一节', next: '全书下一节' },
    lastUpdated: { text: '最后更新' },
    socialLinks: [{ icon: 'github', link: repository }],
    search: {
      provider: 'local',
      options: {
        miniSearch: {
          options: { tokenize: tokenizeSearch }
        },
        translations: {
          button: { buttonText: '搜索教程', buttonAriaLabel: '搜索教程' },
          modal: { noResultsText: '没有找到相关内容', resetButtonTitle: '清空搜索',
            backButtonTitle: '关闭搜索', displayDetails: '显示搜索摘要',
            footer: { selectText: '选择', navigateText: '切换', closeText: '关闭' } }
        }
      }
    }
  },
  markdown: {
    anchor: {
      // Match the GitHub-style anchors already used by the textbooks.
      slugify: text => text.toLowerCase().replace(/[^\p{L}\p{N}_\- ]/gu, '').replace(/ /g, '-')
    },
    config(md) {
      const fence = md.renderer.rules.fence
      md.renderer.rules.fence = (tokens, index, options, env, renderer) => {
        if (tokens[index].info.trim() === 'mermaid') {
          return `<MermaidDiagram source="${encodeURIComponent(tokens[index].content)}" />`
        }
        return fence(tokens, index, options, env, renderer)
      }

      // Source files stay on GitHub; Markdown chapters stay inside the reading site.
      md.core.ruler.after('inline', 'repository-files', state => {
        const sourceFile = state.env.path
        if (!sourceFile) return
        for (const block of state.tokens) {
          for (const token of block.children ?? []) {
            if (token.type !== 'link_open') continue
            const href = token.attrGet('href')
            if (!href || /^(?:[a-z][a-z\d+.-]*:|\/|#)/i.test(href)) continue
            const [file, fragment] = href.split('#')
            if (!file || file.endsWith('.md')) continue
            const destination = path.resolve(path.dirname(sourceFile), decodeURIComponent(file))
            const relative = path.relative(root, destination).split(path.sep).join('/')
            if (relative.startsWith('../')) continue
            const kind = statSync(destination).isDirectory() ? 'tree' : 'blob'
            token.attrSet('href', `${repository}/${kind}/main/${relative}${fragment ? `#${fragment}` : ''}`)
          }
        }
      })
    }
  }
})
