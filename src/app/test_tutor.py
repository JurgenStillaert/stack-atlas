import json
import os
from unittest.mock import patch

from django.test import Client, TestCase

from .course import course
from .models import ExerciseRun, Learner, LessonState


@patch.dict(os.environ, {"OPENAI_API_KEY": ""})
class TutorTests(TestCase):
    def setUp(self):
        self.lesson = course()["chapters"][0]["lessons"][0]
        self.url = f"/api/lessons/{self.lesson['id']}/tutor"
        self.learner = Learner.objects.create_user("tutor-learner@example.test", "local-password")
        self.client.force_login(self.learner)

    def ask(self, level, **payload):
        return self.client.post(self.url, {"level": level, **payload}, content_type="application/json")

    @patch("app.tutor.HTTPSConnection")
    def test_csrf_and_validation_before_provider(self, connect):
        strict = Client(enforce_csrf_checks=True)
        self.assertEqual(strict.post(self.url, {"level": "solution"}, content_type="application/json").status_code, 403)
        for data in [{"level": "other"}, {"level": "question"}, {"level": "hint", "question": "x" * 2001},
                     {"level": "hint", "history": [{"role": "system", "content": "invalid"}]},
                     {"level": "hint", "code": "x" * 12001}]:
            with self.subTest(data_keys=list(data)):
                self.assertEqual(self.ask(**data).status_code, 400)
        self.assertEqual(self.client.post("/api/lessons/missing/tutor", {}, content_type="application/json").status_code, 404)
        self.assertFalse(LessonState.objects.exists())
        connect.assert_not_called()

    @patch("app.tutor.HTTPSConnection")
    def test_offline_ladder_tracks_help_without_editing_or_completing(self, connect):
        self.assertEqual(self.ask("question", question="What is a message?").status_code, 409)
        self.assertFalse(LessonState.objects.exists())
        hint = self.ask("hint").json()
        self.assertEqual((hint["source"], hint["answer"]), ("course", self.lesson["hints"][0]))
        self.assertNotIn("solution", hint)
        guided = self.ask("guide").json()
        self.assertIn(self.lesson["hints"][-1], guided["answer"])
        state = LessonState.objects.get(learner=self.learner)
        self.assertTrue(state.tutor_help_seen)
        self.assertEqual(state.help_level, 0)
        self.assertFalse(state.solution_seen)
        self.assertEqual(self.client.get("/api/bootstrap").json()["progress"]["skills"][0]["status"], "reviewed")
        with patch.dict(os.environ, {"OPENAI_API_KEY": "mock-only-credential"}):
            full = self.ask("solution").json()
        self.assertEqual((full["source"], full["solution"]), ("course", self.lesson["solution"]))
        state.refresh_from_db()
        self.assertTrue(state.solution_seen)
        self.assertFalse(state.completed)
        self.assertEqual((state.draft, state.revision), (self.lesson["starter"], 0))
        connect.assert_not_called()

    @patch("app.execution.runner_call", return_value={"id": "test-tutored-check"})
    @patch("app.tutor.HTTPSConnection")
    def test_question_uses_current_lesson_optional_code_and_bounded_chat(self, connect, runner):
        connection = connect.return_value
        upstream = connection.getresponse.return_value
        upstream.status = 200
        upstream.read.return_value = json.dumps({"output": [{"type": "reasoning"}, {
            "type": "message", "content": [{"type": "output_text", "text": "Compare the returned message and its content."}]
        }]}).encode()
        with patch.dict(os.environ, {"OPENAI_API_KEY": "mock-only-credential", "OPENAI_MODEL": "fixture-model"}):
            question = "How do I access the content?"
            history = [{"role": "assistant", "content": "Which value do you return?"}]
            reply = self.ask("question", question=question, code="print(reply)", history=history).json()
        self.assertEqual(reply, {"level": "question", "source": "openai", "answer": "Compare the returned message and its content."})
        method, path, raw, headers = connection.request.call_args.args
        self.assertEqual((method, path), ("POST", "/v1/responses"))
        self.assertEqual(headers["Authorization"], "Bearer mock-only-credential")
        payload = json.loads(raw)
        self.assertFalse(payload["store"])
        self.assertEqual(payload["model"], "fixture-model")
        context = json.loads(payload["input"])
        self.assertEqual(context["lesson"]["source"], self.lesson["source"])
        self.assertNotIn("solution", context["lesson"])
        self.assertEqual((context["learner_draft"], context["conversation"], context["question"]), ("print(reply)", history, question))
        self.assertNotIn("mock-only-credential", payload["input"])
        self.client.post(self.url.replace("/tutor", "/runs"), {"code": "", "mode": "check"}, content_type="application/json")
        self.assertTrue(ExerciseRun.objects.get().assisted)
        self.assertEqual(runner.call_count, 1)

    @patch("app.tutor.HTTPSConnection")
    def test_provider_failure_is_safe_and_only_supplied_guidance_counts(self, connect):
        connection = connect.return_value
        upstream = connection.getresponse.return_value
        upstream.status = 429
        upstream.read.return_value = b'{"error": "sensitive upstream diagnostics"}'
        with patch.dict(os.environ, {"OPENAI_API_KEY": "mock-only-credential"}):
            refused = self.ask("question", question="What is the message?")
            self.assertEqual(refused.status_code, 429)
            self.assertNotIn("sensitive", refused.json()["error"])
            self.assertFalse(LessonState.objects.exists())
            fallback = self.ask("hint").json()
            self.assertEqual(fallback["source"], "course")
            self.assertIn("usage limit", fallback["notice"])
            connection.request.side_effect = TimeoutError("sensitive network details")
            self.assertEqual(self.ask("question", question="What is a message?").status_code, 503)
        self.assertTrue(LessonState.objects.get().tutor_help_seen)
