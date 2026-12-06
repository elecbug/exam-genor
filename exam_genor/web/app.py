import json
import os
import secrets
from pathlib import Path

from flask import Flask, abort, g, jsonify, render_template, request
from werkzeug.exceptions import HTTPException
from werkzeug.security import generate_password_hash

from exam_genor.style import DEFAULT_STYLE
from .i18n import GUEST_LANGUAGE_COOKIE, KOREAN, language_settings, t
from . import store
from .workspace import run_project


def create_app(config=None):
    app = Flask(__name__, static_url_path="/assets")
    data_dir = Path(os.environ.get("EXAM_DATA_DIR", Path.home() / ".local/share/exam-genor"))
    app.config.from_mapping(DATABASE=str(data_dir / "workspace.sqlite3"), MAX_CONTENT_LENGTH=24 * 1024**2,
                            COOKIE_SECURE=os.environ.get("EXAM_COOKIE_SECURE") == "1",
                            DUMMY_HASH=generate_password_hash(os.urandom(24).hex()))
    app.config.update(config or {})
    app.teardown_appcontext(store.close_db)
    store.init_db(app)
    app.register_blueprint(store.api)

    @app.before_request
    def prepare_request():
        if request.endpoint in ("static", "health"):
            return
        account = store.user(False)
        g.ui = language_settings(account["language"] if account else request.cookies.get(GUEST_LANGUAGE_COOKIE))
        if request.method in ("POST", "PUT", "DELETE"):
            if request.headers.get("X-Exam-Editor") != "1" or not request.is_json:
                abort(403, t("Send this request from the editor."))
            if not isinstance(request.get_json(), dict):
                abort(400, t("A JSON object is required."))

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        nonce = f" 'nonce-{g.style_nonce}'" if "style_nonce" in g else ""
        response.headers["Content-Security-Policy"] = (
            f"default-src 'self'; script-src 'self'; style-src 'self'{nonce}; img-src 'self' data: blob:; "
            "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description), error.code

    @app.get("/")
    @app.get("/assets/index.html")
    def index():
        g.style_nonce = secrets.token_urlsafe(24)
        response = app.make_response(render_template("index.html", style_nonce=g.style_nonce, t=t,
                                                     korean=KOREAN, **g.ui))
        response.vary.add("Cookie")
        response.vary.add("Accept-Language")
        response.cache_control.private = True
        response.cache_control.no_cache = True
        return response

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/api/start")
    def start():
        sample = json.loads(Path(__file__).with_name("starter.project.json").read_text(encoding="utf-8"))
        return jsonify(sample=sample, defaults=DEFAULT_STYLE)

    @app.post("/api/render/<action>")
    def render(action):
        if action not in ("preview", "check", "download"):
            abort(404)
        return run_project(request.get_json(), action)

    return app
