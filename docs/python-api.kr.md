# Python API

[처음으로](../README.kr.md) · [English](python-api.md)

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

`generate_exam`은 생성한 파일들의 `Path` 목록을 반환합니다. PDF 한 개는 원소 하나, PNG는 페이지 순서, `document="bundle"`은 시험지·정답지·답안지 순서입니다. `question_range="2-5,8"`로 범위를 지정하거나 `random_count`와 `seed`로 무작위 추출합니다. 모두 생략하면 전체 문제은행을 사용합니다.

`style_path`로 스타일, `figures_dir`로 이미지 디렉터리, `blueprint_path`로 조건표, `total_points`로 목표 총점을 지정합니다. `forms=3`은 A/B/C 디렉터리와 순서 파일을 만듭니다. `shuffle_questions=False`와 `shuffle_choices=False`로 해당 순서를 유지할 수 있습니다. `manifest_path="build/forms/B/form.manifest.json"`으로 B형을 다시 출력합니다.

`check_exam(metadata_path, bank_path, **options)`은 선택·스타일·그림·순서 파일 옵션을 받아 점수와 문항별 결과를 사전 검증합니다. 입력 또는 조판 오류는 `ExamError`로 처리할 수 있습니다. 세트는 모든 파일의 조판이 끝난 후 최종 디렉터리에 게시됩니다.
