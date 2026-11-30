import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.conf import settings
from django.test import TestCase

from courses.packages import install, make_package
from .course import course


class LiveExerciseScopeTests(TestCase):
    @patch("app.execution.runner_call", return_value={"id": "local-preview"})
    @patch.dict(os.environ, {"OPENAI_API_KEY": "fixture-credential"})
    def test_downloaded_course_update_keeps_tutor_and_local_runs(self, runner):
        initial = self.client.get("/api/bootstrap").json()
        self.assertTrue(initial["liveExercisesAllowed"])
        with TemporaryDirectory() as location:
            root = Path(location)
            source = root / "author"
            source.mkdir()
            content = dict(course(), version="99.0.0", chapters=course()["chapters"][:1])
            (source / "course.json").write_text(json.dumps(content), encoding="utf-8")
            _, package = make_package(source)
            with self.settings(INSTALLED_COURSES_DIR=root / "installed"):
                install(package, settings.COURSES_DIR, settings.INSTALLED_COURSES_DIR)
                updated = self.client.get("/api/bootstrap").json()
                self.assertTrue(updated["liveAvailable"])
                self.assertFalse(updated["liveExercisesAllowed"])
                url = "/api/lessons/a-small-client/runs"
                submitted = {"code": "pass", "mode": "live"}
                self.assertEqual(self.client.post(url, submitted, content_type="application/json").status_code, 409)
                runner.assert_not_called()
                submitted["mode"] = "run"
                self.assertEqual(self.client.post(url, submitted, content_type="application/json").status_code, 200)
                self.assertNotIn("apiKey", runner.call_args.args[2])
