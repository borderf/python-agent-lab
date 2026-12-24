<script setup>
import {ref, computed, onMounted, watch} from "vue"
import {useData, withBase} from "vitepress"

const {page} = useData()
const path = computed(() => page.value.relativePath)
const home = computed(() => ["index.md", "mainline/index.md"].includes(path.value))
const course = computed(() => /^mainline\/\d{2}-/.test(path.value))
const last = ref(null)
const done = ref(false)
const ready = ref(false)
const prefix = "agent-lab:reading:1:"
function load() {
  try {
    const previous = JSON.parse(localStorage.getItem(prefix+"course") || "null")
    last.value = /^mainline\/\d{2}-[^/\\:?#]+\.md$/.test(previous?.path) ? previous : null
    done.value = localStorage.getItem(prefix+path.value) === "1"
    if (course.value) {
      localStorage.setItem(prefix+"course", JSON.stringify({path:path.value, title:page.value.title}))
    }
    ready.value = true
  } catch {
    ready.value = false
  }
}
function mark() {
  try {
    localStorage.setItem(prefix+path.value, done.value ? "0" : "1")
    done.value = !done.value
  } catch {
    ready.value = false
  }
}
onMounted(load)
watch(path, load)
</script>

<template>
  <div v-if="ready && home && last" class="reading">
    <a :href="withBase('/' + last.path.replace(/\.md$/, '.html'))">继续阅读 · {{ last.title }} →</a>
  </div>
  <div v-else-if="ready && !home && !path.endsWith('/index.md')" class="reading">
    <a :href="withBase('/mainline/')">学习主线 · 目录</a>
    <button :aria-pressed="done" @click="mark">{{ done ? "✓ 已学完" : "标记学完" }}</button>
  </div>
</template>

<style scoped>
.reading { display:flex; justify-content:space-between; align-items:center; gap:1rem; color:var(--vp-c-brand-1);
  margin-bottom:1.3rem; font-size:14px; line-height:1.6; }
.reading a:hover { text-decoration:underline }
button { border:1px solid var(--vp-c-divider); border-radius:6px; padding:4px 12px; white-space:nowrap }
button[aria-pressed="true"] { background:var(--vp-c-brand-soft) }
</style>
