from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from courses.packages import FORMAT, PackageError, encode, install, make_package, unpack
from .course import catalog
from .models import Learner


class CourseLibraryTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bundled = self.root / "built-in"
        self.library = self.root / "library"
        self.site = self.root / "public"
        self.site.mkdir()
        (self.site / "packages").mkdir()
        self.bundled.mkdir()
        self.enterContext(override_settings(COURSES_DIR=self.bundled, INSTALLED_COURSES_DIR=self.library,
                                            CATALOG_DIR=self.site, STACK_ATLAS_CATALOG_URL=""))
        self.source = self.root / "test-course"
        self.source.mkdir()
        self.content = {
            "id": "test-course", "title": "Return a value", "description": "Practice a return value.",
            "version": "1.0.0", "prerequisites": [], "chapters": [{"id": "basics", "title": "Basics", "level": "Foundations",
                "lessons": [{"id": "return", "title": "Return", "kind": "lesson", "objective": "Return a value.",
                    "task": "Return 2.", "starter": "", "solution": "def answer(): return 2", "hints": [],
                    "source": {"label": "Python tutorial", "url": "https://docs.python.org/3/tutorial/"}, "explanation": "Return a value.",
                    "previewKind": "cases", "function": "answer", "sampleArgs": [],
                    "cases": [{"label": "Value", "args": [], "expected": 2, "action": "Inspect the return."}]}]}],
        }
        self.client.force_login(Learner.objects.create_user("library@example.test", "demo-password"))

    def publish(self):
        (self.source / "course.json").write_bytes(encode(self.content))
        row, data = make_package(self.source)
        (self.site / row["file"]).write_bytes(data)
        (self.site / "catalog.json").write_bytes(encode({"format": FORMAT, "courses": [row]}))
        return row, data

    def post_install(self):
        return self.client.post("/api/library/install", {"id": "test-course"}, content_type="application/json")

    def test_browse_install_update_and_offline_import(self):
        _, old = self.publish()
        before = self.client.get("/api/library").json()
        self.assertEqual((before["source"], before["courses"][0]["status"]), ("bundled", "available"))
        self.assertEqual(self.post_install().json()["version"], "1.0.0")
        self.assertEqual(catalog()["test-course"]["title"], "Return a value")
        self.content.update(version="1.1.0", title="Return two values")
        _, updated = self.publish()
        self.assertEqual(self.client.get("/api/library").json()["courses"][0]["status"], "update")
        response = self.client.post("/api/library/import", {"package": SimpleUploadedFile("course.zip", updated)})
        self.assertEqual(response.json()["version"], "1.1.0")
        self.assertEqual(catalog()["test-course"]["title"], "Return two values")
        self.assertEqual(self.post_install().status_code, 200)
        attempt = self.client.post("/api/library/import", {"package": SimpleUploadedFile("old.zip", old)})
        self.assertEqual(attempt.status_code, 400)
        self.assertEqual(catalog()["test-course"]["version"], "1.1.0")

    def test_checksum_mismatch_or_malformed_update_keeps_installed_version(self):
        self.publish()
        self.assertEqual(self.post_install().status_code, 200)
        self.content["version"] = "2.0.0"
        row, newer = self.publish()
        (self.site / row["file"]).write_bytes(newer + b"unexpected")
        self.assertEqual(self.post_install().status_code, 400)
        buffer = BytesIO(newer)
        with ZipFile(buffer, "a") as archive:
            archive.writestr("../curriculum.py", "unwanted")
        response = self.client.post("/api/library/import", {"package": SimpleUploadedFile("invalid.zip", buffer.getvalue())})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(catalog()["test-course"]["version"], "1.0.0")
        self.content.update(version="1.0.0", title="Different content")
        self.publish()
        self.assertEqual(self.post_install().status_code, 400)
        self.assertEqual(catalog()["test-course"]["title"], "Return a value")

    def test_racing_versions_never_roll_back(self):
        _, first = self.publish()
        self.content["version"] = "3.0.0"
        _, third = self.publish()
        self.content["version"] = "2.0.0"
        _, second = self.publish()
        def attempt(blob):
            try:
                return install(blob, self.bundled, self.library)
            except PackageError:
                return None
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(attempt, (first, third, second, third)))
        self.assertEqual(catalog()["test-course"]["version"], "3.0.0")

    def test_only_published_fields_and_assets_ship(self):
        (self.source / ".env").write_text("ignored")
        (self.source / "author.py").write_text("unused")
        self.content["authorNotes"] = "unpublished"
        (self.source / "assets").mkdir()
        (self.source / "assets" / "points.csv").write_text("x,y\n3,4")
        _, blob = self.publish()
        course, files = unpack(blob)
        self.assertNotIn("authorNotes", course)
        self.assertEqual(set(files), {"manifest.json", "course.json", "assets/points.csv"})
        self.assertEqual(self.post_install().status_code, 200)
        asset = self.client.get("/api/courses/test-course/assets/points.csv")
        self.assertEqual(b"".join(asset.streaming_content), b"x,y\n3,4")
        self.assertEqual(self.client.get("/api/courses/test-course/assets/course.json").status_code, 404)
        (self.source / "assets" / "points.csv").write_text("sk-" + "x" * 42)
        with self.assertRaisesRegex(PackageError, "assets/points.csv"):
            self.publish()

    def test_input_schema_rejected_before_replacing_installed_course(self):
        self.publish()
        self.assertEqual(self.post_install().status_code, 200)
        self.content["version"] = "2.0.0"
        _, good = self.publish()
        valid, files = unpack(good)
        for defect in ("quiz", "source", "activity"):
            modified = deepcopy(valid)
            chapter = modified["chapters"][0]
            lesson = chapter["lessons"][0]
            if defect == "quiz":
                chapter["quiz"] = {"passMark": 10, "questions": []}
            elif defect == "source":
                lesson["source"]["url"] = "file:///local"
            else:
                modified.update(courseType="application", runtimeProfile="application-v1")
                lesson.update(explanation=["Use the application."], taskSteps=["Inspect the file."],
                              activity={"type": "csv-table", "application": "Calc", "criteria": ["Check the table."]})
            buffer = BytesIO()
            with ZipFile(buffer, "w") as archive:
                archive.writestr("manifest.json", files["manifest.json"])
                archive.writestr("course.json", encode(modified))
            with self.subTest(defect=defect):
                reply = self.client.post("/api/library/import", {"package": SimpleUploadedFile("course.zip", buffer.getvalue())})
                self.assertEqual(reply.status_code, 400)
                self.assertEqual(catalog()["test-course"]["version"], "1.0.0")

    @override_settings(STACK_ATLAS_CATALOG_URL="https://catalog.example.test/catalog.json")
    def test_remote_install_checks_the_published_asset_and_offline_fallback(self):
        entry, package = self.publish()
        index = (self.site / "catalog.json").read_bytes()
        with patch("app.library.remote_bytes", side_effect=[index, index, package]) as fetch:
            self.assertEqual(self.client.get("/api/library").json()["source"], "remote")
            self.assertEqual(self.post_install().status_code, 200)
            self.assertEqual(fetch.call_args.args[0], "https://catalog.example.test/" + entry["file"])
        with patch("app.library.remote_bytes", side_effect=PackageError("offline")):
            self.assertEqual(self.client.get("/api/library").json()["courses"][0]["status"], "installed")
        invalid = {"format": FORMAT, "courses": [{**entry, "file": "https://unsupported.example/file"}]}
        with patch("app.library.remote_bytes", return_value=json.dumps(invalid).encode()):
            self.assertEqual(self.client.get("/api/library").json()["source"], "bundled")

