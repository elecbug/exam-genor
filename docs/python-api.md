# Python API

[Home](../README.md) · [Korean](python-api.kr.md)

## Generate documents

```python
from exam_genor import generate_exam

pages = generate_exam(
    "examples/science.meta.json",
    "examples/science.questions.jsonl",
    "build/quiz-pages",
    format="png",
    style_path="examples/science.style.json",
    random_count=4,
    seed=17,
)
print(pages[0])
```

For a range, pass `question_range="2-5,8"`. Leave both selection arguments unset to include the entire bank. The function returns a list of output paths in page order, or a single-element list for PDF.

Use `style_path` for a stylesheet, `figures_dir` for images, `blueprint_path` for quotas and `total_points` for a target score.

`generate_exam(..., document="bundle", blueprint_path="examples/assessment.blueprint.json", seed=17)` returns the exam, key and sheet paths in that order. `check_exam(metadata_path, bank_path, **options)` accepts the same selection, style and asset arguments and returns the preview dictionary.

## Forms and replay

Pass `forms=3` to write A, B and C directories with manifests. `shuffle_questions=False` or `shuffle_choices=False` preserves the corresponding order. For another copy of one form use `manifest_path="build/forms/B/form.manifest.json"` with the original bank. `check_exam` also accepts `manifest_path`.

A rendering or validation error raises `ExamError`. A multi-document export publishes the directory after all files have rendered.
