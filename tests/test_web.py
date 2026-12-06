import base64
import io
import tempfile
import unittest
import zipfile
from importlib.util import find_spec
from pathlib import Path


@unittest.skipUnless(find_spec("flask"), "install the web extra to run HTTP integration tests")
class WebTests(unittest.TestCase):
    def setUp(self):
        from exam_genor.web.app import create_app
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.config = {"DATABASE": str(Path(directory.name) / "accounts.db"), "TESTING": True}
        self.app = create_app(self.config)
        self.client = self.app.test_client()
        self.sample = self.client.get("/api/start").json["sample"]
        self.headers = {"X-Exam-Editor": "1"}

    def post(self, path, body, client=None):
        return (client or self.client).post("/api/" + path, json=body, headers=self.headers)

    def register(self, name, client=None):
        response = self.post("auth/register", {"username": name, "password": "example-test-pass"}, client)
        self.assertEqual(response.status_code, 200)
        cookie = response.headers["Set-Cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)

    def test_private_project_persists_and_conflicts_are_detected(self):
        self.assertEqual(self.post("projects", {"project": self.sample}).status_code, 401)
        self.register("Writer")
        created = self.post("projects", {"project": self.sample})
        self.assertEqual(created.status_code, 201)
        path = "/api/projects/" + created.json["id"]
        stranger = self.app.test_client()
        self.register("Second", stranger)
        self.assertEqual(stranger.get("/api/projects").json["projects"], [])
        self.assertEqual(stranger.get(path).status_code, 404)
        update = {"project": self.sample, "revision": 1}
        self.assertEqual(stranger.put(path, json=update, headers=self.headers).status_code, 404)
        self.assertEqual(stranger.delete(path, json={"revision": 1}, headers=self.headers).status_code, 404)
        self.assertEqual(self.client.put(path, json=update, headers=self.headers).json["revision"], 2)
        self.assertEqual(self.client.put(path, json=update, headers=self.headers).status_code, 409)
        previous_cookie = self.client.get_cookie("exam_session").value
        self.post("auth/logout", {})
        self.client.set_cookie("exam_session", previous_cookie)
        self.assertEqual(self.client.get(path).status_code, 401)
        from exam_genor.web.app import create_app
        restarted = create_app(self.config).test_client()
        self.assertEqual(self.post("auth/login", {"username": "writer", "password": "wrong"}, restarted).status_code, 401)
        self.post("auth/login", {"username": "writer", "password": "example-test-pass"}, restarted)
        self.assertEqual(restarted.get(path).json["project"], self.sample)
        self.assertEqual(restarted.delete(path, json={"revision": 2}, headers=self.headers).status_code, 200)

    def test_project_with_more_than_100_images_round_trips_and_renders(self):
        image = self.sample["figures"]["moon-phases.svg"]
        figures = {f"diagram-{i}.svg": image for i in range(1, 102)}
        self.sample["figures"] = figures
        self.sample["questions"] = [{"prompt": "Label the diagram.", "figures": ["diagram-101.svg"]}]
        self.register("Illustrator")
        created = self.post("projects", {"project": self.sample})
        self.assertEqual(created.status_code, 201, created.json)
        saved = self.client.get("/api/projects/" + created.json["id"]).json["project"]
        self.assertEqual(saved["figures"], figures)
        preview = self.post("render/preview", {"project": saved})
        self.assertEqual(preview.status_code, 200)
        self.assertFalse(preview.json["warning"])
        self.assertTrue(base64.b64decode(preview.json["pages"][0]).startswith(b"\x89PNG"))
        pdf = self.post("render/download", {"project": saved})
        self.assertEqual(pdf.status_code, 200)
        self.assertTrue(pdf.data.startswith(b"%PDF"))

    def test_download_preview_and_check_use_the_generator(self):
        self.sample["settings"].update(mode="range", range="1,4")
        data = {"project": self.sample}
        result = self.post("render/check", data)
        self.assertEqual(result.status_code, 200, result.json)
        self.assertEqual([q["position"] for q in result.json["questions"]], [1, 4])
        preview = self.post("render/preview", data)
        self.assertTrue(base64.b64decode(preview.json["pages"][0]).startswith(b"\x89PNG"))
        self.assertTrue(self.post("render/download", data).data.startswith(b"%PDF"))
        self.sample["settings"].update(document="bundle", format="png", dpi=72)
        download = self.post("render/download", data)
        self.assertEqual(download.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(download.data)) as archive:
            self.assertEqual(sorted(archive.namelist()), [
                "answer-key/page-001.png", "answer-sheet/page-001.png", "exam/page-001.png"])
        self.sample["settings"]["range"] = "100"
        self.assertEqual(self.post("render/download", data).status_code, 422)

    def test_ui_language_is_request_scoped_and_preserves_project_titles(self):
        other = self.app.test_client()
        self.client.set_cookie("exam_ui_language", "en")
        self.assertEqual(self.client.get("/api/projects").json["error"], "Sign in to continue.")
        self.assertEqual(other.get("/api/projects").json["error"], "로그인이 필요합니다.")
        self.register("Writer")
        for title in ("", "제목 없는 시험지"):
            self.sample["metadata"]["title"] = title
            self.post("projects", {"project": self.sample})
        en = self.client.get("/api/projects", headers={"Accept-Language": "en-US"}).json["projects"]
        self.assertEqual({r["title"] for r in en}, {"Untitled exam", "제목 없는 시험지"})
        ko = self.client.get("/api/projects", headers={"Accept-Language": "ko-KR"}).json["projects"]
        self.assertTrue(all(r["title"] == "제목 없는 시험지" for r in ko))

    def test_language_priority_follows_account_across_devices(self):
        endpoint = "/api/preferences/language"
        for header, expected in [("fr, en-GB;q=0.9, ko;q=0.8", "en"), ("ko-KR,en;q=0.8", "ko"),
                                 ("en;q=0,ja", "ko"), ("", "ko")]:
            with self.subTest(header=header):
                page = self.client.get("/", headers={"Accept-Language": header})
                self.assertIn(f'<html lang="{expected}">'.encode(), page.data)
                self.assertIn("Accept-Language", page.vary)
        self.client.put(endpoint, json={"language": "en"}, headers=self.headers)
        self.register("Writer")
        self.assertEqual(self.client.get("/api/session").json, {"user": "Writer", "language": "ko", "preference": None})
        self.client.put(endpoint, json={"language": "ko"}, headers=self.headers)
        device = self.app.test_client()
        device.environ_base["HTTP_ACCEPT_LANGUAGE"] = "en-US"
        login = self.post("auth/login", {"username": "Writer", "password": "example-test-pass"}, device)
        self.assertEqual(login.json, {"user": "Writer", "language": "ko", "preference": "ko"})
        self.assertIn(b'<html lang="ko">', device.get("/").data)
        self.assertEqual(device.put(endpoint, json={"language": "fr"}, headers=self.headers).status_code, 400)
        self.assertEqual(device.put(endpoint, json={}, headers=self.headers).status_code, 400)
        self.assertEqual(device.put(endpoint, json={"language": None}, headers=self.headers).json,
                         {"language": "en", "preference": None})
        self.assertIsNone(self.client.get("/api/session").json["preference"])
        self.assertEqual(self.post("auth/logout", {}).json, {"user": None, "language": "en", "preference": "en"})
        self.register("AnotherWriter")
        self.assertIsNone(self.client.get("/api/session").json["preference"])

    def test_only_data_files_and_same_origin_writes(self):
        self.assertEqual(self.client.post("/api/auth/register", json={}).status_code, 403)
        self.assertEqual(self.client.post("/api/render/check", data="x", headers=self.headers).status_code, 403)
        self.sample["figures"]["../metadata.json"] = ""
        self.assertEqual(self.post("render/check", {"project": self.sample}).status_code, 400)

    def test_style_templates_are_private_versioned_and_independent(self):
        from exam_genor.web.app import create_app

        collection = "/api/style-templates"
        style = {"layout": {"columns": 1}, "show": {"points": False}}
        payload = {"name": " Worksheet ", "style": style}
        self.assertEqual(self.client.get(collection).status_code, 401)
        self.assertEqual(self.post("style-templates", payload).status_code, 401)
        self.register("Writer")
        created = self.post("style-templates", payload)
        self.assertEqual(created.status_code, 201)
        path = collection + "/" + created.json["id"]
        self.assertEqual(self.post("style-templates", payload).status_code, 409)
        self.assertEqual(self.post("style-templates", {"name": "Bad", "style": {"unknown": {}}}).status_code, 400)
        self.assertEqual(self.client.get(collection).json["templates"], [created.json])
        other = self.app.test_client()
        self.register("Second", other)
        self.assertEqual(other.get(collection).json["templates"], [])
        update = {"style": {}, "revision": 1}
        self.assertEqual(other.get(path).status_code, 404)
        self.assertEqual(other.put(path, json=update, headers=self.headers).status_code, 404)
        self.assertEqual(other.delete(path, json=update, headers=self.headers).status_code, 404)
        self.assertEqual(self.post("style-templates", payload, other).status_code, 201)

        restarted = create_app(self.config).test_client()
        self.post("auth/login", {"username": "writer", "password": "example-test-pass"}, restarted)
        self.sample["style"] = restarted.get(path).json["style"]
        project = self.post("projects", {"project": self.sample})
        self.assertEqual(self.client.put(path, json=update, headers=self.headers).json["revision"], 2)
        self.assertEqual(self.client.put(path, json=update, headers=self.headers).status_code, 409)
        self.assertEqual(self.client.delete(path, json=update, headers=self.headers).status_code, 409)
        self.assertEqual(self.client.delete(path, json={"revision": 2}, headers=self.headers).status_code, 200)
        self.assertEqual(self.client.get("/api/projects/" + project.json["id"]).json["project"]["style"], style)

    def test_untitled_drafts_and_preview_only_blank_fallback(self):
        data = {"project": self.sample, "allow_blank": True}
        self.sample["questions"] = []
        for meta in ({}, {"title": None}, {"title": "   "}):
            self.sample["metadata"] = meta
            response = self.post("render/download", data)
            self.assertTrue(response.data.startswith(b"%PDF"))
            self.assertNotIn("X-Exam-Blank-Template", response.headers)
        self.sample["metadata"].update(language="en", candidate_fields=["Student ID"])
        self.sample["questions"] = [{"prompt": "Real question"}, {"points": 2, "answer_lines": 2}]
        draft = self.post("render/download", data)
        self.assertTrue(draft.data.startswith(b"%PDF"))
        self.assertNotIn("X-Exam-Blank-Template", draft.headers)
        bad = self.post("render/check", data)
        self.assertEqual(bad.status_code, 422)
        self.assertIn("2번 문항", bad.json["error"])
        self.assertNotIn("worker.py", bad.json["error"])

        self.sample["settings"].update(mode="range", range="5")
        self.sample["style"] = {"layout": {"candidate_fields_position": "bottom"}}
        preview = self.post("render/preview", data)
        self.assertIn("범위", preview.json["warning"])
        self.assertTrue(base64.b64decode(preview.json["pages"][0]).startswith(b"\x89PNG"))
        fallback = self.post("render/download", data)
        self.assertEqual(fallback.status_code, 422)
        self.assertNotIn("Content-Disposition", fallback.headers)
        self.assertIn("범위", fallback.json["error"])
        self.sample["metadata"]["duration_minutes"] = -1
        self.sample["style"] = {"bad": {}}
        self.sample["settings"].update(document="bundle", format="png", dpi=72)
        self.assertTrue(self.post("render/preview", data).json["warning"])
        self.assertEqual(self.post("render/download", data).status_code, 422)
