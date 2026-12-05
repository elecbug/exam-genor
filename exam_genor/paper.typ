#let exam = json(bytes(sys.inputs.exam))
#let meta = exam.meta
#let bank = exam.questions
#let style = exam.style
#let show-field = style.show
#let visible-text(key) = if show-field.at(key) { meta.at(key) } else { "" }
#let subject = visible-text("subject")
#let ko = meta.language == "ko"
#let ink = rgb(style.colors.text)
#let accent = rgb(style.colors.accent)
#let muted = rgb(style.colors.muted)
#let rule = rgb(style.colors.rule)
#let sans = ("DejaVu Sans", "Noto Sans CJK KR", "Malgun Gothic", "Apple SD Gothic Neo")
#let serif = ("Libertinus Serif", "Noto Serif CJK KR", "Batang", "AppleMyungjo")
#let margins = (
  left: style.margins_mm.left * 1mm, right: style.margins_mm.right * 1mm,
  top: style.margins_mm.top * 1mm, bottom: style.margins_mm.bottom * 1mm,
)
#let gutter = style.spacing_mm.columns * 1mm
#let column-count = style.layout.columns
#let draw-divider = column-count == 2 and show-field.column_divider
#let body-width = 210mm - margins.left - margins.right
#let column-width = (body-width - (column-count - 1) * gutter) / column-count
#let body-height = 297mm - margins.top - margins.bottom
#let gap = style.spacing_mm.questions * 1mm
#let fields = if show-field.candidate_fields { meta.candidate_fields } else { () }
#let bottom-fields = fields.len() > 0 and style.layout.candidate_fields_position == "bottom"
#let field-clearance = 4mm
#let field-grid = grid(columns: (1fr, 1fr), column-gutter: 6mm, row-gutter: 2.5mm,
  ..fields.map(label => grid(columns: (auto, 1fr), gutter: 2mm, align: bottom,
    text(size: 9pt, label), line(length: 100%, stroke: 0.6pt + muted),
  )),
)

#let aligned(mode, content) = {
  if mode == "justify" {
    set par(justify: true)
    content
  } else if mode == "center" { align(center, content) }
  else if mode == "right" { align(right, content) }
  else { content }
}

#set document(title: meta.title) if show-field.title
#set text(font: sans, size: style.font_size_pt.body * 1pt, fill: ink, lang: meta.language)
#set par(leading: 0.62em)
#set block(spacing: 6pt)
#set page(
  paper: "a4", margin: margins,
  background: if draw-divider { context {
    let start = locate(<first-question>).position()
    let page = here().page()
    if page >= start.page {
      let y = if page == start.page { start.y } else { margins.top }
      let end-y = 297mm - margins.bottom
      if bottom-fields and page == 1 {
        end-y = locate(<candidate-panel>).position().y - field-clearance
      }
      if end-y > y {
        place(top + left, dx: margins.left + body-width / 2, dy: y,
          line(end: (0pt, end-y - y), stroke: 0.5pt + rule))
      }
    }
  } },
  footer: if subject != "" or show-field.page_numbers { context [
    #line(length: 100%, stroke: 0.5pt + rule)
    #v(2pt)
    #grid(columns: (1fr, auto), gutter: 4mm,
      text(size: 8pt, fill: muted, subject),
      if show-field.page_numbers {
        text(size: 8pt, weight: "bold", counter(page).display("1 / 1", both: true))
      },
    )
  ] },
)

#let masthead = {
  let org = visible-text("organization")
  let date = visible-text("date")
  let instructions = visible-text("instructions")
  let details = ()
  if subject != "" { details.push(subject) }
  if show-field.question_count {
    details.push(if ko { str(bank.len()) + "문항" } else {
      str(bank.len()) + if bank.len() == 1 { " question" } else { " questions" }
    })
  }
  if show-field.duration_minutes and meta.duration_minutes != none {
    details.push(str(meta.duration_minutes) + if ko { "분" } else { " min" })
  }
  let top-fields = fields.len() > 0 and not bottom-fields
  let has-banner = org != "" or date != ""
  let has-details = details.len() > 0 or top-fields
  if has-banner {
    grid(columns: (1fr, auto), gutter: 4mm,
      text(size: 9pt, fill: accent, weight: "bold", org),
      text(size: 9pt, fill: muted, date),
    )
    v(2.5mm)
  }
  if has-banner or show-field.title or has-details or instructions != "" {
    line(length: 100%, stroke: 1.5pt + accent)
    v(3mm)
    if show-field.title {
      aligned(style.alignment.title,
        text(font: serif, size: style.font_size_pt.title * 1pt, weight: "bold", meta.title))
      v(3mm)
    }
    if details.len() > 0 {
      text(size: 9pt, fill: muted, details.join("   ·   "))
    }
    if top-fields {
      v(2.5mm)
      field-grid
    }
    if instructions != "" {
      v(3mm)
      block(width: 100%, inset: (x: 3mm, y: 2.4mm), fill: rgb(style.colors.instruction_background),
        text(size: 9pt, instructions))
    }
    v(5mm)
  }
}

#let question-image(fig) = context {
  let path = "/" + fig.file
  let width = if "width_mm" in fig { calc.min(column-width, fig.width_mm * 1mm) } else {
    column-width * (fig.at("width_percent", default: style.figures.width_percent) / 100)
  }
  let picture = image(path, width: width)
  if measure(picture).height > body-height { image(path, height: body-height) } else { picture }
}

#let question(number, q) = {
  let label = if number < 10 { "0" + str(number) } else { str(number) }
  let points = if show-field.points and q.points != none {
    let unit = if ko { "점" } else if q.points == 1 { " pt" } else { " pts" }
    [~#box(text(size: 0.9em, fill: muted, "(" + str(q.points) + unit + ")"))]
  }
  aligned(style.alignment.prompt, [
    #text(size: 1.1em, weight: "bold", fill: accent, label)~#text(weight: "bold", q.prompt)#points
  ])
  if q.passage != "" {
    v(1.8mm)
    block(width: 100%, inset: (left: 2.5mm), stroke: (left: 1pt + rule),
      aligned(style.alignment.passage, text(font: serif, q.passage)))
  }
  for fig in q.figures {
    v(1.8mm)
    align(center, question-image(fig))
  }
  if q.choices.len() > 0 {
    v(1.8mm)
    for (i, choice) in q.choices.enumerate() {
      grid(columns: (auto, 1fr), gutter: 1.8mm,
        text(size: 9pt, fill: accent, numbering("(1)", i + 1)),
        aligned(style.alignment.choices, text(choice)))
      if i < q.choices.len() - 1 { v(style.spacing_mm.choices * 1mm) }
    }
  }
  if show-field.answer_lines {
    for _ in range(q.answer_lines) {
      block(width: 100%, height: style.spacing_mm.answer_lines * 1mm,
        stroke: (bottom: 0.45pt + rule))[]
    }
  }
}

#let items = bank.enumerate().map(((i, q)) => question(i + 1, q))
#if bottom-fields {
  place(bottom, float: true, clearance: field-clearance, [#field-grid <candidate-panel>])
}
#masthead
#context {
  // Balance a short paper by its printed heights, including wrapped choices.
  let heights = items.map(item => measure(item, width: column-width).height)
  let available = body-height - measure(masthead, width: body-width).height
  if bottom-fields { available -= measure(field-grid, width: body-width).height + field-clearance }
  let total = heights.sum() + gap * (items.len() - 1)
  let split = none
  if column-count == 2 and items.len() > 1 and total <= 2 * available + gap {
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
  columns(column-count, gutter: gutter, {
    for (i, item) in items.enumerate() {
      if i == split { colbreak() }
      // Long questions may continue across columns and pages.
      let item-block = block(width: 100%, breakable: heights.at(i) > available,
        above: 0pt, below: gap, item)
      if draw-divider and i == 0 { [#item-block <first-question>] } else { item-block }
    }
  })
}
