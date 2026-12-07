<script setup>
import { onMounted, onUnmounted, watch } from 'vue'
import { useData, useRouter, withBase } from 'vitepress'
import { canonicalLessonTarget } from '../course-catalog.mjs'

const { page } = useData()
const router = useRouter()
function redirect() {
  const current = '/' + page.value.relativePath.replace(/\.md$/, '.html')
  const { path: destination, hash } = canonicalLessonTarget(current, window.location.hash)
  if (destination !== current) {
    router.go(withBase(destination) + hash)
  }
}
onMounted(() => {
  redirect()
  window.addEventListener('hashchange', redirect)
})
onUnmounted(() => window.removeEventListener('hashchange', redirect))
watch(() => page.value.relativePath, redirect)
</script>

<template></template>
