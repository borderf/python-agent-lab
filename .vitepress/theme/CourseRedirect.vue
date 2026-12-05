<script setup>
import { onMounted } from 'vue'
import { useData, useRouter, withBase } from 'vitepress'
import { canonicalLessonPath } from '../course-catalog.mjs'

const { page } = useData()
const router = useRouter()
onMounted(() => {
  const current = '/' + page.value.relativePath.replace(/\.md$/, '.html')
  const destination = canonicalLessonPath(current)
  if (destination !== current) {
    router.go(withBase(destination) + window.location.hash)
  }
})
</script>

<template></template>
