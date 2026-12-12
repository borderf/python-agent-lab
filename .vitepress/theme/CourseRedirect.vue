<script setup>
import { nextTick, onMounted, onUnmounted, watch } from 'vue'
import { useData, useRouter, withBase } from 'vitepress'
import { canonicalLessonTarget } from '../course-catalog.mjs'

const { page } = useData()
const router = useRouter()
function redirect() {
  const current = '/' + page.value.relativePath.replace(/\.md$/, '.html')
  const { path: destination, hash } = canonicalLessonTarget(current, window.location.hash)
  if (destination !== current) {
    router.go(withBase(destination) + hash)
  } else if (hash) {
    nextTick(() => {
      let id
      try { id = decodeURIComponent(hash.slice(1)) } catch { return }
      const target = document.getElementById(id)
      if (!target) return
      let panel = target.closest('details')
      if (!panel) return
      while (panel) {
        panel.open = true
        panel = panel.parentElement?.closest('details')
      }
      target.scrollIntoView({ block: 'start' })
    })
  }
}
onMounted(() => {
  redirect()
  window.addEventListener('hashchange', redirect)
})
onUnmounted(() => window.removeEventListener('hashchange', redirect))
watch(() => page.value.relativePath, redirect, { flush: 'post' })
</script>

<template></template>
