"""Localize the editor chrome and API feedback independently of exam metadata."""

import json
from pathlib import Path

from flask import request


KOREAN = json.loads((Path(__file__).parent / "static" / "ko.json").read_text(encoding="utf-8"))


def ui_language():
    value = request.headers.get("X-Exam-Language", request.cookies.get("exam_ui_language"))
    return "en" if value == "en" else "ko"


def t(key_text, **values):
    template = KOREAN[key_text] if ui_language() == "ko" else key_text
    return template.format(**values)
