"""Create printable exam papers from a JSON metadata file and a JSONL bank."""

import json
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory

import typst

from .assembly import assemble
from .bank import ExamError, read_bank, read_metadata
from .style import read_style

__all__ = ["ExamError", "check_exam", "generate_exam"]


def _figure_root(directory, questions, destination):
    root = Path(directory).resolve() if directory is not None else None
    if root is not None and not root.is_dir():
        raise ExamError(f"{directory}: expected a figures directory")
    for number, question in enumerate(questions, 1):
        blocks = [*question.get("shared_blocks", []), *question["blocks"]]
        for figure in [*question["figures"], *(b["figure"] for b in blocks if b["type"] == "image")]:
            name = figure["file"]
            if root is None:
                raise ExamError(f"question {number} uses {name!r}: supply --figures or figures_dir")
            path = (root / name).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ExamError(f"question {number}: figure {name!r} is not a file inside {root}")
            if path == destination:
                raise ExamError(f"{destination}: the output path is also an input figure")
    return root


def _prepare(metadata_path, bank_path, style_path, figures_dir, destination, selection, *, question_body=True):
    meta = read_metadata(metadata_path)
    style = read_style(style_path)
    questions, report = assemble(read_bank(bank_path), meta.pop("passages"), **selection)
    exam = {"meta": meta, "style": style, "questions": questions}
    if not question_body:
        return exam, report, None
    root = _figure_root(figures_dir, questions, destination)
    equations = {}
    for q in questions:
        for block in [*q["blocks"], *q.get("shared_blocks", [])]:
            if block["type"] == "math":
                from ziamath import Latex
                latex = block["latex"]
                if latex not in equations:
                    try:
                        equations[latex] = Latex(latex, size=style["font_size_pt"]["body"] * 4 / 3).svg()
                    except Exception as exc:
                        raise ExamError(f"bank position {q['position']}: invalid math {latex!r}: {exc}") from exc
                block["svg"] = equations[latex]
    return exam, report, root


def check_exam(metadata_path, bank_path, *, style_path=None, figures_dir=None, **selection):
    """Validate the selection and return its counts, score and final numbering."""
    _, report, _ = _prepare(metadata_path, bank_path, style_path, figures_dir, None, selection)
    return report


def _write_document(exam, document, target, root, format, dpi):
    questions = exam["questions"]
    if document != "answer-key":
        private = {"answer", "explanation", "rubric"}
        questions = [{k: v for k, v in q.items() if k not in private} for q in questions]
    payload = json.dumps({**exam, "document": document, "questions": questions}, ensure_ascii=False)
    try:
        rendered = typst.compile(files(__package__).joinpath("paper.typ").read_bytes(),
                                 root=root, sys_inputs={"exam": payload}, format=format, ppi=dpi)
    except typst.TypstError as exc:
        raise ExamError(f"could not typeset the {document}: {exc}") from exc
    if format == "pdf":
        target.write_bytes(rendered)
        return [target]
    target.mkdir()
    paths = []
    for number, page in enumerate([rendered] if isinstance(rendered, bytes) else rendered, 1):
        path = target / f"page-{number:03d}.png"
        path.write_bytes(page)
        paths.append(path)
    return paths


def generate_exam(
    metadata_path, bank_path, output, *, format="pdf", question_range=None,
    random_count=None, seed=None, dpi=180, style_path=None, figures_dir=None,
    document="exam", blueprint_path=None, total_points=None,
) -> list[Path]:
    """Write a paper, key, answer sheet or matched bundle. Return the published paths."""
    destination = Path(output)
    if format not in ("pdf", "png"):
        raise ExamError("format must be 'pdf' or 'png'")
    if type(dpi) is not int or dpi <= 0:
        raise ExamError("dpi must be a positive integer")
    documents = ("exam", "answer-key", "answer-sheet")
    if document not in (*documents, "bundle"):
        raise ExamError("document must be exam, answer-key, answer-sheet or bundle")
    inputs = (metadata_path, bank_path, style_path, figures_dir, blueprint_path)
    if destination.resolve() in {Path(path).resolve() for path in inputs if path is not None}:
        raise ExamError("the output path is also an input file")
    directory = format == "png" or document == "bundle"
    if directory and destination.exists():
        if not destination.is_dir() or any(destination.iterdir()):
            raise ExamError(f"{destination}: choose a new or empty directory for output")
    if not directory and destination.is_dir():
        raise ExamError(f"{destination}: PDF output requires a file path")

    exam, _, root = _prepare(
        metadata_path, bank_path, style_path, figures_dir, destination.resolve(),
        dict(question_range=question_range, random_count=random_count, seed=seed,
             blueprint_path=blueprint_path, total_points=total_points),
        question_body=document in ("exam", "bundle"),
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        staged = Path(temp) / "export"
        if document == "bundle":
            staged.mkdir()
            paths = []
            for kind in documents:
                target = staged / (f"{kind}.pdf" if format == "pdf" else kind)
                paths.extend(_write_document(exam, kind, target, root, format, dpi))
        else:
            paths = _write_document(exam, document, staged, root, format, dpi)
        if directory and destination.is_dir():
            destination.rmdir()  # Windows requires the destination to be absent.
        staged.replace(destination)
        return [destination / path.relative_to(staged) for path in paths]
