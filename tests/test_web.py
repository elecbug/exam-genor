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

    def test_only_data_files_and_same_origin_writes(self):
        self.assertEqual(self.client.post("/api/auth/register", json={}).status_code, 403)
        self.assertEqual(self.client.post("/api/render/check", data="x", headers=self.headers).status_code, 403)
        self.sample["figures"]["../metadata.json"] = ""
        self.assertEqual(self.post("render/check", {"project": self.sample}).status_code, 400)
