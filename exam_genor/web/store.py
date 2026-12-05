"""Account sessions and versioned, owner-scoped exam drafts."""

import hashlib
import json
import re
import secrets
import sqlite3
import time
from pathlib import Path

from flask import Blueprint, abort, current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from ..bank import ExamError
from ..style import resolve_style
from .workspace import project_data


api = Blueprint("account", __name__, url_prefix="/api")
COOKIE = "exam_session"
LIFETIME = 7 * 86400


def db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


def init_db(app):
    path = Path(app.config["DATABASE"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with app.app_context():
        db().executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY, username TEXT NOT NULL, login TEXT NOT NULL UNIQUE, hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), expires INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id), title TEXT NOT NULL,
                body TEXT NOT NULL, revision INTEGER NOT NULL, updated INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS by_owner ON projects(owner, updated DESC);
            CREATE TABLE IF NOT EXISTS style_templates (
                id TEXT PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id),
                name TEXT NOT NULL COLLATE NOCASE, style TEXT NOT NULL, revision INTEGER NOT NULL,
                UNIQUE(owner, name)
            );
            CREATE TABLE IF NOT EXISTS attempts (address TEXT PRIMARY KEY, count INTEGER NOT NULL, until INTEGER NOT NULL);
        """)


def close_db(_error):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def user(required=True):
    row = db().execute(
        "SELECT u.id,u.username FROM users u JOIN sessions s ON u.id=s.user_id WHERE s.token=? AND s.expires>?",
        (digest(request.cookies.get(COOKIE, "")), time.time()),
    ).fetchone()
    if row is None and required:
        abort(401, "로그인이 필요합니다.")
    return row


@api.get("/session")
def session_info():
    account = user(False)
    return jsonify(user=account["username"] if account else None)


@api.post("/auth/<action>")
def auth(action):
    con = db()
    token = digest(request.cookies.get(COOKIE, ""))
    if action == "logout":
        with con:
            con.execute("DELETE FROM sessions WHERE token=?", (token,))
        response = jsonify(user=None)
        response.delete_cookie(COOKIE, path="/")
        return response
    if action not in ("login", "register"):
        abort(404)
    body = request.get_json()
    username, password = body.get("username"), body.get("password")
    if not isinstance(username, str) or not isinstance(password, str) or len(password) > 256:
        abort(400, "아이디와 비밀번호를 확인하세요.")
    username = username.strip()
    login = username.casefold()
    now = int(time.time())
    address = request.remote_addr or "local"
    with con:
        con.execute("DELETE FROM attempts WHERE until<=?", (now,))
        con.execute("INSERT INTO attempts VALUES(?,1,?) ON CONFLICT(address) DO UPDATE SET count=count+1",
                    (address, now + 300))
        attempts = con.execute("SELECT count FROM attempts WHERE address=?", (address,)).fetchone()[0]
    if attempts > 24:
        abort(429, "잠시 후 다시 시도하세요.")
    if action == "register":
        if not re.fullmatch(r"[\w.@+-]{2,60}", username) or len(password) < 8:
            abort(400, "아이디는 2~60자의 문자·숫자, 비밀번호는 8자 이상으로 입력하세요.")
        try:
            with con:
                account_id = con.execute("INSERT INTO users(username,login,hash) VALUES(?,?,?)",
                                         (username, login, generate_password_hash(password))).lastrowid
        except sqlite3.IntegrityError:
            abort(409, "사용할 수 없는 아이디입니다.")
    else:
        row = con.execute("SELECT * FROM users WHERE login=?", (login,)).fetchone()
        valid = check_password_hash(row["hash"] if row else current_app.config["DUMMY_HASH"], password)
        if not row or not valid:
            abort(401, "아이디 또는 비밀번호를 확인하세요.")
        account_id, username = row["id"], row["username"]
    secret = secrets.token_urlsafe(32)
    with con:
        con.execute("DELETE FROM sessions WHERE expires<=? OR token=?", (now, token))
        con.execute("INSERT INTO sessions VALUES(?,?,?)", (digest(secret), account_id, now + LIFETIME))
        con.execute("DELETE FROM attempts WHERE address=?", (address,))
    response = jsonify(user=username)
    response.set_cookie(COOKIE, secret, max_age=LIFETIME, httponly=True, samesite="Lax",
                        secure=current_app.config["COOKIE_SECURE"], path="/")
    return response


@api.get("/projects")
def list_projects():
    owner = user()["id"]
    rows = db().execute("SELECT id,title,revision,updated FROM projects WHERE owner=? ORDER BY updated DESC,id",
                        (owner,))
    return jsonify(projects=[dict(row) for row in rows])


@api.route("/projects", methods=["POST"])
@api.route("/projects/<project_id>", methods=["GET", "PUT", "DELETE"])
def project(project_id=None):
    owner = user()["id"]
    con = db()
    if request.method == "GET":
        row = con.execute("SELECT body,revision FROM projects WHERE id=? AND owner=?", (project_id, owner)).fetchone()
        if not row:
            abort(404, "프로젝트를 찾을 수 없습니다.")
        return jsonify(id=project_id, revision=row["revision"], project=json.loads(row["body"]))

    payload = request.get_json()
    if request.method != "DELETE":
        data = project_data(payload.get("project"))
        body = json.dumps(data, ensure_ascii=False, allow_nan=False)
        title = (data["metadata"].get("title") or "").strip() or "제목 없는 시험지"
    with con:
        if project_id is None:
            project_id = secrets.token_hex(12)
            con.execute("INSERT INTO projects VALUES(?,?,?,?,1,?)", (project_id, owner, title, body, time.time_ns()//1_000_000))
            return jsonify(id=project_id, revision=1), 201
        revision = payload.get("revision")
        if type(revision) is not int:
            abort(400, "저장 버전이 필요합니다.")
        if request.method == "DELETE":
            changed = con.execute("DELETE FROM projects WHERE id=? AND owner=? AND revision=?",
                                  (project_id, owner, revision))
        else:
            changed = con.execute("UPDATE projects SET title=?,body=?,updated=?,revision=revision+1 "
                                  "WHERE id=? AND owner=? AND revision=?",
                                  (title, body, time.time_ns()//1_000_000, project_id, owner, revision))
        if not changed.rowcount:
            if not con.execute("SELECT 1 FROM projects WHERE id=? AND owner=?", (project_id, owner)).fetchone():
                abort(404, "프로젝트를 찾을 수 없습니다.")
            abort(409, "다른 창에서 변경되었습니다. 현재 초안을 내보낸 뒤 다시 불러오세요.")
    return jsonify(id=project_id, revision=revision + 1)


def template_style(payload):
    style = payload.get("style")
    try:
        resolve_style(style, "스타일")
    except ExamError as exc:
        abort(400, str(exc))
    return json.dumps(style, ensure_ascii=False, allow_nan=False)


@api.route("/style-templates", methods=["GET", "POST"])
def style_templates():
    owner = user()["id"]
    con = db()
    if request.method == "GET":
        rows = con.execute("SELECT id,name,revision FROM style_templates WHERE owner=? ORDER BY name", (owner,))
        return jsonify(templates=[dict(row) for row in rows])
    payload = request.get_json()
    name = payload.get("name")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80:
        abort(400, "템플릿 이름을 1~80자로 입력하세요.")
    style = template_style(payload)
    template_id = secrets.token_hex(12)
    try:
        with con:
            con.execute("INSERT INTO style_templates(id,owner,name,style,revision) VALUES(?,?,?,?,1)",
                        (template_id, owner, name.strip(), style))
    except sqlite3.IntegrityError:
        abort(409, "같은 이름의 템플릿이 있습니다. 다른 이름을 쓰거나 기존 템플릿을 갱신하세요.")
    return jsonify(id=template_id, name=name.strip(), revision=1), 201


@api.route("/style-templates/<template_id>", methods=["GET", "PUT", "DELETE"])
def style_template(template_id):
    owner = user()["id"]
    con = db()
    row = con.execute("SELECT name,style,revision FROM style_templates WHERE id=? AND owner=?",
                      (template_id, owner)).fetchone()
    if row is None:
        abort(404, "스타일 템플릿을 찾을 수 없습니다.")
    if request.method == "GET":
        return jsonify(id=template_id, name=row["name"], style=json.loads(row["style"]), revision=row["revision"])
    payload = request.get_json()
    revision = payload.get("revision")
    if type(revision) is not int:
        abort(400, "저장 버전이 필요합니다.")
    key = (template_id, owner, revision)
    with con:
        if request.method == "DELETE":
            result = con.execute("DELETE FROM style_templates WHERE id=? AND owner=? AND revision=?", key)
        else:
            result = con.execute("UPDATE style_templates SET style=?, revision=revision+1 "
                                 "WHERE id=? AND owner=? AND revision=?", (template_style(payload), *key))
        if not result.rowcount:
            abort(409, "다른 창에서 변경되었습니다. 템플릿 목록을 다시 열어 주세요.")
    return jsonify(id=template_id, revision=revision + 1)
