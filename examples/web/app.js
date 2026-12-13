const budget = document.querySelector("#budget")
const inside = document.querySelector("#inside")
const list = document.querySelector("#events")
const notice = document.querySelector("#notice")
const retry = document.querySelector("#retry")
let rows = []

function stateOf(phase, total, visible) {
  if (phase === "loading" || phase === "failed") return phase
  if (total === 0) return "empty"
  return visible === 0 ? "filtered" : "ready"
}

function render() {
  const limit = Number(budget.value)
  const visible = rows.filter(row =>
    row.price <= limit && (!inside.checked || row.indoors)
  )
  list.replaceChildren()
  for (const row of visible) {
    const card = document.createElement("article")
    const title = document.createElement("h3")
    title.textContent = row.title
    const fee = document.createElement("p")
    fee.textContent = row.price === 0 ? "免费" : row.price + " 元"
    card.append(title, fee)
    list.append(card)
  }
  const state = stateOf("done", rows.length, visible.length)
  const tips = {
    empty: "本期还没有活动，稍后再来看看。",
    filtered: "没有符合条件的活动，试试清除筛选。",
    ready: "找到 " + visible.length + " 场"
  }
  notice.textContent = tips[state]
  reset.hidden = state !== "filtered"
}

budget.addEventListener("change", render)
inside.addEventListener("change", render)

const reset = document.querySelector("#reset")
reset.addEventListener("click", () => {
  budget.value = "999"
  inside.checked = false
  render()
  budget.focus()
})

retry.addEventListener("click", load)
async function load() {
  reset.hidden = true
  retry.disabled = true
  budget.disabled = inside.disabled = true
  notice.textContent = "正在读取活动…"
  try {
    const response = await fetch("./events.json")
    if (!response.ok) throw new Error("状态码 " + response.status)
    const data = await response.json()
    if (!Array.isArray(data)) throw new Error("需要数组")
    rows = data
    render()
    budget.disabled = inside.disabled = false
  } catch (error) {
    console.error(error)
    rows = []
    list.replaceChildren()
    notice.textContent = "活动读取失败，请刷新再试。"
  } finally {
    retry.disabled = false
  }
}
load()
