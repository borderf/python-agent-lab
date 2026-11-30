const chineseSegmenter = typeof Intl.Segmenter === 'function'
  ? new Intl.Segmenter('zh-CN', { granularity: 'word' })
  : null

export function tokenizeSearch(text) {
  if (!chineseSegmenter) {
    return text.match(/[\p{Script=Han}]|[a-zA-Z0-9_]+/gu) ?? []
  }
  return Array.from(chineseSegmenter.segment(text))
    .filter(part => part.isWordLike)
    .map(part => part.segment)
}
