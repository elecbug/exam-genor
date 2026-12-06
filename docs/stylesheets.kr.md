# 스타일과 페이지 조판

[처음으로](../README.kr.md) · [English](stylesheets.md)

## 스타일 설정

PDF·PNG 모두 `--style`로 UTF-8 JSON 파일을 전달합니다. 바꾸려는 항목만 입력하면 나머지는 기본값을 사용합니다. 다음 예시는 제목을 가운데 정렬하고 제본용 왼쪽 여백을 넓히며, 날짜와 배점을 숨기고 답안 줄을 표시합니다.

```json
{
  "layout": {"candidate_fields_columns": 3, "question_number_style": "dotted", "choice_number_style": "circled"},
  "margins_mm": {"left": 22},
  "spacing_mm": {"questions": 8},
  "alignment": {"title": "center"},
  "show": {"date": false, "points": false, "answer_lines": true}
}
```

과학 문제은행에 [예제 스타일](../examples/science.style.json)을 적용해 볼 수 있습니다.

```sh
exam-genor examples/science.meta.json examples/science.questions.jsonl --style examples/science.style.json -o build/styled-science.pdf
```

| 그룹 | 항목과 기본값 | 효과 |
| --- | --- | --- |
| `layout` | `columns` 2, `candidate_fields_columns` 2, `candidate_fields_position` `"top"` | 문제 본문은 1단 또는 2단입니다. 수험자 정보는 열 사이 간격 6mm가 용지 너비에 들어가는 범위에서 양의 정수로 한 줄의 칸 수를 따로 지정합니다. `"bottom"`으로 첫 페이지 꼬리말 위에 배치합니다. 기본 `choice_layout`은 `vertical`입니다. |
| `figures` | `width_percent` 100 | 단 너비에 대한 기본 이미지 너비(%). 그림별 너비로 덮어쓸 수 있습니다. |
| `margins_mm` | `top` 17, `right` 17, `bottom` 19, `left` 17 | A4 여백(mm). 아래 여백은 꼬리말을 포함합니다. |
| `spacing_mm` | `columns` 10, `questions` 6, `choices` 1.2, `answer_lines` 7 | 단 사이, 문항 사이, 선지 행 사이 간격과 답안 줄 높이(mm) |
| `alignment` | `title`, `prompt`, `passage`, `choices` 모두 `"left"` | `"left"`, `"center"`, `"right"`와 제목 이외의 `"justify"` 정렬 |
| `font_size_pt` | `title` 26, `body` 10 | 제목과 본문 크기(pt). 본문 크기는 지문과 선지에도 적용됩니다. |
| `colors` | `text` #192c32, `accent` #245850, `muted` #4f6265, `rule` #afbfbe, `instruction_background` #f0f5f3 | 본문, 강조, 보조 글자, 구분선과 안내문 배경 색상(6자리 16진수) |
| `show` | `column_divider` 기본 `false`, 나머지 기본 `true` | 아래 표의 항목별 표시 여부 |

## 문제와 선지 번호 스타일

`layout.question_number_style`로 문제 번호를, `layout.choice_number_style`로 객관식 선지 번호를 지정합니다. 위 예시에서는 문제 번호가 `1.`, 선지 번호가 ①, ②, ③으로 인쇄됩니다. 교사용 정답지의 정답 번호와 학생용 답안지의 표시 칸에도 선지 번호 스타일을 적용합니다. 선지 순서를 섞은 시험지도 같은 설정을 따릅니다. 원문자 형식에서 51번부터는 숫자 둘레에 원을 그립니다.

| 값 | 인쇄되는 번호 |
| --- | --- |
| `padded` (문제 기본값) | 01, 02, …, 10 |
| `plain` | 1, 2, …, 10 |
| `parenthesized` (선지 기본값) | (1), (2), …, (10) |
| `circled` | ①, ②, …, ⑩ |
| `dotted` | 1., 2., …, 10. |

## 표시 항목

`show`의 각 키에 JSON 불리언을 지정합니다.

| 키 | 표시 위치 |
| --- | --- |
| `title`, `organization`, `date`, `duration_minutes`, `instructions` | 첫 페이지 머리말의 개별 항목. 제목을 숨기면 PDF 제목 메타데이터에서도 제외합니다. |
| `subject` | 첫 페이지 머리말과 각 페이지 꼬리말의 과목명 |
| `question_count` | 머리말에 표시할 선택 문항 수 |
| `candidate_fields` | 메타데이터에 입력한 순서대로 표시할 수험자 정보 칸 전체 |
| `page_numbers` | 꼬리말의 현재/전체 페이지 |
| `points` | 배점이 있는 각 문제 끝의 괄호 배점 |
| `answer_lines` | 문제 아래의 필기 줄. `false`로 숨기고 `true`로 문항별 줄 수를 적용합니다. |
| `column_divider` | 2단 영역의 가운데 세로 구분선. 머리말 아래부터 꼬리말 위까지 표시하며 1단은 본문 전체 너비를 사용합니다. |

항목과 답안 줄을 숨기면 그 공간도 비웁니다. 머리말 또는 꼬리말의 모든 항목이 숨겨지면 해당 구분선도 없어집니다. 인쇄 표기의 언어는 메타데이터의 `language`로 정합니다.

## 문항별 조판

| 문항 필드 | 효과 |
| --- | --- |
| `choice_layout` | `vertical` 세로, `horizontal` 한 줄, `two-column` 두 열, `auto` 자동. 자동은 현재 너비와 선지 길이를 측정해 한 줄·두 열·세로 중에서 선택합니다. |
| `page_break_before` | 새 페이지에서 시작합니다. |
| `column_break_before` | 다음 단에서 시작합니다. 1단에서는 다음 페이지로 이동합니다. |
| `span_columns` | 해당 문항만 본문 전체 너비로 출력하고 이후 문항은 영역의 단 수를 따릅니다. |
| `keep_together` | `true`면 한 단에 들어가는 문항을 함께 배치합니다. `false`면 분할을 허용하고 생략하면 자동으로 처리합니다. |
| `min_height_mm` | 내용을 포함한 문항 최소 높이(mm)를 지정합니다. |

영역마다 메타데이터의 `columns`를 1 또는 2로 지정할 수 있습니다. 혼합 배치의 단 구분선은 2단 영역에만 표시합니다. 정답지와 답안지는 1단입니다.
