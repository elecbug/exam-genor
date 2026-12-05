"""Translate portable editor projects into isolated CLI invocations."""

import base64
import binascii
import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory

from flask import abort, jsonify, send_file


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
    if not isinstance(data["metadata"].get("title", ""), str):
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


def run_project(payload, action):
    data = project_data(payload.get("project"))
    settings = data["settings"]
    mode = settings.get("mode", "all")
    document = settings.get("document", "exam")
    fmt = settings.get("format", "pdf")
    if mode not in ("all", "range", "random", "blueprint") or document not in (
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
        if mode in ("random", "blueprint"):
            seed = numeric(settings, "seed", -(2**53 - 1), 2**53 - 1)
            cmd.extend(["--seed", str(seed if seed is not None else 17)])
        total = numeric(settings, "total_points", 0, 2**31 - 1)
        if total is not None:
            cmd.extend(["--total-points", str(total)])
        if action == "check":
            cmd.append("--check")
        else:
            cmd.extend(["--document", document, "--format", fmt, "--dpi", str(dpi), "-o", "result"])
        try:
            env = {**os.environ, "RAYON_NUM_THREADS": "2",
                   "PYTHONPATH": str(Path(__file__).resolve().parents[2])}
            process = subprocess.run(cmd, cwd=root, capture_output=True, timeout=50, env=env)
        except subprocess.TimeoutExpired:
            abort(422, "생성 시간이 초과되었습니다. 문항 수나 해상도를 줄여 주세요.")
        if process.returncode:
            message = process.stderr.decode(errors="replace").strip()
            abort(422, message[-1500:] or "문서 생성 한도를 초과했습니다.")
        if action == "check":
            return jsonify(json.loads(process.stdout))
        result = root / "result"
        paths = sorted(result.rglob("*")) if result.is_dir() else [result]
        files = [p for p in paths if p.is_file()]
        if sum(p.stat().st_size for p in files) > 64 * 1024**2:
            abort(422, "출력 용량을 초과했습니다. 해상도를 줄여 주세요.")
        if action == "preview":
            return jsonify(pages=[base64.b64encode(p.read_bytes()).decode("ascii") for p in files])
        if result.is_file():
            return send_file(io.BytesIO(result.read_bytes()), mimetype="application/pdf",
                             as_attachment=True, download_name=f"{document}.pdf")
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                archive.write(path, path.relative_to(result))
        buffer.seek(0)
        return send_file(buffer, mimetype="application/zip", as_attachment=True, download_name=f"{document}.zip")
