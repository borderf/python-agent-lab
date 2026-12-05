<script setup>
import { computed } from 'vue'
import { useData, withBase } from 'vitepress'
import { readingState } from './reading-state.mjs'

const { page, theme } = useData()
const navigation = computed(() => {
  const steps = theme.value.learningPaths.find(path => path.id === readingState.value.pathId).steps
  const current = '/' + page.value.relativePath.replace(/\.md$/, '.html')
  const index = steps.findIndex(step => step.link === current)
  return index < 0 ? {} : { previous: steps[index - 1], next: steps[index + 1] }
})
</script>

<template>
  <nav v-if="navigation.previous || navigation.next" class="reading-next" aria-label="按学习主线继续">
    <a v-if="navigation.previous" :href="withBase(navigation.previous.link)">← 上一课 · {{ navigation.previous.title }}</a>
    <a v-if="navigation.next" :href="withBase(navigation.next.link)">下一课 → {{ navigation.next.title }}</a>
  </nav>
</template>
