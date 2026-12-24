import { h, toRaw } from "vue"
import DefaultTheme from "vitepress/theme"
import Reading from "./Reading.vue"
import { tokenizeSearch } from "../search-tokenizer.mjs"

export default {
  extends: DefaultTheme,
  Layout: () => h(DefaultTheme.Layout, null, {
    "doc-before": () => h(Reading)
  }),
  enhanceApp({siteData}) {
    // VitePress strips functions when serializing the search config for browsers.
    const search = toRaw(siteData.value).themeConfig.search.options.miniSearch
    search.options = {...search.options, tokenize: tokenizeSearch}
  }
}
