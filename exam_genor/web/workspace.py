"""Translate portable editor projects into isolated CLI invocations."""

import base64
import binascii
import io
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory

from flask import abort, jsonify, send_file
from werkzeug.exceptions import BadRequest, UnprocessableEntity

from ..bank import ExamError
from ..style import resolve_style


class RenderInputError(UnprocessableEntity):
    """A content error for which the editor can still offer a printable form."""


def render_message(stderr):
    detail = next((line.removeprefix("worker.py: ") for line in stderr.splitlines()
                   if line.startswith("worker.py: ")), "")
    if not detail:
        return "문항과 출력 설정을 확인하세요."
    if " is not a file inside " in detail:
        return "문항에 지정한 이미지 파일을 확인하세요."
    if detail.startswith(("range ", "invalid range ")):
        return "출제 범위에 문제은행에 있는 문항 번호를 입력하세요."
    if detail.startswith("random count exceeds"):
        return "무작위 출제 수가 문제은행의 문항 수보다 큽니다."
    if detail.startswith("expected ") and "points" in detail:
        return "출제 설정의 문항 수와 예상 총점을 확인하세요."
    if detail.startswith("manifest "):
        return "순서 파일과 원본 문제은행이 일치하는지 확인하세요."
    if detail.startswith("no selection satisfies"):
        return "문항 수와 목표 총점을 함께 만족하는 조합이 없습니다."
    if detail.startswith(("quota ", "quotas ")):
        return "출제 조건에 맞는 문항이 있는지 조건과 개수를 확인하세요."
    question = re.match(r"exam\.questions\.jsonl:(\d+): (.*)", detail)
    if question:
        field = question[2].split(" ", 1)[0].rstrip(":")
        part = re.match(r"subquestions\[(\d+)\]: (.*)", question[2])
        if part:
            return f"{question[1]}번 문항 · {int(part[1]) + 1}번째 소문항의 {part[2].split(' ', 1)[0]} 값을 확인하세요."
        if field.startswith("choices["):
            return f"{question[1]}번 문항 · 선택지의 내용과 ID를 확인하세요."
        if question[2].startswith("points must equal"):
            return f"{question[1]}번 문항 · 문항 배점과 소문항 배점의 합이 일치해야 합니다."
        messages = {"prompt": "문제 내용을 입력하세요.", "choices": "선택지에 내용을 입력하세요.",
                    "answer": "정답이 문항 형식과 선택지 번호에 맞는지 확인하세요."}
        block = re.match(r"blocks\[(\d+)\]", field)
        message = (f"{int(block[1]) + 1}번째 본문 블록을 확인하세요." if block else
                   messages.get(field, f"입력값을 확인하세요 ({field})."))
        return f"{question[1]}번 문항 · {message}"
    if detail.startswith("exam.meta.json:"):
        return "시험 정보의 입력값을 확인하세요 (" + detail.split(": ", 1)[1].split(" ", 1)[0] + ")."
    if detail.startswith("exam.style.json:"):
        return "스타일의 항목과 여백, 글자 크기 설정을 확인하세요."
    if detail.startswith("exam.blueprint.json:"):
        return "출제 조건표의 항목과 예상 총점을 확인하세요."
    if "invalid math" in detail:
        return "수식의 LaTeX 표기를 확인하세요."
    if "passage_id" in detail:
        return "문항에서 지정한 공통 지문 ID를 확인하세요."
    return "문항과 출력 설정을 확인하세요."


def project_data(data):
    if not isinstance(data, dict) or data.get("version") != 1:
        abort(400, "지원하는 프로젝트 형식(version 1)이 필요합니다.")
    try:
        json.dumps(data, allow_nan=False)
    except (ValueError, RecursionError):
        abort(400, "올바른 JSON 값으로 작성하세요.")
    for key in ("metadata", "style", "settings", "blueprint", "figures"):
        if not isinstance(data.get(key), dict):
            abort(400, f"{key} 항목은 JSON 객체여야 합니다.")
    bank = data.get("questions")
    if not isinstance(bank, list) or len(bank) > 500 or not all(isinstance(q, dict) for q in bank):
        abort(400, "문제은행은 최대 500개 문항의 배열이어야 합니다.")
    if data["metadata"].get("title") is not None and not isinstance(data["metadata"]["title"], str):
        abort(400, "시험지 제목은 문자열이어야 합니다.")
    if len(data["figures"]) > 100:
        abort(400, "이미지는 프로젝트당 100개까지 사용할 수 있습니다.")
    for name, encoded in data["figures"].items():
        if (not name.strip() or len(name.encode()) > 255 or name in (".", "..") or "\0" in name
                or PureWindowsPath(name).name != name or not isinstance(encoded, str)):
            abort(400, "이미지 파일명 또는 데이터가 올바르지 않습니다.")
        try:
            base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error):
            abort(400, f"{name}: 올바른 Base64 이미지가 아닙니다.")
    return data


def numeric(settings, key, minimum, maximum, required=False):
    value = settings.get(key)
    if value is None and not required:
        return None
    if type(value) is not int or not minimum <= value <= maximum:
        abort(400, f"{key}: {minimum}~{maximum} 사이의 정수가 필요합니다.")
    return value


def blank_header(meta):
    header = {key: meta[key] for key in ("title", "subject", "organization", "date", "instructions")
              if isinstance(meta.get(key), str)}
    if meta.get("language") in ("ko", "en"):
        header["language"] = meta["language"]
    if type(meta.get("duration_minutes")) is int and meta["duration_minutes"] > 0:
        header["duration_minutes"] = meta["duration_minutes"]
    fields = meta.get("candidate_fields")
    if isinstance(fields, list):
        header["candidate_fields"] = [label for label in fields if isinstance(label, str) and label.strip()]
    return header


def run_project(payload, action):
    data = project_data(payload.get("project"))
    deadline = time.monotonic() + 50
    try:
        return _render(data, action, deadline)
    except (RenderInputError, BadRequest) as error:
        if action != "preview" or payload.get("allow_blank") is not True:
            raise
        reason = error.description

    settings = data["settings"]
    # Keep the requested artifact type when bypassing question selection.
    blank_settings = {}
    if settings.get("document") in ("exam", "answer-key", "answer-sheet", "bundle"):
        blank_settings["document"] = settings["document"]
    if settings.get("format") in ("pdf", "png"):
        blank_settings["format"] = settings["format"]
    if type(settings.get("dpi")) is int and 36 <= settings["dpi"] <= 300:
        blank_settings["dpi"] = settings["dpi"]
    blank = {**data, "questions": [], "blueprint": {}, "figures": {}, "settings": blank_settings,
             "metadata": blank_header(data["metadata"])}
    try:
        resolve_style(blank["style"])
    except ExamError:
        blank["style"] = {}
    try:
        return _render(blank, action, deadline, warning=reason)
    except RenderInputError:
        # An invalid header (for example an unfinished formula) can also prevent typesetting.
        return _render({**blank, "metadata": {}, "style": {}}, action, deadline, warning=reason)


def _render(data, action, deadline, warning=None):
    settings = data["settings"]
    mode = settings.get("mode", "all")
    document = settings.get("document", "exam")
    fmt = settings.get("format", "pdf")
    if mode not in ("all", "range", "random", "blueprint", "manifest") or document not in (
        "exam", "answer-key", "answer-sheet", "bundle"
    ) or fmt not in ("pdf", "png"):
        abort(400, "출제 또는 출력 형식을 확인하세요.")
    dpi = numeric(settings, "dpi", 36, 300) or 180
    if action == "preview":
        fmt, dpi = "png", 150
        if document == "bundle":
            document = "exam"
    with TemporaryDirectory(prefix="exam-web-") as tmp:
        root = Path(tmp)
        for key, suffix in (("metadata", "meta"), ("style", "style"), ("blueprint", "blueprint")):
            (root / f"exam.{suffix}.json").write_text(json.dumps(data[key], ensure_ascii=False), encoding="utf-8")
        (root / "exam.questions.jsonl").write_text(
            "\n".join(json.dumps(q, ensure_ascii=False) for q in data["questions"]), encoding="utf-8")
        assets = root / "figures"
        assets.mkdir()
        for name, encoded in data["figures"].items():
            (assets / name).write_bytes(base64.b64decode(encoded))
        cmd = [sys.executable, "-m", "exam_genor.web.worker", "exam.meta.json", "exam.questions.jsonl",
               "--style", "exam.style.json", "--figures", "figures"]
        if mode == "range":
            if not isinstance(settings.get("range"), str):
                abort(400, "문항 범위를 입력하세요.")
            cmd.extend(["--range", settings["range"]])
        if mode == "blueprint":
            cmd.extend(["--blueprint", "exam.blueprint.json"])
        if mode == "random":
            cmd.extend(["--random", str(numeric(settings, "count", 1, 500, True))])
        if mode == "manifest":
            if not isinstance(settings.get("manifest"), dict):
                abort(400, "재출력할 유형의 순서 파일을 선택하세요.")
            (root / "form.manifest.json").write_text(json.dumps(settings["manifest"]), encoding="utf-8")
            cmd.extend(["--manifest", "form.manifest.json"])
        forms = numeric(settings, "forms", 1, 26) if mode != "manifest" else None
        if forms and action != "check":
            cmd.extend(["--forms", str(1 if action == "preview" else forms)])
            for key, option in (("shuffle_choices", "--keep-choice-order"), ("shuffle_questions", "--keep-question-order")):
                if settings.get(key, True) is False:
                    cmd.append(option)
        if mode in ("random", "blueprint") or (forms and action != "check"):
            seed = numeric(settings, "seed", -(2**53 - 1), 2**53 - 1)
            cmd.extend(["--seed", str(seed if seed is not None else 17)])
        total = numeric(settings, "total_points", 0, 2**31 - 1) if mode != "manifest" else None
        if total is not None:
            cmd.extend(["--total-points", str(total)])
        if action == "check":
            cmd.append("--check")
        else:
            cmd.extend(["--document", document, "--format", fmt, "--dpi", str(dpi), "-o", "result"])
        try:
            env = {**os.environ, "RAYON_NUM_THREADS": "2",
                   "PYTHONPATH": str(Path(__file__).resolve().parents[2])}
            process = subprocess.run(cmd, cwd=root, capture_output=True,
                                     timeout=max(0, deadline - time.monotonic()), env=env)
        except subprocess.TimeoutExpired:
            abort(422, "생성 시간이 초과되었습니다. 문항 수나 해상도를 줄여 주세요.")
        if process.returncode == 2:
            raise RenderInputError(render_message(process.stderr.decode(errors="replace")))
        if process.returncode:
            abort(422, "문서를 생성할 수 없습니다. 문항 수나 해상도를 줄여 주세요.")
        if action == "check":
            return jsonify(json.loads(process.stdout))
        result = root / "result"
        paths = sorted(result.rglob("*")) if result.is_dir() else [result]
        files = [p for p in paths if p.is_file()]
        if sum(p.stat().st_size for p in files) > 64 * 1024**2:
            abort(422, "출력 용량을 초과했습니다. 해상도를 줄여 주세요.")
        if action == "preview":
            return jsonify(pages=[base64.b64encode(p.read_bytes()).decode("ascii") for p in files if p.suffix == ".png"], warning=warning)
        name = document
        if result.is_file():
            response = send_file(io.BytesIO(result.read_bytes()), mimetype="application/pdf",
                                 as_attachment=True, download_name=f"{name}.pdf")
        else:
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
                for path in files:
                    archive.write(path, path.relative_to(result))
            buffer.seek(0)
            response = send_file(buffer, mimetype="application/zip", as_attachment=True, download_name=f"{name}.zip")
        return response
