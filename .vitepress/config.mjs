import { defineConfig } from "vitepress"
import { chapters, course, reference, ai, practice, roadmap, masterRoadmap, foundationsIndex, aiCore, ragAdvanced, agentRuntime, javaAi, project, interview } from "../scripts/contents.mjs"
import { tokenizeSearch } from "./search-tokenizer.mjs"

const foundations = chapters.filter(g => g.dir === "foundations")
const moduleSidebar = (indexPage, dir) => [
  masterRoadmap, indexPage, ...chapters.filter(g => g.dir === dir), ai, practice, roadmap, foundationsIndex
]

export default defineConfig({
  title: "AI Agent 工程实验室",
  description: "按课学完 Python、全栈与 AI Agent。原课、原理和实验同页阅读，逐步完成企业 IT 服务台作品。",
  lang: "zh-CN",
  base: "/python-agent-lab/",
  srcDir: "docs",
  transformPageData(page) {
    // Numbered lessons include the same navigation in plain Markdown and HTML.
    if (page.relativePath.startsWith("mainline/")) {
      page.frontmatter.prev = false
      page.frontmatter.next = false
    }
  },
  themeConfig: {
    nav: [
      { text: "学习主线", link: masterRoadmap.link },
      { text: "查阅资料", items: [
        { text: "原课与专题对照", link: reference.link },
        { text: "原课目录", link: roadmap.link },
        { text: "原理精讲", link: foundationsIndex.link },
        { text: "AI 精讲", link: ai.link },
        { text: "实验手册", link: practice.link },
        { text: "AI 数学与大模型底层", link: aiCore.link },
        { text: "企业级 RAG 实战", link: ragAdvanced.link },
        { text: "Agent Runtime 与高级工程", link: agentRuntime.link },
        { text: "Java AI 与混合生产架构", link: javaAi.link },
        { text: "企业项目演进 V0.1–V1.5", link: project.link },
        { text: "面试与求职专项", link: interview.link }
      ] },
      { text: "配套代码", link: "https://github.com/borderf/python-agent-lab" }
    ],
    sidebar: {
      "/mainline/": [masterRoadmap, ...course],
      "/roadmap": [masterRoadmap, reference, foundationsIndex, ai, practice, aiCore, ragAdvanced, agentRuntime, javaAi, project, interview],
      "/foundations/": [masterRoadmap, foundationsIndex, ...foundations, ai, practice],
      "/ai/": [ai, ...chapters.filter(g => g.dir === "ai"), practice, roadmap, masterRoadmap, foundationsIndex],
      "/practice/": [practice, ...chapters.filter(g => g.dir === "practice"), ai, roadmap, masterRoadmap, foundationsIndex],
      "/ai-core/": moduleSidebar(aiCore, "ai-core"),
      "/rag-advanced/": moduleSidebar(ragAdvanced, "rag-advanced"),
      "/agent-runtime/": moduleSidebar(agentRuntime, "agent-runtime"),
      "/java-ai/": moduleSidebar(javaAi, "java-ai"),
      "/project/": moduleSidebar(project, "project"),
      "/interview/": moduleSidebar(interview, "interview"),
      "/karovia-roadmap/": [roadmap, masterRoadmap, foundationsIndex, ai, ...chapters.filter(g => g.dir.startsWith("karovia"))]
    },
    search: { provider: "local", options: {
      // Avoid several identical hits for the original week, principles and integrated lesson.
      _render(source, env, md) {
        return /^mainline\/\d\d-/.test(env.relativePath) ? md.render(source, env) : ""
      },
      miniSearch: { options: { tokenize: tokenizeSearch } }, locales: { root: { translations: {
      button: { buttonText: "搜索主线", buttonAriaLabel: "搜索主线课程" },
      modal: { noResultsText: "未找到相关课程", resetButtonTitle: "清空搜索",
        footer: { selectText: "打开", navigateText: "切换", closeText: "关闭" } }
    } } } } },
    docFooter: { prev: "上一课", next: "下一课" },
    outline: { label: "这一课", level: [2, 3] },
    sidebarMenuLabel: "课程目录",
    returnToTopLabel: "回到顶部",
    darkModeSwitchLabel: "外观",
    lightModeSwitchTitle: "浅色模式",
    darkModeSwitchTitle: "深色模式"
  }
})
