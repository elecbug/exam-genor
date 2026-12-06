# 배포와 데이터 저장

[처음으로](../README.kr.md) · [English](deployment.md)

## 서비스 시작

저장소 루트에서 서비스를 시작한 뒤 [웹 편집기](http://localhost:8800)를 엽니다.

```sh
docker compose up --build -d
```

Compose는 호스트 포트 8800을 컨테이너의 Gunicorn 포트 8000에 연결합니다. 전용 브리지 서브넷은 `10.230.12.0/24`입니다. 이미지에 한글 인쇄용 글꼴이 포함되어 있습니다. `/health`에서 서비스 준비 상태를 조회할 수 있습니다.

## 계정과 저장소

SQLite 파일 `/data/workspace.sqlite3`에 사용자 계정, 비밀번호 해시, 세션 토큰 해시, 이미지가 포함된 프로젝트와 사용자별 스타일 템플릿이 저장됩니다. Compose의 `workspace` 볼륨을 `/data`에 마운트하므로 컨테이너를 다시 빌드하거나 `docker compose down`을 실행해도 저장한 데이터가 유지됩니다. 기본 프로젝트 이름으로 실행했다면 다음 명령으로 호스트의 볼륨 위치를 확인합니다.

```sh
docker volume inspect --format '{{ .Mountpoint }}' exam-genor_workspace
```

계정별 편집기 언어도 SQLite에 저장됩니다. 비로그인 상태에서 선택한 언어는 별도의 브라우저 쿠키 `exam_ui_language`에 저장됩니다. 브라우저는 최대 7일 동안 HttpOnly 쿠키 `exam_session`에 로그인 토큰을 보관합니다. HTTPS 역방향 프록시 뒤에 배포할 때는 Compose 실행 환경에 `EXAM_COOKIE_SECURE=1`을 지정합니다.

## 로컬 개발

기본 데이터베이스는 `~/.local/share/exam-genor/workspace.sqlite3`입니다. `EXAM_DATA_DIR`로 디렉터리를 변경할 수 있습니다.

```sh
python -m pip install -e '.[web]'
gunicorn --bind 127.0.0.1:8800 --timeout 65 'exam_genor.web.app:create_app()'
python -m unittest discover -s tests
```

서식 편집기의 의존성이나 `frontend/editor.js`를 수정한 뒤에는 `frontend/`에서 `npm ci`와 `npm run build`를 실행해 브라우저 번들과 라이선스 파일을 갱신합니다.
