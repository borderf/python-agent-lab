import { canonicalLessonPath, canonicalLessonFragment, canonicalReadPath } from '../course-catalog.mjs'

export const storageKey = 'python-agent-lab:reading:v1'

export function progressLabel(path, read) {
  const done = new Set(read)
  const marked = step => done.has(step.link)
  if (path.id !== 'comprehensive') {
    return `已读 ${path.steps.filter(marked).length} / ${path.steps.length} 节`
  }
  const days = new Map()
  const advanced = []
  for (const step of path.steps) {
    if (step.day) days.set(step.day, days.get(step.day) !== false && marked(step))
    else advanced.push(step)
  }
  const completed = [...days.values()].filter(Boolean).length
  return `主线已读 ${completed} / ${days.size} 天 · 进阶篇 ${advanced.filter(marked).length} / ${advanced.length} 节`
}
const pathIds = ['comprehensive', 'python', 'application', 'agent', 'fullstack', 'architecture', 'product', 'typescript', 'ai-foundations', 'go']

function isLessonPath(value) {
  return typeof value === 'string' && /^\/(docs|practice)\/.+\.html$/.test(value)
    && !value.includes('..') && !/[?#\\]/.test(value)
}

export function readProgress(storage) {
  const empty = { version: 1, pathId: 'comprehensive', font: 17, read: [], last: null }
  try {
    const value = JSON.parse(storage.getItem(storageKey))
    if (!value || value.version !== 1) return empty
    const last = value.last
    return {
      ...empty,
      pathId: pathIds.includes(value.pathId) ? value.pathId : empty.pathId,
      font: [16, 17, 19, 21].includes(value.font) ? value.font : empty.font,
      read: Array.isArray(value.read) ? [...new Set(value.read.filter(isLessonPath).map(canonicalReadPath))] : [],
      last: last && isLessonPath(last.path) && typeof last.title === 'string'
        && Number.isFinite(last.scroll) && last.scroll >= 0
        ? { title: last.title, path: canonicalLessonPath(last.path),
          scroll: canonicalLessonPath(last.path) === last.path ? last.scroll : 0,
          ...(last.referenceOpen === true ? { referenceOpen: true } : {}),
          ...(canonicalLessonPath(last.path) !== last.path
            ? { anchor: canonicalLessonFragment(last.path) }
            : typeof last.anchor === 'string' && /^#[\p{L}\p{N}_%-]+$/u.test(last.anchor)
              ? { anchor: last.anchor } : {}) } : null
    }
  } catch {
    return empty
  }
}

export function saveProgress(storage, value) {
  try {
    storage.setItem(storageKey, JSON.stringify(value))
    return true
  } catch {
    return false
  }
}
