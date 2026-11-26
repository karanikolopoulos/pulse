const DOMAIN = [-1.15, 1.15]
const TICKS = [-1, 0, 1]

const openGroups = new WeakMap()

function position(x) {
  const [low, high] = DOMAIN
  const clamped = Math.min(Math.max(x, low), high)
  return `${((clamped - low) / (high - low)) * 100}%`
}

function signed(x, digits) {
  const rounded = Number(x.toFixed(digits))
  const sign = rounded > 0 ? "+" : rounded < 0 ? "−" : ""
  return sign + Math.abs(rounded).toFixed(digits)
}

function element(tag, className, text) {
  const node = document.createElement(tag)
  if (className) node.className = className
  if (text !== undefined) node.textContent = text
  return node
}

function rowHeader(text) {
  const th = element("th", "label", text)
  th.scope = "row"
  return th
}

function dot(x, color) {
  const node = element("span", "dot")
  node.style.left = position(x)
  node.style.background = color
  return node
}

function describe(row) {
  const lines = [
    row.group,
    `Predicted: ${row.prediction}`,
    `Mean P(A) − P(B): ${signed(row.mean, 3)}`,
  ]
  if (row.se !== null) {
    lines.push(`95% interval: ${signed(row.low, 3)} to ${signed(row.high, 3)}`, `SE: ${row.se.toFixed(4)}`)
  }
  if (row.actual !== null) lines.push(`Actual difference: ${signed(row.actual, 3)}`)
  return lines.join("\n")
}

function groupTrack(row) {
  const track = element("div", "track")
  if (row.se !== null) {
    const interval = element("span", "interval")
    interval.style.left = position(row.low)
    interval.style.width = `calc(${position(row.high)} - ${position(row.low)})`
    interval.style.background = row.color
    track.append(interval)
  }
  if (row.actual !== null) {
    const star = element("span", "star", "★")
    star.style.left = position(row.actual)
    track.append(star)
  }
  track.append(dot(row.mean, row.color))
  return track
}

function groupRow(row) {
  const tr = element("tr", "group")
  tr.dataset.group = row.group
  tr.tabIndex = 0
  tr.title = describe(row)

  const pred = element("td", "pred", row.prediction)
  pred.style.background = row.color
  const plot = element("td", "plot")
  plot.append(groupTrack(row))
  tr.append(
    rowHeader(row.group),
    pred,
    element("td", "value", signed(row.mean, 3)),
    element("td", "value", row.se === null ? "–" : row.se.toFixed(4)),
    plot,
  )
  return tr
}

function completionRow(completion) {
  const tr = element("tr", "completion")
  const score = completion.score === null ? "–" : signed(completion.score, 3)
  tr.title = `${completion.alias}\nA: ${completion.a}\nB: ${completion.b}\nP(A) − P(B): ${score}`

  const plot = element("td", "plot")
  const track = element("div", "track")
  if (completion.score !== null) track.append(dot(completion.score, completion.color))
  plot.append(track)
  const pred = element("td", "pred", completion.prediction ?? "")
  if (completion.color !== null) pred.style.background = completion.color
  tr.append(
    rowHeader(completion.alias),
    pred,
    element("td", "value", score),
    element("td"),
    plot,
  )
  return tr
}

export default function (component) {
  const { data, parentElement } = component
  const ticks = parentElement.querySelector(".ticks")
  const body = parentElement.querySelector("tbody")
  if (!ticks || !body || !data) return

  if (!openGroups.has(parentElement)) openGroups.set(parentElement, new Set())
  const open = openGroups.get(parentElement)

  ticks.replaceChildren(
    ...TICKS.map((tick) => {
      const label = element("span", "", signed(tick, 0))
      label.style.left = position(tick)
      return label
    }),
  )

  const focused = parentElement.activeElement?.dataset?.group
  body.replaceChildren(
    ...data.rows.flatMap((row) => {
      const tr = groupRow(row)
      const completions = row.completions.map(completionRow)
      const show = (isOpen) => {
        tr.setAttribute("aria-expanded", String(isOpen))
        completions.forEach((completion) => completion.classList.toggle("collapsed", !isOpen))
      }
      const toggle = () => {
        const isOpen = !open.has(row.group)
        if (isOpen) open.add(row.group)
        else open.delete(row.group)
        show(isOpen)
      }
      show(open.has(row.group))
      tr.onclick = toggle
      tr.onkeydown = (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault()
          toggle()
        }
      }
      return [tr, ...completions]
    }),
  )

  if (focused !== undefined) {
    ;[...body.querySelectorAll("tr.group")].find((tr) => tr.dataset.group === focused)?.focus()
  }
}
