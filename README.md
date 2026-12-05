# exam-genor

Turn exam metadata and a question bank into a printable A4 paper with one or two columns. Export a searchable PDF or one PNG per page. The included Korean science exam shows multiple-choice questions, reading passages and ruled space for written answers.

## Quick start

Use Python 3.10 or later. From the repository root, run the following commands in a virtual environment.

```sh
python -m pip install .
exam-genor examples/metadata.json examples/questions.jsonl -o build/science.pdf
```

Open `build/science.pdf` to print the full paper. You can also run the CLI as `python -m exam_genor`. The Python package includes the typesetting engine. For Korean text, install a system font with Hangul coverage, such as Noto Sans CJK KR and Noto Serif CJK KR.

## Generate a matched exam, key and answer sheet

```sh
exam-genor examples/assessment.json examples/assessment.jsonl --figures examples/figures \
  --blueprint examples/blueprint.json --seed 17 --document bundle -o build/assessment
```

A bundle draws once and writes `exam.pdf`, `answer-key.pdf` and `answer-sheet.pdf` into a new or empty directory. With `--format png`, each document gets its own page directory. All three finish rendering before the bundle appears. Use `--document exam` (default), `answer-key` or `answer-sheet` for individual outputs. A seed lets separate invocations reproduce the same draw.

The teacher key includes final numbers, optional bank IDs, scores, answers, explanations and scoring rubrics. Missing answers are labeled on the key. Student copies omit the answers and grading notes. The answer sheet prints a marking position for every choice or writing space for a written response. The key and answer sheet use a single column and fit independently of the exam’s page breaks.

## Choose questions

```sh
# Include positions 2 through 5 and position 8.
exam-genor examples/metadata.json examples/questions.jsonl --range 2-5,8 -o build/review.pdf

# Draw four questions and reproduce their order with the same seed.
exam-genor examples/metadata.json examples/questions.jsonl --random 4 --seed 17 -o build/quiz.pdf

# Export the whole paper as 200 DPI images.
exam-genor examples/metadata.json examples/questions.jsonl --all --format png --dpi 200 -o build/pages
```

Omit the selection flag or pass `--all` to use the whole bank. Ranges use one-based positions in the bank, ignore blank lines, include both endpoints and preserve bank order. Overlapping ranges include each position once. Random selection samples without replacement and prints in draw order. The same bank, seed and Python version reproduce the selection. The printed paper numbers the selected questions starting at 1.

PDF is the default format. Its output path is a file and generating it again replaces that file. For PNG, supply a new or empty directory. Pages are named `page-001.png`, `page-002.png` and so on. The default resolution is 180 DPI.

### Draw by quota and check the score

Use a UTF-8 blueprint JSON file to draw specified numbers of questions without replacement. All fields in a rule’s `match` must match exactly. Supported filters are `unit`, `difficulty`, `type` and integer `points`. An empty match accepts any question. Overlapping rules allocate distinct questions and report an error if the combination cannot be filled.

```json
{
  "quotas": [
    {"count": 8, "match": {"type": "choice", "points": 10}},
    {"count": 2, "match": {"type": "written", "points": 10}}
  ],
  "total_points": 100
}
```

```sh
exam-genor examples/assessment.json examples/assessment.jsonl --figures examples/figures \
  --blueprint examples/blueprint.json --seed 17 --check
```

`--check` prints JSON with each quota’s candidate and selected counts, the points assigned, unscored questions, missing answers, the seed and the final mapping from printed numbers to bank positions and IDs. It does not write output files. Use the reported seed to replay an unseeded random preview. Set `--total-points N` with any selection mode or set `total_points` in the blueprint. This checks the actual draw before writing. An unscored question or a mismatch fails the check. To guarantee a score by construction, specify point values in the quotas.

## Style the paper

Pass a UTF-8 JSON stylesheet with `--style` for either output format. Include only the settings you want to change. The following file centers the title, leaves a wider left margin for binding and prints an undated worksheet with answer lines and hidden scores.

```json
{
  "margins_mm": {"left": 22},
  "spacing_mm": {"questions": 8},
  "alignment": {"title": "center"},
  "show": {"date": false, "points": false, "answer_lines": true}
}
```

Try the supplied [example stylesheet](examples/style.json) with the science question bank.

```sh
exam-genor examples/metadata.json examples/questions.jsonl --style examples/style.json -o build/styled-science.pdf
```

| Group | Settings and defaults | Effect |
| --- | --- | --- |
| `layout` | `columns` 2, `candidate_fields_position` `"top"` | Choose one or two columns. Place candidate fields at the top of the first page or above its footer with `"bottom"`. |
| `figures` | `width_percent` 100 | Default image width as a percentage of the question column. Each image can override it. |
| `margins_mm` | `top` 17, `right` 17, `bottom` 19, `left` 17 | A4 page margins in millimeters. The bottom margin includes the footer. |
| `spacing_mm` | `columns` 10, `questions` 6, `choices` 1.2, `answer_lines` 7 | Gutter between columns, gap between questions, gap between choices and height of each ruled answer row, in millimeters. |
| `alignment` | `title`, `prompt`, `passage`, `choices` all default to `"left"` | Each accepts `"left"`, `"center"` or `"right"`. Prompt, passage and choice text also accept `"justify"`. |
| `font_size_pt` | `title` 26, `body` 10 | Point sizes for the title and question text. Body size also applies to passages and choices. |
| `colors` | `text` #192c32, `accent` #245850, `muted` #4f6265, `rule` #afbfbe, `instruction_background` #f0f5f3 | Six-digit hex color strings for text, accents, secondary labels, rules and the instruction panel. |
| `show` | Field switches default to `true`, `column_divider` defaults to `false` | Select which fields and rules appear, as listed below. |

### Choose what appears

Use JSON booleans in `show` to control visibility across the exam.

| Keys | Where they appear |
| --- | --- |
| `title`, `organization`, `date`, `duration_minutes`, `instructions` | Individual fields in the first-page header. Hiding the title also omits it from the PDF title metadata. |
| `subject` | Subject in the first-page header and each page footer |
| `question_count` | Number of selected questions in the header |
| `candidate_fields` | All candidate information fields declared in the metadata, in their original order |
| `page_numbers` | Current and total pages in the footer |
| `points` | Point value in parentheses at the end of each prompt that specifies one |
| `answer_lines` | Ruled writing space below each question. Set this to `false` for a separate answer sheet. Setting it to `true` uses each question’s line count. |
| `column_divider` | Set to `true` to draw a vertical line down the middle of the two-column gutter. It starts below the header and ends above the footer on each page. Single-column papers always use the full text width. |

Hidden fields and answer lines release their space. When every field in a header or footer is hidden, its divider is omitted too. The `language` metadata setting controls the language of printed labels.

## Metadata JSON

Save the metadata as a single UTF-8 JSON object. Only `title` is required. The following example prints two labeled spaces for candidate information and uses English labels for time and point values.

```json
{
  "title": "Earth and Moon",
  "organization": "Hanbit Middle School",
  "subject": "Earth Science",
  "candidate_fields": ["Name", "Student ID"],
  "date": "June 18, 2026",
  "duration_minutes": 45,
  "language": "en",
  "instructions": "Show your reasoning in the space provided."
}
```

`candidate_fields` is an optional array of nonempty labels. Each label gets a writing line on the first page. Fields are placed left to right, two per row. Omitting the array or using `[]` produces no candidate fields. Use `"layout": {"candidate_fields_position": "bottom"}` in the stylesheet to place them below the question area. For an anonymous exam, use `"show": {"candidate_fields": false}` to hide the fields at either position.

`duration_minutes` is a positive integer. The remaining fields are strings. `language` accepts `ko` (default) or `en`. Use the desired display format for `date`.

## Question bank JSONL

Write one JSON object per line in a UTF-8 file. Use `\n` inside a JSON string for a line break. Question text is printed literally.

```jsonl
{"prompt":"Which object orbits Earth?","choices":["The Moon","The Sun","Mars"],"points":2}
{"prompt":"When was the shadow shortest? Explain your reasoning.","passage":"09:00 — 82 cm\n12:00 — 34 cm\n15:00 — 71 cm","answer_lines":3,"points":4}
```

| Field | Type | Printed content |
| --- | --- | --- |
| `prompt` | Nonempty string, required | Question text |
| `passage` | String | Reading or observation below the prompt |
| `figures` | Array of filenames or image objects | Centered images below the prompt and passage, before the choices |
| `choices` | Array of nonempty strings | Numbered options in the supplied order |
| `answer_lines` | Nonnegative integer | Number of ruled lines for handwriting, default 0 |
| `points` | Nonnegative integer | Score after the prompt, as in `04 Which object orbits Earth? (2 pts)`. Omitted when absent. |
| `id` | Unique nonempty string | Stable bank identifier in the preview and teacher key |
| `answer` | Choice number, array of distinct choice numbers, or written response string | One-based correct option(s) for a question with choices, or the model answer for a written question |
| `explanation`, `rubric` | Strings | Teacher-only explanation and scoring criteria |
| `unit`, `difficulty`, `type` | Strings | Quota filters. Type defaults to `choice` when choices are present and `written` otherwise. |
| `passage_id` | String | Reference to a shared passage in the metadata |
| `blocks` | Ordered array | Text, math, tables and images between the legacy passage/figures and the choices |
| `page_break_before` | Boolean | Begin this question on a fresh exam page. Ignored for the first selected question. |
| `work_space_mm` | Nonnegative number | Additional unruled workspace in millimeters. Also used for written responses on the answer sheet. |

The default paper flows down the left column and then down the right. Short two-column papers balance the columns by the height of the printed questions. Single-column papers flow from top to bottom. Longer papers continue onto additional pages.

### Shared passages

Add a `passages` object to the metadata. Each key is a passage ID and its value is either a string or an array of content blocks. Reference the ID from any number of bank entries. For example, metadata containing `"passages": {"trial": "The sample was observed twice."}` supplies the text for this bank entry.

```jsonl
{"id":"Q12","passage_id":"trial","prompt":"How many observations were made?","answer":"Two."}
```

Selection still counts individual questions. The first selected member determines where its group appears. Selected members of that group print together in original bank order, under one passage labeled with their final numbers, such as `[2–4]` or `[2]`. Unselected members are left out. All three documents use the resulting order.

### Ordered content and print layout

The following JSON object is shown across lines for readability. Put it on one line in a JSONL file.

```json
{
  "prompt": "Calculate the speed using the measurements.",
  "blocks": [
    {"type": "text", "text": "Use the mean time from the two trials."},
    {"type": "table", "header": true, "rows": [["Trial", "Time (s)"], [1, 4], [2, 6]]},
    {"type": "math", "latex": "v = \\frac{d}{t}"},
    {"type": "image", "file": "apparatus.png", "width_mm": 40, "keep_with_next": true}
  ],
  "choices": ["2 m/s", "4 m/s"],
  "answer": 2
}
```

Math blocks accept LaTeX math expressions including fractions and matrices. They render locally as vector graphics. Text blocks print literally. Table rows must be nonempty and rectangular, with string or numeric cells. The optional header row repeats when a table spans pages. Image blocks use the same folder and width settings as `figures`. A block with `keep_with_next: true` stays with the following block, including the first choice after a question’s last block. A chain taller than the printable area can split. Use `page_break_before` on a question to start a new page in either column layout.

The [assessment metadata](examples/assessment.json), [question bank](examples/assessment.jsonl) and [blueprint](examples/blueprint.json) form a runnable example.

### Insert images

Pass the image directory with `--figures`. List filenames from that directory in each question’s `figures` array, in print order. Only the selected questions need their image files present. Photos such as JPEG and PNG and diagrams such as SVG work with both PDF and PNG output.

```sh
exam-genor examples/metadata.json examples/illustrated.jsonl --figures examples/figures --style examples/style.json -o build/illustrated.pdf
```

```jsonl
{"prompt":"Compare the photographs.","figures":["overview.jpg",{"file":"detail.png","width_percent":75},{"file":"scale.png","width_mm":30}],"answer_lines":3}
```

A filename alone uses the stylesheet’s `figures.width_percent`. For a per-image width, supply either `width_percent` (greater than 0, up to 100) or `width_mm` (a positive print width in millimeters). Images keep their aspect ratio and fit within the column width and the printable page height. For the Python API, pass the directory as `figures_dir="examples/figures"`.

## Call from Python

```python
from exam_genor import generate_exam

pages = generate_exam(
    "examples/metadata.json",
    "examples/questions.jsonl",
    "build/quiz-pages",
    format="png",
    style_path="examples/style.json",
    random_count=4,
    seed=17,
)
print(pages[0])
```

For a range, pass `question_range="2-5,8"`. Leave both selection arguments unset to include the entire bank. The function returns a list of output paths in page order, or a single-element list for PDF.

`generate_exam(..., document="bundle", blueprint_path="examples/blueprint.json", seed=17)` returns the exam, key and sheet paths in that order. `check_exam(metadata_path, bank_path, **options)` accepts the same selection, style and asset arguments and returns the preview dictionary.
