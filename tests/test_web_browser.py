import json
import os
import tempfile
import threading
import unittest
from importlib.util import find_spec
from pathlib import Path


@unittest.skipUnless(os.environ.get("EXAM_BROWSER_BIN") and find_spec("playwright") and find_spec("flask"),
                     "browser integration requires Playwright and EXAM_BROWSER_BIN")
class BrowserTests(unittest.TestCase):
    def test_workspace_editors_and_portable_filenames(self):
        from playwright.sync_api import expect, sync_playwright
        from werkzeug.serving import make_server
        from exam_genor.web.app import create_app

        with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
            app = create_app({"DATABASE": str(Path(temp) / "workspace.db")})
            server = make_server("127.0.0.1", 0, app, threaded=True)
            serving = threading.Thread(target=server.serve_forever, daemon=True)
            serving.start()
            browser = pw.chromium.launch(executable_path=os.environ["EXAM_BROWSER_BIN"])
            try:
                page = browser.new_page(accept_downloads=True)
                page.goto(f"http://127.0.0.1:{server.server_port}")
                expect(page.locator("#paper")).to_be_visible()
                page.get_by_label("시험지 제목", exact=True).fill("Physics")
                page.locator("#raw-mode").click()
                raw = page.locator("#raw-text")
                meta = json.loads(raw.input_value())
                self.assertEqual(meta["title"], "Physics")
                raw.fill("{")
                page.locator("#form-mode").click()
                expect(page.locator("#raw-error")).to_be_visible()
                meta["title"] = "Chemistry"
                raw.fill(json.dumps(meta))
                page.locator("#form-mode").click()
                expect(page.get_by_label("시험지 제목", exact=True)).to_have_value("Chemistry")

                modal = page.locator("#modal")
                for kind, suffix in (("metadata", "meta.json"), ("questions", "questions.jsonl"),
                                     ("style", "style.json"), ("blueprint", "blueprint.json"),
                                     ("settings", "settings.json"), ("project", "project.json")):
                    page.locator("#export").click()
                    modal.get_by_label("파일 종류").select_option(kind)
                    with page.expect_download() as download:
                        modal.get_by_role("button", name="내려받기", exact=True).click()
                    self.assertEqual(download.value.suggested_filename, f"Chemistry.{suffix}")
                    if kind == "project":
                        full = json.loads(download.value.path().read_text(encoding="utf-8"))
                        self.assertEqual(full["metadata"], meta)
                        self.assertTrue(full["figures"])

                page.locator("#import").click()
                modal.get_by_label("파일 종류").select_option("questions")
                modal.get_by_label("구성 파일").set_input_files({
                    "name": "old-bank.data", "mimeType": "text/plain",
                    "buffer": b'{"prompt":"Trial one"}\n{"prompt":"Trial two"}',
                })
                modal.get_by_role("button", name="불러오기", exact=True).click()
                expect(page.get_by_label("문제", exact=True)).to_have_value("Trial one")
                page.get_by_text("본문 블록", exact=True).click()
                page.get_by_label("추가할 블록 종류").select_option("table")
                page.get_by_role("button", name="블록 추가").click()
                page.get_by_role("button", name="열 추가", exact=True).click()
                page.get_by_label("2행 3열").fill("42")
                page.locator("#raw-mode").click()
                self.assertEqual(json.loads(raw.input_value())[0]["blocks"][0]["rows"][1][2], "42")
            finally:
                browser.close()
                server.shutdown()
                serving.join()
                server.server_close()
