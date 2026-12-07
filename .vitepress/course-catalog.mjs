import relocatedLessons from './lesson-locations.json' with { type: 'json' }

// Canonical lessons and compatibility routes for merged reading pages.
export const courseLessons = [
  {
    "group": "ai",
    "title": "W01-LLM全景与API",
    "source": "docs/karovia-roadmap/07-AI基础-Prompt与LLM/W01-LLM全景与API.md",
    "alias": "docs/roadmap-notes/AI-W01-LLM全景与API.md"
  },
  {
    "group": "ai",
    "title": "W02-Prompt工程进阶",
    "source": "docs/karovia-roadmap/07-AI基础-Prompt与LLM/W02-Prompt工程进阶.md",
    "alias": "docs/roadmap-notes/AI-W02-Prompt工程进阶.md"
  },
  {
    "group": "ai",
    "title": "W03-Function-Calling与Tool-Use",
    "source": "docs/karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md",
    "alias": "docs/roadmap-notes/AI-W03-Function-Calling与Tool-Use.md"
  },
  {
    "group": "ai",
    "title": "W04-RAG完整实现",
    "source": "docs/karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md",
    "alias": "docs/roadmap-notes/AI-W04-RAG完整实现.md"
  },
  {
    "group": "ai",
    "title": "W05-评测与LLM-as-Judge",
    "source": "docs/karovia-roadmap/07-AI基础-Prompt与LLM/W05-评测与LLM-as-Judge.md",
    "alias": "docs/roadmap-notes/AI-W05-评测与LLM-as-Judge.md"
  },
  {
    "group": "ai",
    "title": "W06-从零实现GPT",
    "source": "docs/karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md",
    "alias": "docs/roadmap-notes/AI-W06-从零实现GPT.md"
  },
  {
    "group": "python",
    "title": "W01-语法基础",
    "source": "docs/karovia-roadmap/01-Python-从零到源码/W01-语法基础.md",
    "alias": "docs/roadmap-notes/Python-W01-语法基础.md"
  },
  {
    "group": "python",
    "title": "W02-数据结构",
    "source": "docs/karovia-roadmap/01-Python-从零到源码/W02-数据结构.md",
    "alias": "docs/roadmap-notes/Python-W02-数据结构.md"
  },
  {
    "group": "python",
    "title": "W03-函数与模块",
    "source": "docs/karovia-roadmap/01-Python-从零到源码/W03-函数与模块.md",
    "alias": "docs/roadmap-notes/Python-W03-函数与模块.md"
  },
  {
    "group": "python",
    "title": "W04-面向对象",
    "source": "docs/karovia-roadmap/01-Python-从零到源码/W04-面向对象.md",
    "alias": "docs/roadmap-notes/Python-W04-面向对象.md"
  },
  {
    "group": "python",
    "title": "W05-装饰器与上下文",
    "source": "docs/karovia-roadmap/01-Python-从零到源码/W05-装饰器与上下文.md",
    "alias": "docs/roadmap-notes/Python-W05-装饰器与上下文.md"
  },
  {
    "group": "python",
    "title": "W06-迭代器与生成器",
    "source": "docs/karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md",
    "alias": "docs/roadmap-notes/Python-W06-迭代器与生成器.md"
  },
  {
    "group": "python",
    "title": "W07-并发与异步",
    "source": "docs/karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md",
    "alias": "docs/roadmap-notes/Python-W07-并发与异步.md"
  },
  {
    "group": "python",
    "title": "W08-类型系统与Pydantic",
    "source": "docs/karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md",
    "alias": "docs/roadmap-notes/Python-W08-类型系统与Pydantic.md"
  },
  {
    "group": "python",
    "title": "W09-工程化与发布",
    "source": "docs/karovia-roadmap/01-Python-从零到源码/W09-工程化与发布.md",
    "alias": "docs/roadmap-notes/Python-W09-工程化与发布.md"
  },
  {
    "group": "python",
    "title": "W10-CPython源码导读",
    "source": "docs/karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md",
    "alias": "docs/roadmap-notes/Python-W10-CPython源码导读.md"
  },
  {
    "group": "typescript",
    "title": "W09-TypeScript完全指南",
    "source": "docs/karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md",
    "alias": "docs/roadmap-notes/TypeScript-W09-TypeScript完全指南.md"
  }
]

export const courseGroups = [
  { id: 'python', title: 'Python 基础与原理' },
  { id: 'typescript', title: 'TypeScript 类型与原理' },
  { id: 'ai', title: 'AI 模型、检索与评测' }
]

const relocationByPath = Object.fromEntries(relocatedLessons.map(lesson => [
  '/' + lesson.old.replace(/\.md$/, '.html'), lesson
]))

export const courseAliases = Object.fromEntries([...courseLessons.map(lesson => [
  '/' + lesson.alias.replace(/\.md$/, '.html'),
  '/' + lesson.source.replace(/\.md$/, '.html')
]), ...relocatedLessons.map(lesson => [
  '/' + lesson.old.replace(/\.md$/, '.html'),
  '/' + lesson.source.replace(/\.md$/, '.html')
]), ['/docs/roadmap-notes/index.html', '/docs/karovia-roadmap/index.html'],
  ['/docs/course/index.html', '/docs/karovia-roadmap/index.html'],
  ['/docs/course/阅读与版本说明.html', '/docs/karovia-roadmap/学习与版本说明.html']])

export function canonicalLessonPath(path) {
  return courseAliases[path] ?? path
}

export function canonicalLessonFragment(path, hash = '') {
  const lesson = relocationByPath[path]
  if (!lesson) return hash
  let fragment
  try { fragment = decodeURIComponent(hash.replace(/^#/, '')) } catch { return '' }
  const target = fragment ? lesson.fragments[fragment] ?? fragment : lesson.anchor
  return target ? '#' + target : ''
}

export function canonicalReadPath(path) {
  return relocationByPath[path]?.id ? path : canonicalLessonPath(path)
}

export function canonicalLessonTarget(path, hash = '') {
  let fragment
  try { fragment = decodeURIComponent(hash.replace(/^#/, '')) } catch { fragment = '' }
  if (fragment) {
    const previous = relocatedLessons.find(lesson =>
      lesson.previousSources?.some(source => '/' + source.replace(/\.md$/, '.html') === path)
      && (lesson.anchor === fragment || Object.values(lesson.fragments).includes(fragment)))
    if (previous) return { path: '/' + previous.source.replace(/\.md$/, '.html'), hash: '#' + fragment }
  }
  return { path: canonicalLessonPath(path), hash: canonicalLessonFragment(path, hash) }
}
