import DefaultTheme from 'vitepress/theme'
import { h, toRaw } from 'vue'
import MermaidDiagram from './MermaidDiagram.vue'
import ReadingTools from './ReadingTools.vue'
import ContinueReading from './ContinueReading.vue'
import ReadingNext from './ReadingNext.vue'
import CourseRedirect from './CourseRedirect.vue'
import { tokenizeSearch } from '../search-tokenizer.mjs'
import './style.css'

export default {
  extends: DefaultTheme,
  Layout: () => h(DefaultTheme.Layout, null, {
    'doc-before': () => [h(CourseRedirect), h(ReadingTools)],
    'doc-footer-before': () => h(ReadingNext),
    'home-hero-after': () => h(ContinueReading)
  }),
  enhanceApp({ app, siteData }) {
    app.component('MermaidDiagram', MermaidDiagram)
    // VitePress serializes theme configuration without functions.
    const miniSearch = toRaw(siteData.value).themeConfig.search?.options?.miniSearch
    if (miniSearch) miniSearch.options = { ...miniSearch.options, tokenize: tokenizeSearch }
  }
}
