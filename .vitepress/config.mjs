import { defineConfig } from "vitepress"
import { chapters, ai, practice, roadmap, masterRoadmap, foundationsIndex } from "../scripts/contents.mjs"
import { tokenizeSearch } from "./search-tokenizer.mjs"

const foundations = chapters.filter(g => g.dir === "foundations")

export default defineConfig({
  title: "AI Agent 工程实验室",
  description: "沿着系统主线与 18 篇原理精讲，用企业 IT 服务台练习全栈、RAG、Agent 和工程交付",
  lang: "zh-CN",
  base: "/python-agent-lab/",
  srcDir: "docs",
  themeConfig: {
    nav: [
      { text: "系统主线", link: masterRoadmap.link },
      { text: "原理精讲", link: foundationsIndex.link },
      { text: "原课路线", link: roadmap.link },
      { text: "AI 精讲", link: ai.link },
      { text: "项目实战", link: practice.link },
      { text: "求职验收", link: "/ai/13-portfolio" },
      { text: "配套代码", link: "https://github.com/borderf/python-agent-lab" }
    ],
    sidebar: {
      "/roadmap": [masterRoadmap, foundationsIndex, ai, practice],
      "/foundations/": [masterRoadmap, foundationsIndex, ...foundations, ai, practice],
      "/ai/": [ai, ...chapters.filter(g => g.dir === "ai"), practice, roadmap, masterRoadmap, foundationsIndex],
      "/practice/": [practice, ...chapters.filter(g => g.dir === "practice"), ai, roadmap, masterRoadmap, foundationsIndex],
      "/karovia-roadmap/": [roadmap, masterRoadmap, foundationsIndex, ai, ...chapters.filter(g => g.dir.startsWith("karovia"))]
    },
    search: { provider: "local", options: { miniSearch: { options: { tokenize: tokenizeSearch } }, locales: { root: { translations: {
      button: { buttonText: "搜索课程", buttonAriaLabel: "搜索课程" },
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
