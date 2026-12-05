"""Create printable exam papers from a JSON metadata file and a JSONL bank."""

import json
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory

import typst

from .bank import ExamError, read_bank, read_metadata, select_questions
from .style import read_style

__all__ = ["ExamError", "generate_exam"]


def _figure_root(directory, questions, destination):
    root = Path(directory).resolve() if directory is not None else None
    if root is not None and not root.is_dir():
        raise ExamError(f"{directory}: expected a figures directory")
    for number, question in enumerate(questions, 1):
        for figure in question["figures"]:
            name = figure["file"]
            if root is None:
                raise ExamError(f"question {number} uses {name!r}: supply --figures or figures_dir")
            path = (root / name).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ExamError(f"question {number}: figure {name!r} is not a file inside {root}")
            if path == destination:
                raise ExamError(f"{destination}: the output path is also an input figure")
    return root


def generate_exam(
    metadata_path, bank_path, output, *, format="pdf", question_range=None,
    random_count=None, seed=None, dpi=180, style_path=None, figures_dir=None,
) -> list[Path]:
    """Write a PDF or page PNGs using optional stylesheet and figure assets."""
    destination = Path(output)
    if format not in ("pdf", "png"):
        raise ExamError("format must be 'pdf' or 'png'")
    if type(dpi) is not int or dpi <= 0:
        raise ExamError("dpi must be a positive integer")
    inputs = (metadata_path, bank_path, style_path, figures_dir)
    if destination.resolve() in {Path(path).resolve() for path in inputs if path is not None}:
        raise ExamError("the output path is also an input file")
    if format == "png" and destination.exists():
        if not destination.is_dir() or any(destination.iterdir()):
            raise ExamError(f"{destination}: choose a new or empty directory for PNG pages")
    if format == "pdf" and destination.is_dir():
        raise ExamError(f"{destination}: PDF output requires a file path")

    meta = read_metadata(metadata_path)
    style = read_style(style_path)
    selected = select_questions(
        read_bank(bank_path), question_range=question_range, random_count=random_count, seed=seed,
    )
    root = _figure_root(figures_dir, selected, destination.resolve())
    payload = json.dumps({"meta": meta, "questions": selected, "style": style}, ensure_ascii=False)
    try:
        rendered = typst.compile(
            files(__package__).joinpath("paper.typ").read_bytes(),
            root=root, sys_inputs={"exam": payload}, format=format, ppi=dpi,
        )
    except typst.TypstError as exc:
        raise ExamError(f"could not typeset the exam: {exc}") from exc

    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        if format == "pdf":
            staged = Path(temp) / "paper.pdf"
            staged.write_bytes(rendered)
            staged.replace(destination)
            return [destination]
        pages = [rendered] if isinstance(rendered, bytes) else rendered
        staged = Path(temp) / "pages"
        staged.mkdir()
        paths = []
        for number, page in enumerate(pages, 1):
            name = f"page-{number:03d}.png"
            (staged / name).write_bytes(page)
            paths.append(destination / name)
        if destination.is_dir():
            destination.rmdir()  # Windows requires the destination to be absent.
        staged.replace(destination)
        return paths
