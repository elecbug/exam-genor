# 스타일과 페이지 조판

[처음으로](../README.kr.md) · [English](stylesheets.md)

`--style`로 UTF-8 JSON 파일을 전달합니다. 바꾸려는 항목만 넣으면 나머지는 기본값을 사용합니다.

```json
{
  "margins_mm": {"left": 22},
  "spacing_mm": {"questions": 8},
  "alignment": {"title": "center"},
  "show": {"date": false, "points": false, "answer_lines": true}
}
```

| 그룹 | 항목과 기본값 |
| --- | --- |
| `layout` | `columns: 2`, `candidate_fields_position: "top"`, `choice_layout: "vertical"`. 1단 또는 2단, 첫 페이지 수험자 칸 상단·하단(`bottom`), 기본 선지 배치를 지정합니다. |
| `figures` | `width_percent: 100`. 그림별 너비가 없을 때 적용합니다. |
| `margins_mm` | 위 17, 오른쪽 17, 아래 19, 왼쪽 17 mm (`top`, `right`, `bottom`, `left`) |
| `spacing_mm` | `columns: 10`, `questions: 6`, `choices: 1.2`, `answer_lines: 7`. 단 사이, 문항 사이, 선지 행 사이 간격과 답안 줄 높이(mm) |
| `alignment` | `title`, `prompt`, `passage`, `choices` 모두 `left`. `center`, `right`도 가능하며 제목 이외에는 `justify`를 지원합니다. |
| `font_size_pt` | `title: 26`, `body: 10` (pt) |
| `colors` | `text` #192c32, `accent` #245850, `muted` #4f6265, `rule` #afbfbe, `instruction_background` #f0f5f3 |

## 표시 항목

`show`의 값은 불리언입니다. `column_divider`만 기본 꺼짐이고 나머지는 기본 켜짐입니다. 숨긴 항목은 그 공간도 비웁니다.

- `title`, `organization`, `date`, `duration_minutes`, `instructions`는 머리말의 개별 항목입니다. 제목을 숨기면 PDF 제목 메타데이터에서도 제외합니다.
- `subject`는 머리말과 꼬리말의 과목명, `question_count`는 선택한 상위 문항 수, `page_numbers`는 현재/전체 페이지입니다.
- `candidate_fields`는 메타데이터에 입력한 수험자 정보 칸 전체를 제어합니다.
- `points`는 문제 끝의 괄호 배점, `answer_lines`는 시험지의 답안 줄, `column_divider`는 2단 영역 안의 세로 구분선을 제어합니다.

## 문항별 조판

| 문항 필드 | 효과 |
| --- | --- |
| `choice_layout` | `vertical` 세로, `horizontal` 한 줄, `two-column` 두 열, `auto` 자동. 자동은 현재 너비와 선지 길이를 측정해 한 줄·두 열·세로 중에서 선택합니다. |
| `page_break_before` | 새 페이지에서 시작합니다. |
| `column_break_before` | 다음 단에서 시작합니다. 1단에서는 다음 페이지로 이동합니다. |
| `span_columns` | 해당 문항만 본문 전체 너비로 출력하고 이후 문항은 영역의 단 수를 따릅니다. |
| `keep_together` | `true`면 한 단에 들어가는 문항을 함께 배치합니다. `false`면 분할을 허용하고 생략하면 자동으로 처리합니다. |
| `min_height_mm` | 내용을 포함한 문항 최소 높이(mm)를 지정합니다. |

영역마다 메타데이터에서 `columns`를 1 또는 2로 지정할 수 있습니다. 정답지와 답안지는 1단을 사용합니다. [스타일 예제](../examples/science.style.json)
