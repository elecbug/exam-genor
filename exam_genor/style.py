"""Load a partial JSON stylesheet over the built-in A4 layout."""

import re
import sys

from .bank import CHOICE_LAYOUTS, ExamError, read_json_object


DEFAULT_STYLE = {
    "layout": {"columns": 2, "choice_layout": "vertical", "candidate_fields_position": "top"},
    "figures": {"width_percent": 100},
    "margins_mm": {"top": 17, "right": 17, "bottom": 19, "left": 17},
    "spacing_mm": {"columns": 10, "questions": 6, "choices": 1.2, "answer_lines": 7},
    "alignment": {"title": "left", "prompt": "left", "passage": "left", "choices": "left"},
    "font_size_pt": {"title": 26, "body": 10},
    "show": {
        "title": True, "organization": True, "subject": True, "date": True,
        "duration_minutes": True, "instructions": True, "question_count": True,
        "candidate_fields": True, "page_numbers": True, "points": True, "answer_lines": True,
        "column_divider": False,
    },
    "colors": {
        "text": "#192c32", "accent": "#245850", "muted": "#4f6265",
        "rule": "#afbfbe", "instruction_background": "#f0f5f3",
    },
}


def _validate_value(group, key, value, location):
    if group == "layout" and key == "candidate_fields_position":
        if value not in ("top", "bottom"):
            raise ExamError(f"{location} must be 'top' or 'bottom'")
    elif group == "layout" and key == "choice_layout":
        if value not in CHOICE_LAYOUTS:
            raise ExamError(f"{location} must be one of {', '.join(CHOICE_LAYOUTS)}")
    elif group == "layout":
        if type(value) is not int or value not in (1, 2):
            raise ExamError(f"{location} must be the integer 1 or 2")
    elif group == "figures":
        if type(value) not in (int, float) or not 0 < value <= 100:
            raise ExamError(f"{location} must be greater than zero and at most 100")
    elif group == "show":
        if type(value) is not bool:
            raise ExamError(f"{location} must be true or false")
    elif group == "alignment":
        allowed = ("left", "center", "right")
        if key != "title":
            allowed += ("justify",)
        if value not in allowed:
            raise ExamError(f"{location} must be one of {', '.join(allowed)}")
    elif group == "colors":
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ExamError(f"{location} must be a hex color in #RRGGBB format")
    else:
        if type(value) not in (int, float) or not 0 <= value <= sys.float_info.max:
            raise ExamError(f"{location} must be a finite nonnegative number")
        if group == "font_size_pt" and value == 0:
            raise ExamError(f"{location} must be greater than zero")


def read_style(path=None):
    return resolve_style(read_json_object(path) if path is not None else {}, path)


def resolve_style(overrides, source="style"):
    """Validate a partial stylesheet and merge it with the print defaults."""
    if not isinstance(overrides, dict):
        raise ExamError(f"{source}: expected a JSON object")
    style = {group: settings.copy() for group, settings in DEFAULT_STYLE.items()}
    for group, settings in overrides.items():
        if group not in style:
            raise ExamError(f"{source}: unknown style group {group!r}")
        if not isinstance(settings, dict):
            raise ExamError(f"{source}: {group} must be a JSON object")
        for key, value in settings.items():
            location = f"{source}: {group}.{key}"
            if key not in style[group]:
                raise ExamError(f"{location} is an unknown style setting")
            _validate_value(group, key, value, location)
            style[group][key] = value

    margins = style["margins_mm"]
    gutter = style["spacing_mm"]["columns"] if style["layout"]["columns"] == 2 else 0
    if margins["left"] + margins["right"] + gutter >= 210:
        raise ExamError(f"{source}: horizontal margins and active gutters must total less than 210 mm")
    if margins["top"] + margins["bottom"] >= 297:
        raise ExamError(f"{source}: top and bottom margins must total less than 297 mm")
    return style
