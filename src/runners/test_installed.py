"""An already running runner picks up a newly installed or updated course."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

from courses.packages import install, make_package
from server import Jobs, ROOT


class InstalledRunnerTests(unittest.TestCase):
    def test_new_install_and_update_take_effect_without_runner_restart(self):
        jobs = Jobs()
        with TemporaryDirectory() as folder:
            directory = Path(folder)
            slug = "test-installed-runtime"
            origin = directory / "source" / slug
            origin.mkdir(parents=True)
            library = directory / "installed"
            with patch.dict(os.environ, {"INSTALLED_COURSES_DIR": str(library)}):
                for value in (1, 2):
                    source = f"def answer(): return {value}"
                    definition = {"id": slug, "version": f"{value}.0.0", "title": "Return a number",
                                  "description": "Return the number from the brief.", "prerequisites": [],
                                  "chapters": [{"id": "first", "title": "First", "level": "Foundations",
                                                "lessons": [{"id": "value", "kind": "lesson", "title": "Return",
                                                    "explanation": "Use return.", "task": source, "objective": "Return a value.",
                                                    "source": {"url": "https://docs.python.org/3/", "label": "Python"},
                                                    "hints": [], "starter": "", "solution": source, "previewKind": "cases",
                                                    "function": "answer", "sampleArgs": [], "cases": [{"args": [],
                                                        "expected": value, "action": "Use return.", "label": "Value"}]}]}]}
                    (origin / "course.json").write_text(json.dumps(definition))
                    _, blob = make_package(origin)
                    install(blob, ROOT / "courses", library)
                    identifier = jobs.start({"course": slug, "lesson": "value", "mode": "check", "code": source})
                    for _ in range(150):
                        result = jobs.get(identifier)
                        if result.status != "running":
                            break
                        time.sleep(.1)
                    self.assertEqual(result.status, "passed", result.snapshot()["output"])

