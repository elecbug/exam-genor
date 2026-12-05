# Web editor

[Home](../README.md) · [Korean](web-editor.kr.md)

## Interface and print language

Use the language selector beside **My projects** to switch between Korean and English. The editor starts in Korean and remembers your choice in this browser. To change labels on the printed paper, choose **Exam details → Print language**. Exam content stays in the language in which you wrote it.

## Edit an exam

1. Open **Exam details** to enter the exam title, candidate fields and sections. Each section can have its own title and column count.
2. In **Question bank**, add a question or a subquestion. Open **Choice 1 settings** to set an ID, fix its position or add image and table blocks. **Classification and print settings** controls section assignment, column breaks and full-width questions.
3. Use **Form** for labeled inputs and checkboxes. Use **JSON** to edit the current section’s source and **Apply JSON** to apply it. Invalid JSON stays editable. Printable text fields have **Source** and **Styled** views of the same Markdown. Both support formatting shortcuts. Click a rendered equation to edit its LaTeX.

## Selection, preview and download

In **Selection**, choose a range, a random draw or a quota under **Question selection**. **Check selection** shows the resulting question count and score. Under **Exam forms**, choose how many forms to generate and whether to shuffle questions and choices. The web editor uses seed 17 when the seed field is empty.

**Preview** shows the printed pages, starting with form A for a batch. Use **−** and **+** to zoom from 50% to 250%, or click the percentage to fit the page. **Generate exam → Generate and download** produces a PDF, a ZIP of PNG pages or a ZIP of the selected documents. To reprint a form, open the original bank, select **Replay a manifest** under **Question selection**, then choose that form’s manifest from the ZIP.

For a blank paper, use an empty bank with **All questions**. If assembly fails, the preview shows a blank form and the reason. Correct the input to download the exam.

## Import and export

**Import** reads a full project or a single configuration. Choose the file type even if its name lacks a type marker. **Export** uses the exam title and these suffixes.

| File type | Default filename |
| --- | --- |
| Full project | `<title>.project.json` |
| Exam details | `<title>.meta.json` |
| Question bank | `<title>.questions.jsonl` |
| Style | `<title>.style.json` |
| Selection blueprint | `<title>.blueprint.json` |
| Output settings | `<title>.settings.json` |

A full project contains the metadata, questions, stylesheet, blueprint, output settings and Base64-encoded images.

## Projects and style templates

Choose **Save** and sign in or create an account. Open a saved draft from **My projects**. If two tabs save the same revision, export your current draft before reopening the project.

To reuse a stylesheet, open **Style → My style templates**, enter a name and choose **Save current style**. In another project, select the template and choose **Apply**. Each project gets a copy. Updating or deleting a template affects the account’s template list. [Account storage](deployment.md)
