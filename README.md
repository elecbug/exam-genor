# exam-genor

Turn exam metadata and a question bank into a printable, two-column A4 paper. Export a searchable PDF or one PNG per page. The included Korean science exam shows multiple-choice questions, reading passages and ruled space for written answers.

## Quick start

Use Python 3.10 or later. From the repository root, run the following commands in a virtual environment.

```sh
python -m pip install .
exam-genor examples/metadata.json examples/questions.jsonl -o build/science.pdf
```

Open `build/science.pdf` to print the full paper. You can also run the CLI as `python -m exam_genor`. The Python package includes the typesetting engine. For Korean text, install a system font with Hangul coverage, such as Noto Sans CJK KR and Noto Serif CJK KR.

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

## Metadata JSON

Save the metadata as a single UTF-8 JSON object. Only `title` is required. The following example uses English labels for the name field, time and point values.

```json
{
  "title": "Earth and Moon",
  "organization": "Hanbit Middle School",
  "subject": "Earth Science",
  "date": "June 18, 2026",
  "duration_minutes": 45,
  "language": "en",
  "instructions": "Show your reasoning in the space provided."
}
```

`duration_minutes` is a positive integer. The other fields are strings. `language` accepts `ko` (default) or `en`. Use the desired display format for `date`.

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
| `choices` | Array of nonempty strings | Numbered options in the supplied order |
| `answer_lines` | Nonnegative integer | Number of ruled lines for handwriting, default 0 |
| `points` | Nonnegative integer | Score beside the question number, omitted when absent |

The paper flows down the left column and then down the right. Short papers balance the columns by the height of the printed questions. Longer papers continue onto additional pages.

## Call from Python

```python
from exam_genor import generate_exam

pages = generate_exam(
    "examples/metadata.json",
    "examples/questions.jsonl",
    "build/quiz-pages",
    format="png",
    random_count=4,
    seed=17,
)
print(pages[0])
```

For a range, pass `question_range="2-5,8"`. Leave both selection arguments unset to include the entire bank. The function returns a list of output paths in page order, or a single-element list for PDF.
