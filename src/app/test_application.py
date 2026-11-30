import json
import tempfile
from pathlib import Path

from django.test import TestCase, override_settings

from .models import ExerciseRun


class ApplicationActivityTests(TestCase):
    def setUp(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(override_settings(COURSES_DIR=directory))
        root = directory / "calc-demo"
        root.mkdir()
        template = {
            "id": "sort", "kind": "lesson", "title": "Sort a table", "objective": "Sort by volume.",
            "hints": ["Select complete records."], "solution": "Sort the entire range.",
            "activity": {
                "type": "csv-table", "application": "Calc", "criteria": ["Keep complete records."],
                "starterFile": {"name": "jobs.csv", "rows": [["Job", "Visits"], ["A", "2"], ["B", "4"]]},
                "referenceFile": {"name": "result.csv", "rows": [["Job", "Visits"], ["B", "4"], ["A", "2"]]},
            },
        }
        review = {**template, "id": "inspect", "activity": {**template["activity"], "type": "checklist"}}
        content = {"id": "calc-demo", "title": "Calc", "chapters": [
            {"id": "tables", "title": "Tables", "lessons": [template, review]}
        ]}
        (root / "course.json").write_text(json.dumps(content), encoding="utf-8")
        self.base = "/api/courses/calc-demo/lessons/"

    def post(self, path, **payload):
        return self.client.post(self.base + path, payload, content_type="application/json")

    def test_file_results_persist_and_reference_reveal_counts_as_help(self):
        detail = self.client.get(self.base + "sort").json()
        self.assertNotIn("referenceFile", detail["lesson"]["activity"])
        wrong = self.post("sort/activity", text="Job,Visits\nA,2\nB,4").json()
        self.assertFalse(wrong["passed"])
        self.assertTrue(wrong["results"][1]["passed"])
        self.assertFalse(wrong["results"][2]["passed"])
        self.assertIn("referenceFile", self.post("sort/help", kind="solution").json())
        passed = self.post("sort/activity", text='\ufeff"Job";"Visits"\r\n"B";"4"\r\n"A";"2"').json()
        self.assertTrue(passed["completed"])
        self.assertTrue(self.client.get(self.base + "sort").json()["completed"])
        attempt = ExerciseRun.objects.filter(status="passed").get()
        self.assertEqual(attempt.submitted_code, "")
        self.assertTrue(attempt.assisted)
        self.assertEqual(self.post("sort/runs", mode="check", code="").status_code, 400)

    def test_self_review_requires_every_check_and_is_distinct_from_automatic_evidence(self):
        self.assertEqual(self.post("inspect/activity", checked=[False]).status_code, 400)
        self.assertTrue(self.post("inspect/activity", checked=[True]).json()["completed"])
        self.assertEqual(ExerciseRun.objects.count(), 0)
        skills = self.client.get("/api/courses/calc-demo/bootstrap").json()["progress"]["skills"]
        self.assertEqual(next(s["status"] for s in skills if s["lessonId"] == "inspect"), "self-reviewed")

    def test_empty_and_oversized_inputs_are_rejected(self):
        for sample in ["", "\ufeff", "x" * 131073]:
            self.assertEqual(self.post("sort/activity", text=sample).status_code, 400)
        self.assertEqual(ExerciseRun.objects.count(), 0)
