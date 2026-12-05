# Deployment and storage

[Home](../README.md) · [한국어](deployment.kr.md)

From the repository root, start the service with Docker Compose.

```sh
docker compose up --build -d
```

Open [the editor on port 8800](http://localhost:8800). The container runs Gunicorn on port 8000. Compose publishes host port 8800 and creates a dedicated bridge with subnet `10.230.12.0/24`. Korean print fonts are installed in the image.

Accounts, password hashes, session token hashes and saved projects (including their images) share the SQLite database at `/data/workspace.sqlite3` inside the container. Compose mounts the named volume `workspace` at `/data`, so the data survives a container rebuild or `docker compose down`. With the default project name, run `docker volume inspect --format '{{ .Mountpoint }}' exam-genor_workspace` to locate the volume on the Docker host. The browser holds the login token in the HttpOnly cookie `exam_session` for up to seven days. For an HTTPS deployment, terminate TLS at a reverse proxy and set `EXAM_COOKIE_SECURE=1` when starting Compose. The service exposes a readiness endpoint at `/health`.

For local development without Docker, install the web extra and run the same WSGI application. The database defaults to `~/.local/share/exam-genor/workspace.sqlite3`. Set `EXAM_DATA_DIR` to choose its directory.

```sh
python -m pip install -e '.[web]'
gunicorn --bind 127.0.0.1:8800 --timeout 65 'exam_genor.web.app:create_app()'
python -m unittest discover -s tests
```

The styled editor ships with the Python package and Docker image. After changing its dependencies or `frontend/editor.js`, run `npm ci` and `npm run build` in `frontend/` to regenerate the local browser bundle and license notices.
