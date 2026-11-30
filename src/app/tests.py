import os
import time
from unittest.mock import patch

from django.test import Client, TestCase, TransactionTestCase

from .course import course
from .models import ExerciseRun, Learner, LessonState, QuizAttempt


class CourseApiTests(TestCase):
    def setUp(self):
        self.lesson = course()["chapters"][0]["lessons"][0]
        self.lesson_url = "/api/lessons/" + self.lesson["id"]

    def post(self, path, payload):
        return self.client.post(path, data=payload, content_type="application/json")

    def save(self, code, revision):
        return self.client.put(self.lesson_url + "/draft", {"code": code, "baseRevision": revision},
                               content_type="application/json")

    def test_local_workspace_starts_without_login_and_rejects_cross_origin_writes(self):
        client = Client(enforce_csrf_checks=True)
        boot = client.get("/api/bootstrap").json()
        self.assertEqual(len(boot["profiles"]), 1)
        self.assertFalse(Learner.objects.get().has_usable_password())
        self.assertEqual(client.get(self.lesson_url).status_code, 200)
        url = self.lesson_url + "/draft"
        payload = {"code": "my code", "baseRevision": 0}
        self.assertEqual(client.put(url, payload, content_type="application/json").status_code, 403)
        self.assertEqual(client.put(url, payload, content_type="application/json", HTTP_X_CSRFTOKEN=boot["csrfToken"],
                                    HTTP_ORIGIN="https://elsewhere.test").status_code, 403)
        self.assertEqual(client.put(url, payload, content_type="application/json",
                                    HTTP_X_CSRFTOKEN=boot["csrfToken"]).status_code, 200)
        self.assertEqual(Client().get(self.lesson_url).json()["draft"], "my code")
        for action in ("signup", "login", "logout"):
            self.assertEqual(self.post("/api/auth/" + action, {}).status_code, 404)

    def test_legacy_profiles_keep_their_work_and_can_be_selected_locally(self):
        older = Learner.objects.create_user("older@example.test", None)
        recent = Learner.objects.create_user("recent@example.test", None)
        previous = Client()
        previous.force_login(older)
        self.client.force_login(recent)
        LessonState.objects.create(learner=older, lesson=self.lesson["id"], draft="old draft", revision=2)
        fresh = Client()
        self.assertEqual(fresh.get("/api/bootstrap").json()["user"]["id"], recent.pk)
        self.assertEqual(previous.get(self.lesson_url).json()["draft"], "old draft")
        selected = fresh.post("/api/profile", {"profileId": older.pk}, content_type="application/json")
        self.assertEqual(selected.status_code, 200)
        self.assertEqual(fresh.get(self.lesson_url).json()["draft"], "old draft")
        rejected = fresh.put(self.lesson_url + "/draft", {"code": "stale profile edit", "baseRevision": 2},
                             content_type="application/json", HTTP_X_STACK_ATLAS_PROFILE=str(recent.pk))
        self.assertEqual(rejected.status_code, 409)
        self.assertEqual(fresh.get(self.lesson_url).json()["draft"], "old draft")

    def test_resume_preserves_blank_draft_in_a_fresh_browser(self):
        response = self.client.get(self.lesson_url).json()
        self.assertEqual(response["draft"], self.lesson["starter"])
        self.assertNotIn("solution", response["lesson"])
        self.assertNotIn("hints", response["lesson"])
        saved = self.save("", 0).json()
        self.assertEqual(self.save("stale text", 0).status_code, 409)
        self.assertEqual(self.save("", 0).json()["draftRevision"], saved["draftRevision"])
        fresh = Client()
        self.assertEqual(fresh.get("/api/bootstrap").json()["progress"]["lastLesson"], self.lesson["id"])
        self.assertEqual(fresh.get(self.lesson_url).json()["draft"], "")

    def test_lesson_help_never_changes_draft_or_completes_exercise(self):
        self.client.get("/api/bootstrap")
        self.save("a = 1", 0)
        hint = self.post(self.lesson_url + "/help", {"kind": "hint"}).json()
        self.assertEqual(hint["hint"], self.lesson["hints"][0])
        solution = self.post(self.lesson_url + "/help", {"kind": "solution"}).json()
        self.assertEqual(solution["solution"], self.lesson["solution"])
        details = self.client.get(self.lesson_url).json()
        self.assertEqual(details["seenHints"], [hint["hint"]])
        self.assertEqual(details["draft"], "a = 1")
        self.assertTrue(details["solutionSeen"])
        self.assertFalse(details["completed"])

    def test_new_starter_reaches_untouched_work_and_preserves_edited_or_blank_drafts(self):
        self.client.get("/api/bootstrap")
        account = Learner.objects.get()
        state = LessonState.objects.create(learner=account, lesson=self.lesson["id"], draft="# previous starter")
        details = self.client.get(self.lesson_url).json()
        self.assertEqual((details["draft"], details["draftRevision"]), (self.lesson["starter"], 0))
        state.refresh_from_db()
        self.assertEqual(state.draft, self.lesson["starter"])
        for code in ("# my work", ""):
            self.save(code, state.revision)
            state.refresh_from_db()
            details = self.client.get(self.lesson_url).json()
            self.assertGreater(state.revision, 0)
            self.assertEqual(details["draft"], code)
            self.assertEqual(details["lesson"]["starter"], self.lesson["starter"])

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-only-placeholder"})
    @patch("app.execution.runner_call")
    def test_runs_are_owned_and_only_passed_checks_count(self, runner):
        self.client.get("/api/bootstrap")
        learner = Learner.objects.get()
        def run(mode, token):
            runner.return_value = {"id": token}
            self.assertEqual(self.post(self.lesson_url + "/runs", {"mode": mode, "code": "value = 1"}).json()["id"], token)
        run("run", "first-run")
        self.assertNotIn("apiKey", runner.call_args.args[2])
        runner.return_value = {"status": "finished", "output": "example"}
        self.client.get("/api/runs/first-run")
        self.assertFalse(LessonState.objects.get().completed)
        run("live", "live-run")
        self.assertEqual(runner.call_args.args[2]["apiKey"], "test-only-placeholder")
        runner.return_value = {"status": "finished", "output": "secret: test-only-placeholder"}
        self.assertNotIn("test-only-placeholder", self.client.get("/api/runs/live-run").json()["output"])
        run("check", "check-run")
        stranger = Learner.objects.create_user("stranger@example.test", "second course password")
        self.client.force_login(stranger)
        self.assertEqual(self.client.get("/api/runs/check-run").status_code, 404)
        self.assertEqual(self.post("/api/runs/check-run/stop", {}).status_code, 404)
        self.assertEqual(self.client.get("/api/bootstrap").json()["progress"]["completed"], [])
        self.client.force_login(learner)
        runner.return_value = {"status": "passed", "output": "ok"}
        self.assertEqual(self.client.get("/api/bootstrap").json()["progress"]["completed"], [self.lesson["id"]])
        self.client.get("/api/runs/check-run")
        self.assertEqual(ExerciseRun.objects.get(runner_id="check-run").status, "passed")

    @patch("app.execution.runner_call")
    def test_example_uses_course_source_and_leaves_work_and_evidence_intact(self, runner):
        self.client.get("/api/bootstrap")
        saved = self.save("my_unfinished_code = 3", 0).json()
        runner.return_value = {"id": "worked-example"}
        started = self.post(self.lesson_url + "/runs", {"mode": "example"}).json()
        self.assertEqual(started, {"id": "worked-example", "draftRevision": saved["draftRevision"]})
        self.assertEqual(runner.call_args.args[2], {
            "mode": "example", "course": course()["id"], "lesson": self.lesson["id"], "code": self.lesson["example"],
        })
        runner.return_value = {"status": "finished", "output": "Example result"}
        self.assertEqual(self.client.get("/api/runs/worked-example").json()["output"], "Example result")
        self.assertEqual(self.client.get(self.lesson_url).json()["draft"], "my_unfinished_code = 3")
        progress = self.client.get("/api/bootstrap").json()["progress"]
        self.assertFalse(progress["completed"])
        self.assertIsNone(progress["recommendation"])

    def test_open_key_is_optional_and_quiz_pass_is_permanent(self):
        self.client.get("/api/bootstrap")
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            response = self.post(self.lesson_url + "/runs", {"mode": "live", "code": ""})
            self.assertEqual(response.status_code, 409)
        public_questions = self.client.get("/api/quiz").json()["questions"]
        self.assertTrue(all("answer" not in q and "explanation" not in q for q in public_questions))
        self.assertEqual(self.post("/api/quiz", {"answers": {}}).status_code, 400)
        questions = course()["quiz"]["questions"]
        answers = {q["id"]: q["answer"] for q in questions}
        self.assertTrue(self.post("/api/quiz", {"answers": answers}).json()["passed"])
        wrong = {q["id"]: (q["answer"] + 1) % len(q["options"]) for q in questions}
        self.assertFalse(self.post("/api/quiz", {"answers": wrong}).json()["passed"])
        self.assertTrue(self.client.get("/api/bootstrap").json()["progress"]["quizPassed"])
        self.assertEqual(QuizAttempt.objects.count(), 2)

    @patch("app.execution.runner_call")
    def test_practice_suggestion_resolves_after_repair_and_preserves_resume(self, runner):
        self.client.get("/api/bootstrap")
        self.client.get(self.lesson_url)
        self.post(self.lesson_url + "/help", {"kind": "hint"})
        runner.return_value = {"id": "practice-one"}
        self.post(self.lesson_url + "/runs", {"mode": "check", "code": "draft"})
        runner.return_value = {"status": "running", "output": "Working"}
        reopened = self.client.get(self.lesson_url).json()
        self.assertEqual((reopened["activeRunId"], reopened["activeRunMode"]), ("practice-one", "check"))
        runner.return_value = {"status": "failed", "output": "Wrong type"}
        progress = self.client.get("/api/bootstrap").json()["progress"]
        self.assertEqual(progress["recommendation"]["lessonId"], self.lesson["id"])
        runner.return_value = {"id": "practice-two"}
        self.post(self.lesson_url + "/runs", {"mode": "check", "code": "repair"})
        runner.return_value = {"status": "passed", "output": "Passed"}
        progress = self.client.get("/api/bootstrap").json()["progress"]
        self.assertEqual(progress["recommendation"]["lessonId"], "support-preview")
        self.assertEqual(progress["lastLesson"], self.lesson["id"])


class CompletionAfterClosingTabTests(TransactionTestCase):
    @patch("app.execution.runner_call")
    def test_check_is_recorded_without_browser_polling(self, runner):
        lesson = course()["chapters"][0]["lessons"][0]
        learner = Learner.objects.create_user("returning@example.test", "course password")
        self.client.force_login(learner)
        runner.side_effect = [{"id": "closed-tab"}, {"status": "passed", "output": "All checks passed."}]
        started = self.client.post(
            f"/api/lessons/{lesson['id']}/runs", {"mode": "check", "code": lesson["solution"]},
            content_type="application/json",
        )
        self.assertEqual(started.status_code, 200)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if LessonState.objects.filter(learner=learner, completed=True).exists():
                break
            time.sleep(0.05)
        self.assertTrue(LessonState.objects.get(learner=learner).completed)
        self.assertEqual(ExerciseRun.objects.get().status, "passed")
