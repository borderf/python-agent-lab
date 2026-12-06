<script setup>
import { onMounted, watch } from 'vue'
import { useData, useRouter, withBase } from 'vitepress'
import { canonicalLessonPath, canonicalLessonFragment } from '../course-catalog.mjs'

const { page } = useData()
const router = useRouter()
function redirect() {
  const current = '/' + page.value.relativePath.replace(/\.md$/, '.html')
  const destination = canonicalLessonPath(current)
  if (destination !== current) {
    router.go(withBase(destination) + canonicalLessonFragment(current, window.location.hash))
  }
}
onMounted(redirect)
watch(() => page.value.relativePath, redirect)
</script>

<template></template>
