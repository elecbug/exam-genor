import {
  el,
  icon,
  btn,
  field,
  check,
  section,
  heading,
  fields,
  panel,
  assign,
  readBase64,
} from "./ui.js";
import { richField } from "./rich-input.js";

export const tabs = [
  ["metadata", "시험 정보", "info"],
  ["questions", "문제은행", "list"],
  ["passages", "공통 지문", "text"],
  ["figures", "이미지", "image"],
  ["style", "스타일", "style"],
  ["selection", "출제 설정", "sliders"],
];
export const docNames = {
  exam: "시험지",
  "answer-key": "교사용 정답지",
  "answer-sheet": "학생용 답안지",
  bundle: "전체 세트",
};
const numeric = { type: "number", min: 0 },
  area = { rich: true, wide: true, rows: 3 };
const choiceLayouts = [
  ["vertical", "세로"],
  ["horizontal", "가로"],
  ["two-column", "2열"],
  ["auto", "자동"],
];
const styleLabels = {
  choice_layout: "선지 배치",
  layout: "용지 배치",
  columns: "칼럼 수",
  candidate_fields_position: "수험자 정보 위치",
  margins_mm: "여백 (mm)",
  top: "위",
  right: "오른쪽",
  bottom: "아래",
  left: "왼쪽",
  spacing_mm: "간격 (mm)",
  questions: "문항",
  choices: "선택지",
  answer_lines: "답안 줄",
  font_size_pt: "글자 크기 (pt)",
  body: "본문",
  title: "제목",
  colors: "색상",
  text: "본문",
  accent: "강조",
  muted: "보조 글자",
  rule: "구분선",
  instruction_background: "안내문 배경",
  alignment: "정렬",
  prompt: "문제",
  passage: "지문",
  figures: "그림",
  width_percent: "기본 너비 (%)",
  show: "표시 항목",
  organization: "기관",
  subject: "과목",
  date: "날짜",
  duration_minutes: "시험 시간",
  instructions: "안내문",
  question_count: "문항 수",
  candidate_fields: "수험자 정보",
  page_numbers: "페이지 번호",
  points: "배점",
  column_divider: "칼럼 분할선",
};
function valueField(c, obj, key, label, options = {}) {
  const render = options.rich ? richField : field;
  return render(
    label,
    obj[key],
    (v) => {
      assign(obj, key, v);
      c.touch();
    },
    options,
  );
}
function mutate(c, fn) {
  fn();
  c.touch();
  c.redraw();
}
function moves(c, list, i) {
  const shift = (offset) =>
    mutate(c, () => {
      [list[i], list[i + offset]] = [list[i + offset], list[i]];
    });
  const up = btn("위로", () => shift(-1), "up", "icon-button"),
    down = btn("아래로", () => shift(1), "down", "icon-button");
  up.disabled = i === 0;
  down.disabled = i === list.length - 1;
  return el(
    "div",
    { class: "row-actions" },
    up,
    down,
    btn(
      "항목 삭제",
      () => mutate(c, () => list.splice(i, 1)),
      "trash",
      "icon-button",
    ),
  );
}
function metaForm(c) {
  const m = c.p.metadata,
    labels = m.candidate_fields ?? [];
  const add = el("input", {
    placeholder: "항목 이름",
    "aria-label": "새 수험자 항목",
  });
  function append() {
    if (add.value.trim())
      mutate(c, () => {
        (m.candidate_fields ??= []).push(add.value.trim());
      });
  }
  add.addEventListener("keydown", (e) => {
    if (e.key === "Enter") append();
  });
  return [
    panel(
      fields(
        valueField(c, m, "title", "시험지 제목", {
          rich: true,
          wide: true,
          rows: 1,
        }),
        valueField(c, m, "organization", "학교·기관", { rich: true, rows: 1 }),
        valueField(c, m, "subject", "과목", { rich: true, rows: 1 }),
        valueField(c, m, "date", "시험 날짜", { rich: true, rows: 1 }),
        valueField(c, m, "duration_minutes", "시험 시간 (분)", {
          ...numeric,
          min: 1,
        }),
        valueField(c, m, "instructions", "안내문", { ...area, rows: 3 }),
        field(
          "표기 언어",
          m.language ?? "ko",
          (v) => {
            m.language = v;
            c.touch();
          },
          {
            choices: [
              ["ko", "한국어"],
              ["en", "English"],
            ],
          },
        ),
      ),
    ),
    panel(
      heading("수험자 정보", "users"),
      el(
        "div",
        { class: "tags" },
        ...labels.map((name, i) =>
          el(
            "span",
            { class: "tag" },
            name,
            btn(
              name + " 제거",
              () => mutate(c, () => labels.splice(i, 1)),
              "close",
              "icon-button",
            ),
          ),
        ),
      ),
      el("div", { class: "tag-input" }, add, btn("항목 추가", append, "plus")),
    ),
    panel(
      heading("시험 영역"),
      ...Object.entries(m.sections ?? {}).map(([key, spec]) =>
        el(
          "div",
          { class: "nested" },
          heading(key),
          fields(
            valueField(c, spec, "title", "영역 제목"),
            field(
              "영역 단 수",
              String(spec.columns ?? ""),
              (v) => {
                assign(spec, "columns", v ? Number(v) : null);
                c.touch();
              },
              {
                choices: [
                  ["", "스타일 따름"],
                  ["1", "1단"],
                  ["2", "2단"],
                ],
              },
            ),
          ),
          btn(
            "영역 삭제",
            () =>
              mutate(c, () => {
                delete m.sections[key];
                for (const q of c.p.questions)
                  if (q.section === key) delete q.section;
              }),
            "trash",
          ),
        ),
      ),
      btn(
        "영역 추가",
        () =>
          mutate(c, () => {
            const sections = (m.sections ??= {});
            let i = 1;
            while (Object.hasOwn(sections, "section-" + i)) i++;
            sections["section-" + i] = { title: "영역 " + i };
          }),
        "plus",
      ),
    ),
  ];
}
function imageFields(c, fig, update) {
  const names = Object.keys(c.p.figures),
    unit = "width_mm" in fig ? "width_mm" : "width_percent";
  if (fig.file && !names.includes(fig.file)) names.push(fig.file);
  const picker = field(
    "이미지",
    fig.file ?? "",
    (v) => {
      fig.file = v;
      update();
    },
    { wide: true, choices: [["", "이미지 선택"], ...names] },
  );
  picker.classList.add("image-choice");
  picker.append(icon("image"));
  return fields(
    picker,
    field(
      "너비 단위",
      unit,
      (v) =>
        mutate(c, () => {
          delete fig[unit];
          fig[v] = v === "width_mm" ? 40 : 100;
          update();
        }),
      {
        choices: [
          ["width_percent", "칼럼 너비 (%)"],
          ["width_mm", "인쇄 너비 (mm)"],
        ],
      },
    ),
    field(
      "너비",
      fig[unit],
      (v) => {
        assign(fig, unit, v);
        update();
      },
      {
        ...numeric,
        min: 0.1,
        step: "any",
        placeholder: unit === "width_percent" ? "스타일 기본값" : "",
      },
    ),
  );
}
function tableEditor(c, block) {
  const rows = block.rows;
  const columns = rows[0].length;
  const body = el(
    "tbody",
    {},
    ...rows.map((row, y) =>
      el(
        "tr",
        {},
        ...row.map((value, x) =>
          el(
            "td",
            {},
            richField(
              y + 1 + "행 " + (x + 1) + "열",
              value,
              (text) => {
                row[x] = text;
                c.touch();
              },
              { compact: true, rows: 1 },
            ),
          ),
        ),
      ),
    ),
  );
  const removeRow = btn("마지막 행 삭제", () => mutate(c, () => rows.pop()));
  const removeColumn = btn("마지막 열 삭제", () =>
    mutate(c, () => rows.forEach((row) => row.pop())),
  );
  removeRow.disabled = rows.length < 2;
  removeColumn.disabled = columns < 2;
  return el(
    "div",
    { class: "stack" },
    el(
      "div",
      { class: "table-scroll" },
      el("table", { class: "matrix" }, body),
    ),
    el(
      "div",
      { class: "toolbar" },
      btn(
        "행 추가",
        () => mutate(c, () => rows.push(Array(columns).fill(""))),
        "plus",
      ),
      btn(
        "열 추가",
        () => mutate(c, () => rows.forEach((row) => row.push(""))),
        "plus",
      ),
      removeRow,
      removeColumn,
    ),
    check("첫 행을 제목으로 표시", block.header, (value) => {
      block.header = value;
      c.touch();
    }),
  );
}
function blocksEditor(c, blocks, attach = () => {}) {
  const kinds = {
    text: "텍스트",
    math: "수식",
    code: "코드 블록",
    table: "표",
    image: "이미지",
  };
  const kind = el(
    "select",
    { "aria-label": "추가할 블록 종류" },
    ...Object.entries(kinds).map(([k, v]) => el("option", { value: k }, v)),
  );
  return el(
    "div",
    { class: "stack" },
    ...blocks.map((b, i) => {
      let content;
      if (b.type === "image") content = imageFields(c, b, c.touch);
      else if (b.type === "table") content = tableEditor(c, b);
      else if (b.type === "code")
        content = valueField(c, b, "text", "코드", {
          type: "area",
          wide: true,
          rows: 5,
        });
      else
        content = valueField(
          c,
          b,
          b.type === "math" ? "latex" : "text",
          b.type === "math" ? "수식 (LaTeX)" : "본문",
          b.type === "math" ? { type: "area", wide: true } : area,
        );
      return el(
        "div",
        { class: "nested" },
        el(
          "div",
          { class: "panel-title" },
          heading(kinds[b.type] ?? "블록"),
          moves(c, blocks, i),
        ),
        content,
        check("다음 항목과 함께 배치", b.keep_with_next, (v) => {
          b.keep_with_next = v;
          c.touch();
        }),
      );
    }),
    el(
      "div",
      { class: "inline-row" },
      kind,
      btn(
        "블록 추가",
        () =>
          mutate(c, () => {
            const t = kind.value;
            attach(blocks);
            blocks.push(
              t === "table"
                ? {
                    type: t,
                    rows: [
                      ["항목", "값"],
                      ["", ""],
                    ],
                    header: true,
                  }
                : t === "image"
                  ? { type: t, file: Object.keys(c.p.figures)[0] ?? "" }
                  : t === "math"
                    ? { type: t, latex: "x^2" }
                    : { type: t, text: "" },
            );
          }),
        "plus",
      ),
    ),
  );
}
function questionsForm(c) {
  const list = c.p.questions,
    i = Math.min(c.index, Math.max(0, list.length - 1)),
    q = list[i];
  function add(copy = false) {
    mutate(c, () => {
      const item = copy ? structuredClone(q) : { prompt: "", points: 1 };
      if (copy) delete item.id;
      list.splice(q ? i + 1 : 0, 0, item);
      c.choose(q ? i + 1 : 0);
    });
  }
  const picker = field(
    "편집할 문항",
    String(i),
    (v) => {
      c.choose(Number(v));
      c.redraw();
    },
    {
      choices: list.map((x, n) => [
        String(n),
        String(n + 1).padStart(2, "0") +
          "  " +
          (x.prompt || "새 문항").slice(0, 75),
      ]),
    },
  );
  const buttons = [btn("문항 추가", () => add(), "plus")];
  if (q) {
    buttons.push(btn("복제", () => add(true), "copy"));
    for (const [offset, symbol] of [
      [-1, "up"],
      [1, "down"],
    ]) {
      const b = btn(
        offset < 0 ? "문항 위로" : "문항 아래로",
        () =>
          mutate(c, () => {
            [list[i], list[i + offset]] = [list[i + offset], q];
            c.choose(i + offset);
          }),
        symbol,
        "icon-button",
      );
      b.disabled = i + offset < 0 || i + offset >= list.length;
      buttons.push(b);
    }
    buttons.push(
      btn(
        "문항 삭제",
        () => {
          if (confirm("이 문항을 삭제할까요?"))
            mutate(c, () => {
              list.splice(i, 1);
              c.choose(Math.max(0, i - 1));
            });
        },
        "trash",
        "icon-button",
      ),
    );
  }
  const head = panel(
    q ? picker : heading("문항 0개"),
    el("div", { class: "toolbar" }, ...buttons),
  );
  if (!q) return [head];
  return [head, questionPanel(c, q, "문항 " + String(i + 1).padStart(2, "0"))];
}
function questionPanel(c, q, title, child = false) {
  const choice = !!q.choices?.length,
    answers = Array.isArray(q.answer) ? q.answer : [q.answer],
    selected = new Set(
      choice
        ? answers
            .map((a) =>
              typeof a === "string"
                ? q.choices.findIndex((v, i) => (v.id ?? String(i + 1)) === a) +
                  1
                : a,
            )
            .filter((a) => a > 0)
        : [],
    );
  function saveAnswers() {
    const a = [...selected].sort((a, b) => a - b);
    if (a.length) q.answer = a.length === 1 ? a[0] : a;
    else delete q.answer;
  }
  const options = choice
    ? el(
        "div",
        { class: "stack" },
        ...q.choices.map((value, n) => {
          const object = typeof value === "object" ? value : { text: value };
          const attach = () => {
            q.choices[n] = object;
          };
          const input = richField(
            "선택지 " + (n + 1),
            object.text ?? "",
            (text) => {
              object.text = text;
              if (typeof q.choices[n] === "object") attach();
              else q.choices[n] = text;
              c.touch();
            },
            { compact: true, rows: 1 },
          );
          return el(
            "div",
            { class: "stack" },
            el(
              "div",
              { class: "inline-row" },
              check(String(n + 1), selected.has(n + 1), (on) => {
                if (on) selected.add(n + 1);
                else selected.delete(n + 1);
                saveAnswers();
                c.touch();
              }),
              input,
              btn(
                "선택지 삭제",
                () =>
                  mutate(c, () => {
                    q.choices.splice(n, 1);
                    const remaining = [...selected];
                    selected.clear();
                    for (const s of remaining)
                      if (s !== n + 1) selected.add(s > n + 1 ? s - 1 : s);
                    saveAnswers();
                  }),
                "close",
                "icon-button",
              ),
            ),
            section(
              "선지 " + (n + 1) + " 설정",
              field("선지 ID", object.id, (v) => {
                attach();
                assign(object, "id", v);
                saveAnswers();
                c.touch();
              }),
              check("순서 고정", object.fixed, (v) => {
                attach();
                object.fixed = v;
                c.touch();
              }),
              blocksEditor(c, object.blocks ?? [], (list) => {
                attach();
                object.blocks = list;
              }),
            ),
          );
        }),
        btn("선택지 추가", () => mutate(c, () => q.choices.push("")), "plus"),
      )
    : valueField(c, q, "answer", "모범 답안", area);
  const figs = q.figures ?? [];
  return panel(
    heading(title),
    fields(
      field(
        "응답 방식",
        choice ? "choice" : "written",
        (v) => {
          if (
            !confirm("응답 방식을 바꾸고 기존 선택지와 정답을 초기화할까요?")
          ) {
            c.redraw();
            return;
          }
          mutate(c, () => {
            delete q.answer;
            if (q.type === "choice" || q.type === "written") q.type = v;
            if (v === "choice") q.choices = ["", ""];
            else delete q.choices;
          });
        },
        {
          choices: [
            ["choice", "객관식"],
            ["written", "서술형"],
          ],
        },
      ),
      valueField(c, q, "points", "배점", numeric),
      valueField(c, q, "prompt", "문제", area),
      valueField(c, q, "passage", "지문", area),
    ),
    el(
      "div",
      { class: "subgroup" },
      heading(choice ? "선택지 · 정답 체크" : "정답"),
      choice
        ? valueField(c, q, "choice_layout", "선지 배치", {
            choices: [["", "스타일 따름"], ...choiceLayouts],
          })
        : null,
      options,
    ),
    section(
      "해설 · 채점 기준",
      valueField(c, q, "explanation", "해설", area),
      valueField(c, q, "rubric", "채점 기준", area),
    ),
    section(
      "분류 · 인쇄 설정",
      fields(
        valueField(c, q, "id", "문항 ID"),
        valueField(c, q, "unit", "단원"),
        valueField(c, q, "difficulty", "난이도"),
        valueField(c, q, "type", "출제 유형", {
          placeholder: choice ? "choice" : "written",
        }),
        child
          ? null
          : field(
              "공통 지문",
              q.passage_id ?? "",
              (v) => {
                assign(q, "passage_id", v);
                c.touch();
              },
              {
                choices: [
                  ["", "사용 안 함"],
                  ...new Set([
                    ...Object.keys(c.p.metadata.passages ?? {}),
                    ...(q.passage_id ? [q.passage_id] : []),
                  ]),
                ],
              },
            ),
        valueField(c, q, "answer_lines", "답안 줄 수", numeric),
        child
          ? null
          : valueField(c, q, "section", "시험 영역", {
              choices: [
                ["", "없음"],
                ...Object.entries(c.p.metadata.sections ?? {}).map(
                  ([id, v]) => [id, v.title || id],
                ),
              ],
            }),
        child
          ? null
          : valueField(c, q, "min_height_mm", "최소 높이 (mm)", numeric),
        valueField(c, q, "work_space_mm", "풀이 공간 (mm)", numeric),
      ),
      ...(child
        ? []
        : [
            ["page_break_before", "이 문항부터 새 페이지"],
            ["column_break_before", "다음 단에서 시작"],
            ["span_columns", "문항 전체 너비"],
          ].map(([key, label]) =>
            check(label, q[key], (v) => {
              q[key] = v;
              c.touch();
            }),
          )),
      child
        ? null
        : field(
            "문항 나눔",
            q.keep_together == null ? "" : String(q.keep_together),
            (v) => {
              if (!v) delete q.keep_together;
              else q.keep_together = v === "true";
              c.touch();
            },
            {
              choices: [
                ["", "자동"],
                ["true", "한 단에 유지"],
                ["false", "나누기 허용"],
              ],
            },
          ),
    ),
    section(
      "문항 이미지",
      ...figs.map((f, n) => {
        const fig = typeof f === "string" ? { file: f } : f;
        return el(
          "div",
          { class: "nested" },
          moves(c, figs, n),
          imageFields(c, fig, () => {
            figs[n] = fig;
            c.touch();
          }),
        );
      }),
      btn(
        "이미지 배치",
        () =>
          mutate(c, () => {
            (q.figures ??= []).push({
              file: Object.keys(c.p.figures)[0] ?? "",
            });
          }),
        "plus",
      ),
    ),
    section(
      "본문 블록",
      blocksEditor(c, q.blocks ?? [], (list) => (q.blocks = list)),
    ),
    child
      ? null
      : section(
          "소문항",
          ...(q.subquestions ?? []).map((part, n) =>
            el(
              "div",
              { class: "nested" },
              moves(c, q.subquestions, n),
              questionPanel(c, part, "소문항 " + (n + 1), true),
            ),
          ),
          btn(
            "소문항 추가",
            () =>
              mutate(c, () => {
                (q.subquestions ??= []).push({ prompt: "" });
              }),
            "plus",
          ),
        ),
  );
}
function passagesForm(c) {
  const map = c.p.metadata.passages ?? {};
  const name = el("input", {
    "aria-label": "새 지문 ID",
    placeholder: "새 지문 ID",
  });
  return [
    panel(
      heading("공통 지문 " + Object.keys(map).length + "개"),
      ...Object.entries(map).map(([id, body]) =>
        el(
          "div",
          { class: "nested" },
          el(
            "div",
            { class: "panel-title" },
            heading(id),
            btn(
              "지문 삭제",
              () => {
                if (confirm("공통 지문을 삭제할까요?"))
                  mutate(c, () => {
                    delete map[id];
                    for (const q of c.p.questions)
                      if (q.passage_id === id) delete q.passage_id;
                  });
              },
              "trash",
              "icon-button",
            ),
          ),
          check("지문 전체 너비", body?.span_columns, (v) =>
            mutate(c, () => {
              const blocks =
                typeof body === "string"
                  ? [{ type: "text", text: body }]
                  : (body.blocks ?? body);
              map[id] = v ? { blocks, span_columns: true } : blocks;
            }),
          ),
          typeof body === "string"
            ? el(
                "div",
                { class: "stack" },
                richField(
                  "지문 내용",
                  body,
                  (v) => {
                    map[id] = v;
                    c.touch();
                  },
                  area,
                ),
                btn(
                  "블록으로 편집",
                  () =>
                    mutate(c, () => {
                      map[id] = [{ type: "text", text: map[id] }];
                    }),
                  "list",
                ),
              )
            : blocksEditor(c, body.blocks ?? body),
        ),
      ),
      el(
        "div",
        { class: "tag-input" },
        name,
        btn(
          "지문 추가",
          () => {
            const id = name.value.trim();
            if (!id || Object.hasOwn(map, id)) {
              c.note("새 지문 ID를 입력하세요.");
              return;
            }
            mutate(c, () => {
              c.p.metadata.passages = map;
              Object.defineProperty(map, id, {
                value: "",
                configurable: true,
                enumerable: true,
                writable: true,
              });
            });
          },
          "plus",
        ),
      ),
    ),
  ];
}
function figuresForm(c) {
  const input = el("input", {
    type: "file",
    accept: "image/*",
    multiple: true,
    hidden: true,
    "aria-label": "이미지 파일",
    onchange: async () => {
      try {
        const added = {};
        for (const file of input.files) {
          if (file.size > 15 * 1024 ** 2)
            throw Error("파일 하나의 최대 크기는 15 MB입니다.");
          if (
            Object.hasOwn(c.p.figures, file.name) &&
            !confirm(file.name + " 이미지를 교체할까요?")
          )
            continue;
          Object.defineProperty(added, file.name, {
            value: await readBase64(file),
            enumerable: true,
          });
        }
        mutate(c, () => {
          c.p.figures = { ...c.p.figures, ...added };
        });
      } catch (e) {
        c.note(e.message);
      }
    },
  });
  return [
    panel(
      el(
        "div",
        { class: "panel-title" },
        heading("이미지 파일", "image"),
        btn("이미지 선택", () => input.click(), "upload", "btn file-picker"),
      ),
      input,
      ...Object.keys(c.p.figures).map((name) =>
        el(
          "div",
          { class: "list-item" },
          el("span", { class: "asset-name" }, name),
          el(
            "div",
            { class: "row-actions" },
            btn(
              "이미지 삭제",
              () => {
                if (confirm(name + " 파일을 삭제할까요?"))
                  mutate(c, () => delete c.p.figures[name]);
              },
              "trash",
              "icon-button",
            ),
          ),
        ),
      ),
    ),
  ];
}
function stylesForm(c) {
  return Object.entries(c.defaults).map(([group, defaults]) => {
    const items = Object.entries(defaults).map(([k, base]) => {
      const val = c.p.style[group]?.[k] ?? base;
      const set = (v) => {
        assign(c.p.style[group] ?? (c.p.style[group] = {}), k, v);
        c.touch();
      };
      const label =
        group === "spacing_mm" && k === "columns"
          ? "칼럼 사이"
          : (styleLabels[k] ?? k);
      if (typeof base === "boolean") return check(label, val, set);
      if (group === "layout" && k === "columns")
        return field(label, String(val), (v) => set(Number(v)), {
          choices: [
            ["1", "1단"],
            ["2", "2단"],
          ],
        });
      if (k === "choice_layout")
        return field(label, val, set, { choices: choiceLayouts });
      if (k === "candidate_fields_position")
        return field(label, val, set, {
          choices: [
            ["top", "상단"],
            ["bottom", "하단"],
          ],
        });
      if (group === "alignment")
        return field(label, val, set, {
          choices: [
            ["left", "왼쪽"],
            ["center", "가운데"],
            ["right", "오른쪽"],
            ...(k === "title" ? [] : [["justify", "양쪽"]]),
          ],
        });
      return field(
        label,
        val,
        set,
        group === "colors" ? { type: "color" } : { ...numeric, step: "any" },
      );
    });
    return panel(
      heading(styleLabels[group] ?? group),
      el("div", { class: group === "show" ? "checks" : "fields" }, ...items),
    );
  });
}
function selectionForm(c) {
  const s = c.p.settings,
    mode = s.mode ?? "all",
    plan = c.p.blueprint,
    quotas = plan.quotas ?? [];
  const form = [
    field("문항 선택", mode, (v) => mutate(c, () => (s.mode = v)), {
      choices: [
        ["all", "전체 문항"],
        ["range", "범위 지정"],
        ["random", "무작위"],
        ["blueprint", "조건별 출제"],
        ["manifest", "확정 순서 불러오기"],
      ],
      wide: true,
    }),
  ];
  if (mode === "range")
    form.push(
      valueField(c, s, "range", "범위", { placeholder: "1-3,5", wide: true }),
    );
  if (mode === "random")
    form.push(
      valueField(c, s, "count", "뽑을 문항 수", { ...numeric, min: 1 }),
    );
  if (
    mode === "random" ||
    mode === "blueprint" ||
    (s.forms && mode !== "manifest")
  )
    form.push(
      valueField(c, s, "seed", "무작위 시드", {
        type: "number",
        placeholder: "17",
      }),
    );
  if (mode === "manifest") {
    const file = el("input", {
      type: "file",
      accept: ".json",
      "aria-label": "순서 파일 선택",
    });
    file.onchange = async () => {
      if (!file.files.length) return;
      try {
        const manifest = JSON.parse(await file.files[0].text());
        if (manifest?.version !== 1 || !Array.isArray(manifest.questions))
          throw Error();
        mutate(c, () => {
          s.manifest = manifest;
        });
      } catch {
        file.setCustomValidity(
          "올바른 유형별 manifest JSON 파일을 선택하세요.",
        );
        file.reportValidity();
      }
    };
    form.push(
      el(
        "label",
        { class: "field wide" },
        el(
          "span",
          {},
          s.manifest ? s.manifest.form + "형 순서 파일" : "순서 파일",
        ),
        file,
      ),
    );
  } else {
    form.push(
      valueField(c, s, "total_points", "목표 총점", numeric),
      field(
        "시험지 유형",
        String(s.forms ?? ""),
        (v) => mutate(c, () => assign(s, "forms", v ? Number(v) : null)),
        {
          choices: [
            ["", "단일 시험지"],
            ...Array.from({ length: 26 }, (_, i) => [
              String(i + 1),
              i === 0 ? "A형" : "A~" + String.fromCharCode(65 + i) + "형",
            ]),
          ],
        },
      ),
    );
    if (s.forms) {
      for (const [key, label] of [
        ["shuffle_questions", "유형별 문항 순서 변경"],
        ["shuffle_choices", "유형별 선지 순서 변경"],
      ]) {
        form.push(
          check(label, s[key] ?? true, (v) => {
            s[key] = v;
            c.touch();
          }),
        );
      }
    }
  }
  const out = [panel(fields(...form))];
  if (mode === "blueprint")
    out.push(
      panel(
        heading("출제 조건"),
        ...quotas.map((rule, i) => {
          const match = rule.match ?? (rule.match = {});
          return el(
            "div",
            { class: "nested" },
            el(
              "div",
              { class: "panel-title" },
              heading("조건 " + (i + 1)),
              moves(c, quotas, i),
            ),
            fields(
              valueField(c, rule, "count", "문항 수", { ...numeric, min: 1 }),
              field(
                "유형",
                match.type ?? "",
                (v) => {
                  assign(match, "type", v);
                  c.touch();
                },
                {
                  choices: [
                    ["", "전체"],
                    ["choice", "객관식"],
                    ["written", "서술형"],
                    ...new Set(
                      [...c.p.questions.map((q) => q.type), match.type].filter(
                        (t) => t && t !== "choice" && t !== "written",
                      ),
                    ),
                  ],
                },
              ),
              valueField(c, match, "unit", "단원"),
              valueField(c, match, "difficulty", "난이도"),
              valueField(c, match, "points", "문항 배점", numeric),
            ),
          );
        }),
        btn(
          "조건 추가",
          () =>
            mutate(c, () => {
              (plan.quotas ??= []).push({ count: 1, match: {} });
            }),
          "plus",
        ),
        valueField(c, plan, "total_points", "조건표 총점", numeric),
      ),
    );
  out.push(
    panel(
      heading("출력"),
      fields(...outputFields(c)),
      btn("출제 결과 확인", c.verify, "check"),
    ),
  );
  return out;
}
export function outputFields(c) {
  const s = c.p.settings;
  return [
    field(
      "문서",
      s.document ?? "exam",
      (v) => {
        s.document = v;
        c.touch();
      },
      { choices: Object.entries(docNames) },
    ),
    field(
      "파일 형식",
      s.format ?? "pdf",
      (v) => {
        s.format = v;
        c.touch();
      },
      {
        choices: [
          ["pdf", "PDF"],
          ["png", "PNG (ZIP)"],
        ],
      },
    ),
    valueField(c, s, "dpi", "PNG 해상도 (DPI)", {
      ...numeric,
      min: 36,
      max: 300,
      placeholder: "180",
    }),
  ];
}
export function drawForm(tab, c) {
  return {
    metadata: metaForm,
    questions: questionsForm,
    passages: passagesForm,
    figures: figuresForm,
    style: stylesForm,
    selection: selectionForm,
  }[tab](c);
}
