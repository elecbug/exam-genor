"""Create printable exam papers from a JSON metadata file and a JSONL bank."""

import json
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory

import typst

from .bank import ExamError, read_bank, read_metadata, select_questions

__all__ = ["ExamError", "generate_exam"]


def generate_exam(
    metadata_path, bank_path, output, *, format="pdf", question_range=None,
    random_count=None, seed=None, dpi=180,
) -> list[Path]:
    """Write one PDF file or a directory of page PNGs. Return the written paths."""
    destination = Path(output)
    if format not in ("pdf", "png"):
        raise ExamError("format must be 'pdf' or 'png'")
    if type(dpi) is not int or dpi <= 0:
        raise ExamError("dpi must be a positive integer")
    if destination.resolve() in (Path(metadata_path).resolve(), Path(bank_path).resolve()):
        raise ExamError("the output path is also an input file")
    if format == "png" and destination.exists():
        if not destination.is_dir() or any(destination.iterdir()):
            raise ExamError(f"{destination}: choose a new or empty directory for PNG pages")
    if format == "pdf" and destination.is_dir():
        raise ExamError(f"{destination}: PDF output requires a file path")

    meta = read_metadata(metadata_path)
    selected = select_questions(
        read_bank(bank_path), question_range=question_range, random_count=random_count, seed=seed,
    )
    payload = json.dumps({"meta": meta, "questions": selected}, ensure_ascii=False)
    try:
        rendered = typst.compile(
            files(__package__).joinpath("paper.typ").read_bytes(),
            sys_inputs={"exam": payload}, format=format, ppi=dpi,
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
