import { defineConfig } from "vitepress"
import { chapters } from "../scripts/contents.mjs"

export default defineConfig({
  title: "全栈、AI 与产品设计",
  description: "从零学习全栈开发、AI 应用与产品设计",
  lang: "zh-CN",
  base: "/python-agent-lab/",
  srcDir: "docs",
  themeConfig: {
    nav: [
      { text: "全课目录", link: "/" },
      { text: "开始学习", link: "/Day01-10/01-introduction" },
      { text: "运行项目", link: "/Day41-50/49-integration" },
      { text: "配套代码", link: "https://github.com/borderf/python-agent-lab" }
    ],
    sidebar: chapters,
    search: { provider: "local", options: { locales: { root: { translations: {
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
