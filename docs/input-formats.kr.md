# 메타데이터와 문제은행

[처음으로](../README.kr.md) · [English](input-formats.md)

메타데이터는 UTF-8 JSON 객체입니다. `{}`, 누락된 제목, `null` 또는 빈 제목으로도 양식을 만들 수 있습니다.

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


`title`, `organization`, `subject`, `date`, `instructions`는 인쇄할 문자열입니다. `date`는 입력한 표기대로 출력됩니다. `language`는 `ko`(기본) 또는 `en`이고 `duration_minutes`는 양의 정수입니다. `candidate_fields`는 수험자가 기입할 항목 이름 배열입니다. 입력 순서대로 한 줄에 두 칸씩 표시하며 기본값은 빈 배열입니다. 위치와 출력 여부는 [스타일](stylesheets.kr.md)에서 설정합니다.

## 문항

문제은행은 UTF-8 JSONL 파일이며 비어 있지 않은 줄 하나가 문항 하나입니다. 문자열 안의 줄바꿈은 `\n`으로 입력합니다.

| 필드 | 용도 |
| --- | --- |
| `prompt`, `passage` | 문제와 지문. 문제를 비워도 레이아웃 초안을 출력할 수 있으며 출제 검증은 문제 내용이 필요합니다. |
| `id` | 문제은행 내에서 고유한 문항 ID |
| `points`, `answer_lines`, `work_space_mm` | 배점, 답안 줄 수, 추가 풀이 공간(mm). 배점과 줄 수는 0 이상의 정수입니다. |
| `choices`, `answer` | 문자열 또는 객체 선지 배열. 정답은 1부터 시작하는 번호, 선지 ID, 복수 정답 배열 또는 서술형 모범 답안입니다. |
| `explanation`, `rubric` | 교사용 해설과 채점 기준 |
| `unit`, `difficulty`, `type` | 조건별 출제 분류. 유형을 생략하면 선지가 있는 문항은 `choice`, 그 외에는 `written`입니다. |
| `figures`, `blocks`, `passage_id` | 그림 목록, 순서가 있는 콘텐츠 블록, 공통 지문 ID |
| `section`, `subquestions` | 시험 영역 ID, 소문항 배열 |

## 시험 영역과 소문항

메타데이터에 `"sections": {"analysis": {"title": "자료 해석", "columns": 1}}`을 선언하고 각 문항에 `"section": "analysis"`를 지정합니다. 영역은 선택 결과에 처음 등장한 순서로 출력됩니다. 단 수를 생략하면 전체 스타일을 따릅니다. 같은 공통 지문을 참조하는 문항은 같은 영역에 넣습니다.

`subquestions`는 한 단계의 소문항을 담습니다. 각 소문항은 (a), (b) 순서로 표시되며 문제, 그림·블록, 선지, 배점, 정답, 해설, 채점 기준과 답안 공간을 개별 지정할 수 있습니다. 모든 소문항에 배점이 있으면 자동으로 합산합니다. 상위 문항에도 배점이 있으면 합계가 일치해야 합니다. 일부 소문항에 배점이 없다면 총점 기반 추출에 쓸 상위 배점을 직접 지정하세요.

```jsonl
{"prompt":"관측 결과를 해석하시오.","subquestions":[{"prompt":"변한 양 두 가지는?","points":2,"answer_lines":2,"answer":"온도와 질량"},{"prompt":"일정한 양은?","points":1,"choices":["부피","질량"],"answer":1}]}
```

[문항별 조판 설정](stylesheets.kr.md) · [서식과 이미지 선지](question-content.kr.md)
