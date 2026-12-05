# Web editor

[Home](../README.md) · [한국어](web-editor.kr.md)

- Use the sidebar to edit exam information, questions, shared passages, images, style and selection rules. Use **폼 편집** for labeled fields and checkboxes or **JSON** for the current section’s source. **JSON 적용** applies the draft. Invalid JSON stays in the editor until corrected.
- In a printable text field, choose **원문** to edit Markdown or **스타일** to edit with formatting visible. Click a typeset formula to edit its LaTeX. Both views update the same source string. The toolbar and shortcuts work in either view.
- The preview renders the actual exam. Use **−** and **+** to zoom from 50% to 250%, then scroll to inspect the page. Click the percentage to fit the whole page again. **시험지 생성** downloads the selected PDF, a ZIP of PNG pages, or a ZIP of all three documents. The selection panel includes the generator’s count and score check. The preview shows form A when generating multiple forms. Random and blueprint draws use seed 17 when the web seed field is empty so the preview and download agree.
- **불러오기** and **내보내기** work with a portable project or one configuration at a time. A full project includes metadata, the bank, style, blueprint, output settings and Base64-encoded figures. Filenames can be arbitrary on import; select the file’s content type. Export uses the exam title and a type marker.
- To save a private draft, choose **저장**, then sign in or create an account. **내 프로젝트** opens saved drafts for the signed-in account. Saving includes uploaded figures. If two tabs edit the same revision, a conflicting save is rejected and the current draft can still be exported.
- To reuse a stylesheet, open **스타일 → 내 스타일 템플릿**, enter a name and choose **현재 스타일 저장**. From another project, select the saved template and choose **적용**. This copies its settings into the project, including future exports. You can update or delete a template independently of the projects that used it. Templates are private to each account and persist in the same SQLite volume as projects.

| Content | Default export filename |
| --- | --- |
| Complete project | `<title>.project.json` |
| Exam metadata | `<title>.meta.json` |
| Question bank | `<title>.questions.jsonl` |
| Stylesheet | `<title>.style.json` |
| Selection blueprint | `<title>.blueprint.json` |
| Selection and output settings | `<title>.settings.json` |

Use **시험 정보 → 시험 영역** to define sections. In **문제은행**, add subquestions, assign a section or change column flow under **분류 · 인쇄 설정**. Each choice has a settings panel for its ID, fixed position and content blocks. In **출제 설정**, select a form count and choose which orders to vary. Download the ZIP and retain each form’s manifest. To print that form again, choose **확정 순서 불러오기** and open its manifest with the original bank.

An empty bank with whole-bank selection produces a downloadable blank paper. If assembly fails, the preview displays a blank form and the error. Correct the input to enable a successful download.
