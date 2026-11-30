"""Publication checks for the Python course, run in its pinned, key-free runtime."""

import contextlib
from importlib.metadata import version
import io
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

from server import COURSES, ROOT
from runners.grading import grade


COURSE = COURSES["langchain-python"]
CHAPTERS = COURSE["chapters"][:-1]
PROJECTS = COURSE["chapters"][-1]["lessons"]
ITEMS = [item for chapter in COURSE["chapters"] for item in chapter["lessons"]]
sys.path.insert(0, str(ROOT / "courses" / COURSE["id"]))


def load_program(source):
    path = Path("main.py")
    path.write_text(source, encoding="utf-8")
    return runpy.run_path(str(path), run_name="__main__")


class PublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # A disabled upload can still start an SDK discovery request in the background.
        cls.network_attempts = []

        def offline(*args, **kwargs):
            cls.network_attempts.append("outbound request")
            raise OSError("The published examples and graders must run offline.")

        for target in ("socket.getaddrinfo", "socket.socket.connect", "socket.socket.connect_ex"):
            cls.enterClassContext(patch(target, new=offline))

    @classmethod
    def tearDownClass(cls):
        if cls.network_attempts:
            raise AssertionError(f"The offline curriculum attempted network access {len(cls.network_attempts)} time(s).")

    def test_skill_checks_reviews_and_revisions_cover_the_outline(self):
        self.assertEqual(len(CHAPTERS), 20)
        ids = [item["id"] for item in ITEMS]
        self.assertEqual(len(ids), len(set(ids)))
        for i, chapter in enumerate(CHAPTERS):
            with self.subTest(chapter=chapter["id"]):
                tasks = chapter["lessons"]
                self.assertTrue(chapter["outcome"] and len(tasks) >= 3)
                self.assertEqual(tasks[-1]["kind"], "assignment")
                own_ids = {t["id"] for t in tasks}
                quiz = chapter["quiz"]
                self.assertGreaterEqual(len(quiz["questions"]), 2)
                self.assertTrue(all(q["practiceLesson"] in own_ids for q in quiz["questions"]))
                self.assertEqual("review" in chapter, (i + 1) % 5 == 0)
                if "review" in chapter:
                    review = chapter["review"]["questions"]
                    for earlier in CHAPTERS[i-4:i+1]:
                        targets = {t["id"] for t in earlier["lessons"]}
                        self.assertTrue(any(q["practiceLesson"] in targets for q in review), earlier["title"])
                for assessment in (quiz, chapter.get("review", quiz)):
                    questions = assessment["questions"]
                    self.assertTrue(0 < assessment["passMark"] <= len(questions))
                    self.assertEqual(len({q["id"] for q in questions}), len(questions))
                    for q in questions:
                        self.assertTrue(q["explanation"] and q["skill"] and 0 <= q["answer"] < len(q["options"]))
        self.assertEqual([t["kind"] for t in PROJECTS], ["project", "revision"] * 3)
        for initial, revision in zip(PROJECTS[::2], PROJECTS[1::2]):
            self.assertEqual(revision["previousLesson"], initial["id"])
            self.assertFalse(initial["starter"].strip())
            self.assertTrue(initial["rubric"] and revision["rubric"])
        for item in ITEMS:
            self.assertTrue(all(item[k] for k in ("objective", "task", "explanation", "example", "solution")))
            self.assertGreaterEqual(len(item["hints"]), 2)
            self.assertTrue(item["source"]["url"].startswith("https://"))

    def test_documented_package_versions_match_the_runner(self):
        for package, pinned in COURSE["testedWith"].items():
            self.assertEqual(version(package), pinned, package)

    def test_every_activity_guides_a_learner_from_an_example_to_an_edit(self):
        self.assertTrue(COURSE["introduction"] and COURSE["learningPath"])
        for chapter in COURSE["chapters"]:
            self.assertTrue(chapter["introduction"].strip(), chapter["title"])
            for item in chapter["lessons"]:
                with self.subTest(activity=item["id"]):
                    self.assertTrue(item["exampleExplanation"])
                    steps = item["taskSteps"]
                    self.assertIsInstance(steps, list)
                    self.assertGreaterEqual(len(steps), 2)
                    self.assertTrue(all(isinstance(step, str) and step.strip() for step in steps))
                    starter = item["starter"]
                    if item["kind"] in {"project", "revision"}:
                        self.assertEqual(starter, "")
                        self.assertIn("# TODO:", item["editorPlaceholder"])
                    else:
                        self.assertIn("# TODO:", starter)
                        compile(starter, "main.py", "exec")

    def test_every_worked_example_runs(self):
        for item in ITEMS:
            with self.subTest(activity=item["id"]), tempfile.TemporaryDirectory() as directory:
                with contextlib.chdir(directory), contextlib.redirect_stdout(io.StringIO()):
                    load_program(item["example"])

    def test_new_grader_accepts_two_programs_and_diagnoses_a_mistake(self):
        for item in ITEMS:
            if item["previewKind"] != "cases":
                continue  # The mock-model call history checks live in test_runner.ContentTests.
            for program in ("solution", "alternative", "mistake"):
                with self.subTest(activity=item["id"], program=program), tempfile.TemporaryDirectory() as directory:
                    with contextlib.chdir(directory), contextlib.redirect_stdout(io.StringIO()):
                        namespace = load_program(item[program])
                        rows = grade(namespace[item["function"]], item["cases"])
                    failures = [row for row in rows if not row["passed"]]
                    self.assertGreaterEqual(len(rows), 2)
                    if program == "mistake":
                        self.assertTrue(failures, "The plausible mistake passed every case")
                        self.assertTrue(all(row["action"] and row["observed"] and row["expected"] for row in failures))
                    else:
                        self.assertFalse(failures, failures)
