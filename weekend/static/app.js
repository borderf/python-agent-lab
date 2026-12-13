const $ = selector => document.querySelector(selector)
const list = $("#events")
const notice = $("#notice")
let rows = []
let busy = false

async function request(path, options = {}) {
  const response = await fetch(path, options)
  const body = await response.json()
  if (!response.ok) {
    throw new Error(typeof body.detail === "string" ? body.detail : "请检查输入")
  }
  return body
}

function element(tag, text) {
  const node = document.createElement(tag)
  node.textContent = text
  return node
}

function render() {
  list.replaceChildren()
  const visible = rows.filter(row => !$("#inside").checked || row.indoors)
  for (const row of visible) {
    const card = document.createElement("article")
    card.dataset.id = row.id
    const fee = row.price === 0 ? "免费" : row.price + " 元"
    const label = row.mine ? "取消报名" : row.seats ? "报名" : "已满"
    const button = element("button", label)
    button.disabled = !row.mine && row.seats === 0
    button.setAttribute("aria-label", label + " · " + row.title)
    button.addEventListener("click", () => update(row))
    card.append(element("small", row.day + "　/　" + fee),
      element("h3", row.title),
      element("p", row.place + " · " + row.minutes + " 分钟"),
      element("p", (row.mine ? "已报名　" : "") + "余位 " + row.seats), button)
    list.append(card)
  }
  if (!visible.length) list.append(element("p", "没有符合条件的活动，请放宽筛选。"))
}

async function update(row = null) {
  if (busy) return
  busy = true
  const controls = [...document.querySelectorAll(".bar input, select, #refresh, article button")]
  controls.forEach(control => { control.disabled = true })
  notice.textContent = "正在更新…"
  let message = ""
  try {
    if (row) {
      try {
        await request("/api/bookings/" + encodeURIComponent(row.id), {
          method: row.mine ? "DELETE" : "PUT", headers: { "X-Weekend": "1" }
        })
        message = row.mine ? "已取消报名。" : "报名成功。"
      } catch (error) {
        message = "请核对报名状态。" + error.message + "。"
      }
    }
    rows = await request("/api/events?budget=" + $("#budget").value)
    render()
    notice.textContent = message + "余位已更新。"
  } catch {
    rows = []
    list.replaceChildren()
    notice.textContent = message + "无法读取活动，请稍后刷新。"
  } finally {
    busy = false
    controls.forEach(control => { control.disabled = false })
  }
}

$("#budget").addEventListener("change", () => update())
$("#inside").addEventListener("change", () => { if (!busy) render() })
$("#refresh").addEventListener("click", () => update())
update()

$("form").addEventListener("submit", async event => {
  event.preventDefault()
  const output = $("#answer")
  const text = $("#question").value.trim()
  if (!text) {
    output.textContent = "请先填写问题。"
    return
  }
  const button = $("form button")
  button.disabled = true
  output.textContent = "查询中…"
  try {
    const data = await request("/api/ask", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text })
    })
    const source = data.source ? " · " + data.source : ""
    output.textContent = "【" + data.mode + source + "】" + data.text
  } catch {
    output.textContent = "助手暂时不可用，请稍后再试。"
  } finally {
    button.disabled = false
  }
})
