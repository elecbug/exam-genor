# 문항 콘텐츠

[처음으로](../README.kr.md) · [English](question-content.md)

## 서식과 LaTeX

문제·선지·지문·텍스트 블록·표 셀·서술형 정답·해설·채점 기준과 시험지 머리말에 Markdown을 사용할 수 있습니다. ID, 파일명, 수험자 항목 이름은 일반 텍스트입니다. macOS에서는 Ctrl 대신 Command를 사용합니다.

| 서식 | 원문 | 단축키 |
| --- | --- | --- |
| 굵게 | `**강조**` | Ctrl+B |
| 기울임 | `*변수*` | Ctrl+I |
| 밑줄 | `<u>표시</u>` | Ctrl+U |
| 취소선 | `~~삭제~~` | Ctrl+Shift+X |
| 인라인 코드 | `` `print(x)` `` | Ctrl+E |
| 코드 블록 | 내용 위아래에 백틱 세 개, 첫 줄에 언어 지정 가능 | Ctrl+Shift+C |
| 인라인 수식 | `$\frac{a}{b}$` | Ctrl+Shift+M |

JSON 문자열에서 LaTeX의 역슬래시는 두 번 적습니다. 웹 입력란에서는 LaTeX를 그대로 씁니다. 본문의 달러 기호는 `\$`로 이스케이프할 수 있습니다. 코드 블록은 들여쓰기를 보존하고 내부 수식과 서식 기호를 문자로 인쇄합니다.

## 블록·공통 지문·이미지

메타데이터의 `passages`는 지문 ID별 문자열 또는 블록 배열입니다. 문항에서 `passage_id`로 참조하면 선택된 문항들만 원래 순서로 묶고 첫 문항 앞에 최종 번호 범위와 지문을 한 번 출력합니다. 지문만 본문 전체 너비로 출력하려면 지문 값을 `blocks`와 `"span_columns": true`가 있는 객체로 지정합니다. 뒤따르는 문항은 영역의 단 수를 따릅니다.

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

`text`는 Markdown, `math`는 블록 LaTeX, `code`는 들여쓰기를 보존하는 코드입니다. `table`의 각 행 길이는 같아야 하며 셀은 문자열이나 숫자입니다. `header: true`면 표가 페이지에 걸칠 때 제목 행을 반복합니다. `image`는 파일명으로 그림을 참조합니다. `keep_with_next: true`는 다음 블록이나 첫 선지 행과 함께 배치합니다. 연결한 콘텐츠가 한 페이지보다 길면 나눌 수 있습니다.

`--figures`로 폴더를 지정한 뒤 `figures` 배열이나 이미지 블록에 그 안의 파일명을 씁니다. JPEG, PNG, SVG 등을 사용할 수 있습니다. 선택한 문항에 들어가는 파일만 필요합니다. `width_percent`(0 초과, 최대 100) 또는 `width_mm`(양수) 중 하나로 너비를 지정합니다. 기본 너비는 스타일의 `figures.width_percent`입니다. 그림은 종횡비를 유지합니다.

```sh
exam-genor examples/science.meta.json examples/illustrated.questions.jsonl --figures examples/figures --style examples/science.style.json -o build/illustrated.pdf
```

## 이미지 선지와 고정 선지

선지는 문자열 또는 `id`, `text`, `blocks`, `fixed`를 가진 객체입니다. 텍스트와 블록 중 하나 이상을 입력합니다. ID는 문항 안에서 고유해야 하며 생략하면 원래 위치가 문자열 ID가 됩니다. 정답은 정수 번호나 문자열 ID이며 복수 정답도 배열로 지정합니다. 이미지의 상대 너비는 선지 안의 사용 가능한 너비를 기준으로 합니다. `fixed: true`인 선지는 모든 유형에서 같은 번호를 유지합니다.

```jsonl
{"prompt":"달의 위상 그림을 고르시오.","choice_layout":"two-column","choices":[{"id":"moon","blocks":[{"type":"image","file":"moon-phases.svg","width_percent":90}]},{"id":"other","text":"해당 없음","fixed":true}],"answer":"moon"}
```
