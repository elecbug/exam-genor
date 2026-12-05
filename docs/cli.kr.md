# 명령줄로 시험지 생성

[처음으로](../README.kr.md) · [English](cli.md)

Python 3.10 이상과 가상 환경을 사용합니다. 모든 예시는 저장소 루트에서 실행합니다.

```sh
python -m pip install .
exam-genor examples/science.meta.json examples/science.questions.jsonl -o build/science.pdf
```

`python -m exam_genor`로도 실행할 수 있습니다. 한글 인쇄에는 Noto Sans CJK KR 등 한글 글꼴이 필요합니다. PDF는 지정한 파일에 저장합니다. PNG 출력에는 비어 있거나 새로 만들 디렉터리를 지정합니다. 기본 180 DPI로 `page-001.png`부터 페이지마다 저장합니다.

## 선택과 총점

```sh
# 2~5번과 8번
exam-genor examples/science.meta.json examples/science.questions.jsonl --range 2-5,8 -o build/review.pdf

# 네 문항을 시드로 추출
exam-genor examples/science.meta.json examples/science.questions.jsonl --random 4 --seed 17 -o build/quiz.pdf

# 전체를 200 DPI 이미지로 출력
exam-genor examples/science.meta.json examples/science.questions.jsonl --all --format png --dpi 200 -o build/pages
```

`--all`이 기본입니다. 범위는 빈 줄을 제외한 문제은행의 1번부터 세고 양 끝을 포함합니다. 중복 범위는 한 번만 사용합니다. 무작위 추출은 중복 없이 뽑습니다. `--seed`로 추출 순서를 재사용할 수 있습니다. 인쇄 문항 번호는 1번부터입니다.

```sh
exam-genor examples/assessment.meta.json examples/assessment.questions.jsonl --figures examples/figures \
  --blueprint examples/assessment.blueprint.json --seed 17 --check
```

조건표는 `quotas` 배열로 작성합니다. 각 규칙의 `count`는 추출 수이며 `match`에 `unit`, `difficulty`, `type`, `points`를 지정할 수 있습니다. 빈 조건은 모든 문항과 일치합니다. 조건이 겹쳐도 문항은 한 번만 배정됩니다.

`--check`는 문항 번호, 원래 위치·ID, 시드, 총점, 조건별 집계, 배점·정답 누락을 JSON으로 표시합니다. `--total-points N` 또는 조건표 `total_points`로 목표 총점을 지정하세요. 무작위·조건별 출제는 문항 수와 점수 합계를 함께 만족하는 조합을 찾습니다. 전체·범위 모드는 지정한 문항의 합계를 검증합니다.

## 유형별 시험지와 재출력

```sh
exam-genor examples/forms.meta.json examples/forms.questions.jsonl --figures examples/figures --forms 3 --seed 17 --document bundle -o build/forms
exam-genor examples/forms.meta.json examples/forms.questions.jsonl --figures examples/figures --manifest build/forms/B/form.manifest.json --document bundle -o build/reprint-B
```

`--document`는 `exam`(기본), `answer-key`, `answer-sheet`, `bundle`을 받습니다. 세트는 한 번 추출해 시험지·정답지·답안지를 만듭니다. 정답지에는 정답, 해설, 채점 기준이 포함됩니다. 학생용 답안지에는 선지 번호나 필기 공간을 표시합니다.

`--forms N`은 A부터 최대 26개 유형을 생성합니다. A형은 추출 결과 순서를 유지합니다. 후속 유형은 영역 안에서 문항 묶음과 고정되지 않은 선지의 순서를 바꾸고 정답 번호를 갱신합니다. 공통 지문 내부는 원래 문항 순서를 따릅니다. `--keep-question-order`와 `--keep-choice-order`로 각각 순서를 유지할 수 있습니다. 가능한 배열이 적으면 여러 유형의 순서가 같을 수 있습니다.

각 디렉터리의 `form.manifest.json`은 해당 유형의 문제은행 위치·문항 ID·소문항을 포함한 선지 순서를 기록합니다. `--manifest`는 추출 옵션과 시드 없이 원본 문제은행에 사용합니다. 같은 조판 결과가 필요하면 메타데이터·스타일·그림·글꼴도 함께 보관하세요.
