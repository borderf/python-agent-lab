// Render the GitHub and VitePress versions of the same syllabus.
import { readFileSync, writeFileSync } from 'node:fs'
import { curriculumStages, dayLabel, lessonTitle, lessonUnits, stageTitle } from '../.vitepress/learning-paths.mjs'

const begin = '<!-- syllabus -->'
const end = '<!-- /syllabus -->'

export function syllabus(prefix = '') {
  const link = (entry, title) => `[${title}](${prefix}${entry.path})`
  const lines = [begin, '', '## 课程目录', '']
  for (const stage of curriculumStages) {
    lines.push(`- [${stageTitle(stage)}](#stage-${stage.id})`)
  }
  for (const stage of curriculumStages) {
    lines.push('')
    for (const id of [...(stage.aliases ?? []), 'stage-' + stage.id]) lines.push(`<a id="${id}"></a>`, '')
    lines.push('## ' + stageTitle(stage), '', stage.goal, '')
    for (const unit of lessonUnits(stage)) {
      if (stage.series) {
        lines.push('### ' + unit.title, '')
        for (const lesson of unit.lessons) {
          lines.push(`- ${link(lesson, lessonTitle(lesson))}　${lesson.question}`)
        }
        lines.push('')
        continue
      }
      for (const [day, parts] of Map.groupBy(unit.lessons, item => item.day)) {
        const title = parts.map(e => link(e, e.label)).join(' / ')
        lines.push(`### ${dayLabel(day)} · ${title}`, '')
        for (const entry of parts) lines.push('- ' + entry.topics)
        lines.push('')
      }
    }
    if (stage.extensions.length) {
      lines.push('**延伸阅读**　' + stage.extensions.map(e => link(e, lessonTitle(e))).join(' · '), '')
    }
  }
  return [...lines, end].join('\n')
}

for (const [file, prefix] of [['README.md', 'docs/karovia-roadmap/'], ['docs/karovia-roadmap/index.md', '']]) {
  const path = new URL('../' + file, import.meta.url)
  const text = readFileSync(path, 'utf8').replaceAll('\r\n', '\n')
  const start = text.indexOf(begin)
  const stop = text.indexOf(end)
  if (start === -1 || stop < start) throw Error(file + ' is missing syllabus markers')
  const output = text.slice(0, start) + syllabus(prefix) + text.slice(stop + end.length)
  if (text === output) continue
  if (process.argv.includes('--check')) throw Error(file + ' needs npm run docs:index')
  writeFileSync(path, output)
}
