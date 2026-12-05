#let exam = json(bytes(sys.inputs.exam))
#let meta = exam.meta
#let bank = exam.questions
#let ko = meta.language == "ko"
#let ink = rgb("#192c32")
#let accent = rgb("#245850")
#let muted = rgb("#4f6265")
#let rule = rgb("#afbfbe")
#let sans = ("DejaVu Sans", "Noto Sans CJK KR", "Malgun Gothic", "Apple SD Gothic Neo")
#let serif = ("Libertinus Serif", "Noto Serif CJK KR", "Batang", "AppleMyungjo")
#let side = 17mm
#let gutter = 10mm
#let column-width = (210mm - 2 * side - gutter) / 2
#let body-height = 297mm - 17mm - 19mm
#let gap = 6mm

#set document(title: meta.title)
#set text(font: sans, size: 10pt, fill: ink, lang: meta.language)
#set par(leading: 0.62em)
#set block(spacing: 6pt)
#set page(
  paper: "a4", margin: (x: side, top: 17mm, bottom: 19mm),
  footer: context [
    #line(length: 100%, stroke: 0.5pt + rule)
    #v(2pt)
    #grid(columns: (1fr, auto), gutter: 4mm,
      text(size: 8pt, fill: muted, meta.subject),
      text(size: 8pt, weight: "bold", counter(page).display("1 / 1", both: true)),
    )
  ],
)

#let masthead = {
  if meta.organization != "" or meta.date != "" {
    grid(columns: (1fr, auto), gutter: 4mm,
      text(size: 9pt, fill: accent, weight: "bold", meta.organization),
      text(size: 9pt, fill: muted, meta.date),
    )
    v(2.5mm)
  }
  line(length: 100%, stroke: 1.5pt + accent)
  v(3mm)
  text(font: serif, size: 26pt, weight: "bold", meta.title)
  v(3mm)
  let details = ()
  if meta.subject != "" { details.push(meta.subject) }
  details.push(if ko { str(bank.len()) + "문항" } else {
    str(bank.len()) + if bank.len() == 1 { " question" } else { " questions" }
  })
  if meta.duration_minutes != none {
    details.push(str(meta.duration_minutes) + if ko { "분" } else { " min" })
  }
  grid(columns: (1fr, auto), gutter: 4mm,
    text(size: 9pt, fill: muted, details.join("   ·   ")),
    [#text(size: 9pt, if ko { "이름" } else { "Name" }) #h(1mm)
      #box(width: 31mm, stroke: (bottom: 0.6pt + muted))],
  )
  if meta.instructions != "" {
    v(3mm)
    block(width: 100%, inset: (x: 3mm, y: 2.4mm), fill: rgb("#f0f5f3"),
      text(size: 9pt, meta.instructions))
  }
  v(5mm)
}

#let question(number, q) = {
  let label = str(number)
  let points = if q.points == none { [] } else {
    text(size: 8pt, fill: muted, if ko { str(q.points) + "점" } else {
      str(q.points) + if q.points == 1 { " pt" } else { " pts" }
    })
  }
  grid(columns: (auto, 1fr, auto), gutter: 2mm, align: horizon,
    text(size: 13pt, weight: "bold", fill: accent,
      if number < 10 { "0" + label } else { label }),
    line(length: 100%, stroke: 0.45pt + rule), points,
  )
  v(1.5mm)
  text(weight: "bold", q.prompt)
  if q.passage != "" {
    v(1.8mm)
    block(width: 100%, inset: (left: 2.5mm), stroke: (left: 1pt + rule),
      text(font: serif, q.passage))
  }
  if q.choices.len() > 0 {
    v(1.8mm)
    for (i, choice) in q.choices.enumerate() {
      grid(columns: (auto, 1fr), gutter: 1.8mm,
        text(size: 9pt, fill: accent, numbering("(1)", i + 1)), text(choice))
      if i < q.choices.len() - 1 { v(1.2mm) }
    }
  }
  for _ in range(q.answer_lines) {
    block(width: 100%, height: 7mm, stroke: (bottom: 0.45pt + rule))[]
  }
}

#let items = bank.enumerate().map(((i, q)) => question(i + 1, q))
#masthead
#context {
  // Balance a short paper by its printed heights, including wrapped choices.
  let heights = items.map(item => measure(item, width: column-width).height)
  let available = body-height - measure(masthead, width: 210mm - 2 * side).height
  let total = heights.sum() + gap * (items.len() - 1)
  let split = none
  if items.len() > 1 and total <= 2 * available + gap {
    let left = 0pt
    let best = none
    for i in range(1, items.len()) {
      left += heights.at(i - 1)
      let right = total - left - gap
      let distance = calc.abs(left - right)
      if calc.max(left, right) <= available and (best == none or distance < best) {
        best = distance
        split = i
      }
      left += gap
    }
  }
  columns(2, gutter: gutter, {
    for (i, item) in items.enumerate() {
      if i == split { colbreak() }
      // Long questions may continue across columns and pages.
      block(width: 100%, breakable: heights.at(i) > available,
        above: 0pt, below: gap, item)
    }
  })
}
