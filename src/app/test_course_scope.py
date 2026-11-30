import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.conf import settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase, override_settings

from .models import ExerciseRun, Learner, LessonState, QuizAttempt


class CourseScopeTests(TestCase):
    def setUp(self):
        # Both courses deliberately reuse lesson, chapter and question IDs.
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        original = json.loads((settings.COURSES_DIR / "langchain-python" / "course.json").read_text("utf-8-sig"))
        self.first = original["chapters"][0]["lessons"][0]["id"]
        self.chapter = original["chapters"][0]["id"]
        self.answers = {q["id"]: q["answer"] for q in original["quiz"]["questions"]}
        for course_id in ("langchain-python", "second-course"):
            folder = root / course_id
            folder.mkdir()
            chapter = original["chapters"][0]
            chapter["quiz"] = original["quiz"]
            chapter["review"] = original["quiz"] | {"title": "Review across chapters"}
            chapter["introduction"] = "Read a model message."
            original.update(id=course_id, title=course_id, introduction=["This is a local course."],
                            learningPath=["Build a small application."])
            original["chapters"] = [chapter, {
                "id": "second-chapter", "title": "Second chapter", "level": "Intermediate", "lessons": [],
                "quiz": original["quiz"] | {"title": "Second chapter quiz"},
            }]
            lesson = chapter["lessons"][0]
            lesson.update(exampleExplanation=["Follow the return value."], taskSteps=["Implement the function."],
                          expectedResult="The answer is text.", editorPlaceholder="# TODO: Implement the function.")
            lesson["starter"] = "starter for " + course_id
            lesson["hints"] = ["hint for " + course_id]
            chapter["lessons"][-1]["previousLesson"] = self.first
            (folder / "course.json").write_text(json.dumps(original), "utf-8")
        self.enterContext(override_settings(COURSES_DIR=root))
        self.learner = Learner.objects.create_user("scope@example.test", "scope-password")
        self.client.force_login(self.learner)
        self.a = "/api/courses/langchain-python"
        self.b = "/api/courses/second-course"

    def put(self, path, **values):
        response = self.client.put(path, values, content_type="application/json")
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def post(self, path, **values):
        response = self.client.post(path, values, content_type="application/json")
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    @patch("app.execution.runner_call")
    def test_switch_keeps_drafts_notes_help_checks_and_resume_separate(self, runner):
        lesson = "/lessons/" + self.first
        note = "/notebook/" + self.first
        self.put(self.a + lesson + "/draft", code="my legacy draft", baseRevision=0)
        self.put(self.a + note, text="my first note", baseRevision=0)
        self.assertEqual(self.client.get("/api" + lesson).json()["draft"], "my legacy draft")
        self.assertEqual(self.client.get(self.b + lesson).json()["draft"], "starter for second-course")
        self.assertEqual(self.client.get(self.b + "/notebook").json()["notes"], [])
        self.put(self.b + lesson + "/draft", code="a separate draft", baseRevision=0)
        self.assertEqual(self.post(self.b + lesson + "/tutor", level="solution")["source"], "course")
        runner.return_value = {"id": "second-run"}
        self.post(self.b + lesson + "/runs", code="a separate draft", mode="check", baseRevision=1)
        self.assertEqual(runner.call_args.args[2]["course"], "second-course")
        runner.return_value = {"status": "passed", "output": "ok"}
        self.client.get("/api/runs/second-run")
        first = self.client.get(self.a + "/bootstrap").json()
        second = self.client.get(self.b + "/bootstrap").json()
        self.assertEqual(len(second["catalog"]), 2)
        self.assertEqual(first["progress"]["completed"], [])
        self.assertEqual(second["progress"]["completed"], [self.first])
        self.assertEqual(second["progress"]["skills"][0]["status"], "passed-helped")
        self.assertEqual(first["progress"]["skills"][0]["status"], "practicing")
        self.assertFalse(self.client.get(self.a + lesson).json()["solutionSeen"])
        release = second["course"]["chapters"][0]["lessons"][-1]["id"]
        self.assertEqual(self.client.get(self.b + "/lessons/" + release).json()["previousRelease"],
                         {"id": self.first, "title": second["course"]["chapters"][0]["lessons"][0]["title"],
                          "draft": "a separate draft"})
        self.assertEqual(self.client.get(self.b + "/bootstrap").json()["progress"]["lastLesson"], release)
        self.assertEqual(self.client.get(self.a + "/bootstrap").json()["progress"]["lastLesson"], self.first)
        self.assertEqual(self.client.get(self.a + note).json()["text"], "my first note")
        self.assertEqual(self.client.get("/api/courses/missing/bootstrap").status_code, 404)

    def test_chapter_quiz_review_and_historic_attempt_have_independent_results(self):
        self.post("/api/quiz", answers=self.answers)
        base = self.b + "/quizzes/"
        review = self.chapter + "-review"
        self.assertEqual(self.client.get(base + review).json()["title"], "Review across chapters")
        self.assertEqual(self.client.get(base + "second-chapter").json()["title"], "Second chapter quiz")
        self.assertTrue(self.post(base + review, answers=self.answers)["passed"])
        self.assertEqual(self.client.get(base + "missing").status_code, 404)
        wrong = dict(self.answers)
        question = self.client.get(base + "second-chapter").json()["questions"][0]
        wrong[question["id"]] = (self.answers[question["id"]] + 1) % len(question["options"])
        result = self.post(base + "second-chapter", answers=wrong)
        self.assertTrue(result["feedback"][0]["explanation"])
        self.assertFalse(result["feedback"][0]["correct"])
        self.assertEqual(QuizAttempt.objects.filter(course="second-course", chapter=self.chapter, kind="quiz").count(), 0)
        second = self.client.get(self.b + "/bootstrap").json()["progress"]
        self.assertEqual(set(second["passedQuizzes"]), {review, "second-chapter"})
        self.assertFalse(second["quizPassed"])
        self.assertEqual(self.client.get(self.a + "/bootstrap").json()["progress"]["passedQuizzes"], [self.chapter])

    def test_reading_sequence_and_project_editor_prompt_reach_the_learner(self):
        course = self.client.get(self.b + "/bootstrap").json()["course"]
        self.assertEqual(course["introduction"], ["This is a local course."])
        self.assertEqual(course["learningPath"], ["Build a small application."])
        self.assertEqual(course["chapters"][0]["introduction"], "Read a model message.")
        lesson = self.client.get(self.b + "/lessons/" + self.first).json()["lesson"]
        self.assertEqual(lesson["exampleExplanation"], ["Follow the return value."])
        self.assertEqual(lesson["taskSteps"], ["Implement the function."])
        self.assertEqual(lesson["expectedResult"], "The answer is text.")
        self.assertEqual(lesson["editorPlaceholder"], "# TODO: Implement the function.")
        self.assertNotIn("solution", lesson)


class ExistingDatabaseUpgradeTests(TransactionTestCase):
    def test_old_draft_pass_and_attempt_are_assigned_to_the_original_course(self):
        executor = MigrationExecutor(connection)
        old = [("app", "0004_lessonstate_tutor_help_seen")]
        current = executor.loader.graph.leaf_nodes()
        executor.migrate(old)
        try:
            apps = executor.loader.project_state(old).apps
            learner = apps.get_model("app", "Learner").objects.create(email="before@example.test")
            apps.get_model("app", "LessonState").objects.create(learner=learner, lesson="same", draft="my code", revision=4)
            apps.get_model("app", "ExerciseRun").objects.create(
                learner=learner, lesson="same", runner_id="old-run", mode="check", status="passed", submitted_code="my code",
            )
            apps.get_model("app", "QuizAttempt").objects.create(
                learner=learner, chapter="before", score=3, passed=True, answers={"q": 1},
            )
        finally:
            MigrationExecutor(connection).migrate(current)
        state = LessonState.objects.get(course="langchain-python", lesson="same")
        self.assertEqual((state.draft, state.revision), ("my code", 4))
        self.assertEqual(ExerciseRun.objects.get(course="langchain-python", runner_id="old-run").status, "passed")
        self.assertTrue(QuizAttempt.objects.get(course="langchain-python", chapter="before", kind="quiz").passed)
