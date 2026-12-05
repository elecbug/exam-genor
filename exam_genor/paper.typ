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
#let document-kind = exam.document
#let column-count = if document-kind == "exam" { style.layout.columns } else { 1 }
#let draw-divider = column-count == 2 and show-field.column_divider
#let body-width = 210mm - margins.left - margins.right
#let column-width = (body-width - (column-count - 1) * gutter) / column-count
#let body-height = 297mm - margins.top - margins.bottom
#let gap = style.spacing_mm.questions * 1mm
#let fields = if show-field.candidate_fields and document-kind != "answer-key" { meta.candidate_fields } else { () }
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

#let code-block(source) = block(width: 100%, inset: 2mm, radius: 2pt,
  fill: rgb(style.colors.instruction_background), layout(size => {
    let wrapped = source.replace(regex("\\S+"), token => {
      if measure(raw(token.text)).width <= size.width { token.text }
      else { token.text.clusters().join("\u{200b}") }
    })
    align(left, raw(wrapped, block: true))
  }))
#let inline-parts(parts) = {
  for part in parts {
    if type(part) == str { text(part) }
    else if part.kind == "strong" { text(weight: "bold", inline-parts(part.children)) }
    else if part.kind == "em" { text(style: "italic", inline-parts(part.children)) }
    else if part.kind == "s" { strike(inline-parts(part.children)) }
    else if part.kind == "u" { underline(inline-parts(part.children)) }
    else if part.kind == "code" { raw(part.text) }
    else if part.kind == "code_block" { code-block(part.text) }
    else if part.kind == "math" {
      context {
        let natural = (part.width_em * 1em).to-absolute()
        let width = calc.min(natural, column-width)
        let scale = width / natural
        box(baseline: part.depth_em * scale * 1em, image(bytes(part.svg), alt: part.latex, width: width))
      }
    }
  }
}
#let prose(value) = if type(value) == str { text(value) } else { inline-parts(value.parts) }
#let prompt-text(value) = text(weight: if type(value) == str { "bold" } else { "regular" }, prose(value))

#let has-title = show-field.title and meta.title != ""
#set document(title: if type(meta.title) == str { meta.title } else { meta.title.plain }) if has-title
#set text(font: sans, size: style.font_size_pt.body * 1pt, fill: ink, lang: meta.language)
#set par(leading: 0.62em)
#set block(spacing: 6pt)
#set page(
  paper: "a4", margin: margins,
  background: if draw-divider { context {
    let start = locate(<question-area-start>).position()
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
      text(size: 8pt, fill: muted, prose(subject)),
      if show-field.page_numbers {
        text(size: 8pt, weight: "bold", counter(page).display("1 / 1", both: true))
      },
    )
  ] },
)

#let masthead = {
  let org = visible-text("organization")
  let date = visible-text("date")
  let instructions = if document-kind == "exam" { visible-text("instructions") } else { "" }
  let details = ()
  if subject != "" { details.push(prose(subject)) }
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
      text(size: 9pt, fill: accent, weight: "bold", prose(org)),
      text(size: 9pt, fill: muted, prose(date)),
    )
    v(2.5mm)
  }
  if has-banner or has-title or has-details or instructions != "" or document-kind != "exam" {
    line(length: 100%, stroke: 1.5pt + accent)
    v(3mm)
    if document-kind != "exam" {
      text(size: 13pt, weight: "bold", fill: accent, if document-kind == "answer-key" {
        if ko { "교사용 정답·해설" } else { "Teacher answer key" }
      } else { if ko { "학생용 답안지" } else { "Student answer sheet" } })
      v(2mm)
    }
    if has-title {
      aligned(style.alignment.title,
        text(font: serif, size: style.font_size_pt.title * 1pt, weight: "bold", prose(meta.title)))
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
        text(size: 9pt, prose(instructions)))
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

#let rich-content(entry) = {
  if entry.type == "text" { prose(entry.text) }
  else if entry.type == "code" { code-block(entry.text) }
  else if entry.type == "math" { context {
    let formula = image(bytes(entry.svg), alt: entry.latex)
    let width = calc.min(measure(formula).width, column-width)
    align(center, image(bytes(entry.svg), alt: entry.latex, width: width))
  } }
  else if entry.type == "image" { align(center, question-image(entry.figure)) }
  else if entry.type == "table" {
    let rows = entry.rows
    let cells = rows.flatten().map(cell => text(size: 0.9em, prose(cell)))
    let n = rows.first().len()
    table(columns: (1fr,) * n, inset: 1.6mm, stroke: 0.4pt + rule,
      ..(if entry.header { (table.header(..cells.slice(0, n)),) + cells.slice(n) } else { cells }))
  }
}

#let print-parts(parts) = {
  let run = ()
  for (i, part) in parts.enumerate() {
    run.push(part)
    if not part.keep or i == parts.len() - 1 {
      v(run.first().gap)
      if run.len() == 1 { part.body } else {
        let combined = {
          for (j, piece) in run.enumerate() {
            if j > 0 { v(piece.gap) }
            piece.body
          }
        }
        context block(width: 100%, spacing: 0pt,
          breakable: measure(combined, width: column-width).height > body-height, combined)
      }
      run = ()
    }
  }
}

#let parts-for(entries) = entries.map(b => (body: rich-content(b), keep: b.keep_with_next, gap: 1.8mm))
#let question-label(n) = if n < 10 { "0" + str(n) } else { str(n) }
#let score(points) = if show-field.points and points != none {
  let unit = if ko { "점" } else if points == 1 { " pt" } else { " pts" }
  [~#box(text(size: 0.9em, fill: muted, "(" + str(points) + unit + ")"))]
}

#let question(number, q) = {
  if "shared_blocks" in q {
    let span = if q.passage_end == number { str(number) } else { str(number) + "–" + str(q.passage_end) }
    text(fill: accent, weight: "bold", "[" + span + "] " + if ko { "공통 자료" } else { "Shared material" })
    print-parts(parts-for(q.shared_blocks))
    v(3mm)
  }
  let label = question-label(number)
  aligned(style.alignment.prompt, [
    #text(size: 1.1em, weight: "bold", fill: accent, label)~#prompt-text(q.prompt)#score(q.points)
  ])
  if q.passage != "" {
    v(1.8mm)
    block(width: 100%, inset: (left: 2.5mm), stroke: (left: 1pt + rule),
      aligned(style.alignment.passage, text(font: serif, prose(q.passage))))
  }
  for fig in q.figures {
    v(1.8mm)
    align(center, question-image(fig))
  }
  let parts = parts-for(q.blocks)
  for (i, choice) in q.choices.enumerate() {
    let row = grid(columns: (auto, 1fr), gutter: 1.8mm,
      text(size: 9pt, fill: accent, numbering("(1)", i + 1)),
      aligned(style.alignment.choices, prose(choice)))
    parts.push((body: row, keep: false, gap: if i == 0 { 1.8mm } else { style.spacing_mm.choices * 1mm }))
  }
  print-parts(parts)
  if show-field.answer_lines {
    for _ in range(q.answer_lines) {
      block(width: 100%, height: style.spacing_mm.answer_lines * 1mm,
        stroke: (bottom: 0.45pt + rule))[]
    }
  }
  if q.work_space_mm > 0 { block(width: 100%, height: q.work_space_mm * 1mm, spacing: 0pt)[] }
}

#let companion(number, q) = {
  text(weight: "bold", fill: accent, question-label(number))
  h(2mm)
  if document-kind == "answer-key" {
    prompt-text(q.prompt)
    score(q.points)
    if q.id != "" { [ #text(size: 8pt, fill: muted, "[" + q.id + "]")] }
    v(1.8mm)
    let answer = if q.answer == none { if ko { "미입력" } else { "Not provided" } }
      else if type(q.answer) == array { q.answer.map(i => numbering("(1)", i)).join(", ") }
      else { prose(q.answer) }
    text(weight: "bold", if ko { "정답  " } else { "Answer  " })
    text(answer)
    if q.explanation != "" { v(1mm); text(if ko { "해설  " } else { "Explanation  " }); prose(q.explanation) }
    if q.rubric != "" { v(1mm); text(if ko { "채점 기준  " } else { "Rubric  " }); prose(q.rubric) }
  } else if q.choices.len() > 0 {
    for i in range(q.choices.len()) { text(numbering("(1)", i + 1)); h(3mm, weak: true) }
  } else {
    for _ in range(calc.max(1, q.answer_lines)) {
      block(width: 100%, height: style.spacing_mm.answer_lines * 1mm, stroke: (bottom: 0.45pt + rule))[]
    }
    if q.work_space_mm > 0 { block(width: 100%, height: q.work_space_mm * 1mm, spacing: 0pt)[] }
  }
}

#if bottom-fields {
  place(bottom, float: true, clearance: field-clearance, [#field-grid <candidate-panel>])
}
#masthead
#let print-run(items, first) = context {
  // Balance a short paper by its printed heights, including wrapped choices.
  let heights = items.map(item => measure(item, width: column-width).height)
  let available = body-height
  if first {
    available -= measure(masthead, width: body-width).height
    if bottom-fields { available -= measure(field-grid, width: body-width).height + field-clearance }
  }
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
      if draw-divider and first and i == 0 { [#item-block <question-area-start>] } else { item-block }
    }
  })
}
#{
  let items = ()
  let first = true
  for (i, q) in bank.enumerate() {
    if document-kind == "exam" and q.page_break_before and i > 0 {
      print-run(items, first)
      pagebreak()
      items = ()
      first = false
    }
    items.push(if document-kind == "exam" { question(i + 1, q) } else { companion(i + 1, q) })
  }
  if items.len() > 0 {
    print-run(items, first)
  } else {
    [#block(height: 0pt, spacing: 0pt)[] <question-area-start>]
  }
}
