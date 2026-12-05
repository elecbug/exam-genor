"""Read an exam and select questions by their one-based bank positions."""

import json
import random
import re
import sys
from pathlib import Path, PureWindowsPath


class ExamError(ValueError):
    """An input or output that the exam generator cannot use."""


def _object(source, location):
    try:
        record = json.loads(source)
    except ValueError as exc:
        raise ExamError(f"{location}: invalid JSON ({exc})") from exc
    if not isinstance(record, dict):
        raise ExamError(f"{location}: expected a JSON object")
    return record


def read_json_object(path):
    return _object(Path(path).read_text(encoding="utf-8-sig"), path)


def _text(record, key, *, required=False):
    value = record.get(key, "")
    if not isinstance(value, str):
        raise ExamError(f"{key} must be a string")
    if required and not value.strip():
        raise ExamError(f"{key} must be a nonempty string")
    return value.strip()


def _integer(value, key, minimum):
    if type(value) is not int or value < minimum:
        raise ExamError(f"{key} must be an integer of at least {minimum}")
    return value


def _string_list(record, key):
    values = record.get(key, [])
    if not isinstance(values, list) or not all(
        isinstance(value, str) and value.strip() for value in values
    ):
        raise ExamError(f"{key} must be an array of nonempty strings")
    return [value.strip() for value in values]


def _figures(record):
    entries = record.get("figures", [])
    if not isinstance(entries, list):
        raise ExamError("figures must be an array")
    figures = []
    for index, entry in enumerate(entries):
        field = f"figures[{index}]"
        if isinstance(entry, str):
            entry = {"file": entry}
        if not isinstance(entry, dict) or entry.keys() - {"file", "width_percent", "width_mm"}:
            raise ExamError(f"{field} must be a filename or an object with file and optional width")
        name = entry.get("file")
        if (not isinstance(name, str) or not name.strip() or name in (".", "..")
                or "\x00" in name or PureWindowsPath(name).name != name):
            raise ExamError(f"{field}.file must be a filename inside the figures directory")
        figure = {"file": name}
        if "width_percent" in entry and "width_mm" in entry:
            raise ExamError(f"{field}: choose width_percent or width_mm")
        for key in ("width_percent", "width_mm"):
            if key in entry:
                width = entry[key]
                limit = 100 if key == "width_percent" else sys.float_info.max
                if type(width) not in (int, float) or not 0 < width <= limit:
                    raise ExamError(f"{field}.{key} must be positive and finite"
                                    + (" and at most 100" if key == "width_percent" else ""))
                figure[key] = width
        figures.append(figure)
    return figures


def read_metadata(path):
    record = read_json_object(path)
    try:
        meta = {"title": _text(record, "title", required=True)}
        for key in ("organization", "subject", "date", "instructions"):
            meta[key] = _text(record, key)
        meta["candidate_fields"] = _string_list(record, "candidate_fields")
        meta["language"] = record.get("language", "ko")
        if meta["language"] not in ("en", "ko"):
            raise ExamError("language must be 'en' or 'ko'")
        meta["duration_minutes"] = None
        if "duration_minutes" in record:
            meta["duration_minutes"] = _integer(record["duration_minutes"], "duration_minutes", 1)
        return meta
    except ExamError as exc:
        raise ExamError(f"{path}: {exc}") from exc


def read_bank(path):
    questions = []
    with Path(path).open(encoding="utf-8-sig") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            location = f"{path}:{line_no}"
            record = _object(line, location)
            try:
                choices = _string_list(record, "choices")
                points = None
                if "points" in record:
                    points = _integer(record["points"], "points", 0)
                questions.append({
                    "prompt": _text(record, "prompt", required=True),
                    "passage": _text(record, "passage"),
                    "figures": _figures(record),
                    "choices": choices,
                    "points": points,
                    "answer_lines": _integer(record.get("answer_lines", 0), "answer_lines", 0),
                })
            except ExamError as exc:
                raise ExamError(f"{location}: {exc}") from exc
    if not questions:
        raise ExamError(f"{path}: question bank is empty")
    return questions


def select_questions(questions, *, question_range=None, random_count=None, seed=None):
    if question_range is not None and random_count is not None:
        raise ExamError("choose either a range or a random sample")
    if seed is not None and random_count is None:
        raise ExamError("a seed requires random selection")
    size = len(questions)
    if random_count is not None:
        _integer(random_count, "random count", 1)
        if random_count > size:
            raise ExamError(f"random count exceeds the {size} questions in the bank")
        return random.Random(seed).sample(questions, random_count)
    if question_range is None:
        return questions
    positions = set()
    for part in question_range.split(","):
        match = re.fullmatch(r"\s*([0-9]+)(?:\s*-\s*([0-9]+))?\s*", part)
        if not match:
            raise ExamError(f"invalid range {part!r}; use positions such as 1-3,5")
        first = int(match[1])
        last = int(match[2] or match[1])
        if not 1 <= first <= last <= size:
            raise ExamError(f"range {part.strip()!r} must be ascending and within 1-{size}")
        positions.update(range(first, last + 1))
    return [questions[position - 1] for position in sorted(positions)]
