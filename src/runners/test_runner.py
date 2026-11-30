"""Run with python -m unittest discover -s runners from the src directory."""

import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from server import COURSES, Handler, Jobs, MAX_OUTPUT, RequestError, ThreadingHTTPServer

COURSE = COURSES["langchain-python"]


COURSE_DIR = Path(__file__).resolve().parents[1] / "courses" / "langchain-python"
sys.path.insert(0, str(COURSE_DIR))
from exercises import FUNCTIONS, LearningCheck, check_function


ALTERNATIVES = {
    "inspect-a-message": """def inspect_reply(model, question):
    message = model.invoke(question)
    return (message.__class__.__name__, message.content)
""",
    "a-small-client": """def reply_text(model, question):
    [reply] = model.batch([question])
    return reply.content
""",
    "debug-the-request": """def answer_question(model, question):
    return model.invoke([("human", question)]).content
""",
    "support-preview": """def support_preview(model, question):
    question = question.strip()
    if question:
        return dict(answer=model.invoke(question).content, question=question)
""",
    "transcript-workshop": """def build_transcript(model, questions):
    cleaned = [q.strip() for q in questions if q.strip()]
    return [dict(question=q, answer=model.invoke(q).content) for q in cleaned]
""",
}


class DownloadedLiveGuardTests(unittest.TestCase):
    def test_live_run_requires_the_bundled_course_file(self):
        with TemporaryDirectory() as location:
            path = Path(location) / "course.json"
            path.write_text(json.dumps(COURSE), encoding="utf-8")
            with patch("server.available_paths", return_value={"langchain-python": path}):
                jobs = Jobs()
                payload = {"course": "langchain-python", "lesson": "a-small-client", "mode": "live",
                           "code": "pass", "apiKey": "fixture-credential"}
                with self.assertRaisesRegex(RequestError, "Downloaded courses"):
                    jobs.start(payload)
                self.assertFalse(jobs.entries)


class ContentTests(unittest.TestCase):
    def test_reference_and_alternative_programs_pass(self):
        for lesson in COURSE["chapters"][0]["lessons"]:
            for program in (lesson["solution"], ALTERNATIVES[lesson["id"]]):
                with self.subTest(lesson=lesson["id"]), contextlib.redirect_stdout(io.StringIO()):
                    namespace = {}
                    exec(program, namespace)
                    check_function(lesson["id"], namespace[FUNCTIONS[lesson["id"]]])

    def test_plausible_wrong_programs_fail(self):
        for lesson in COURSE["chapters"][0]["lessons"]:
            with self.subTest(lesson=lesson["id"]), contextlib.redirect_stdout(io.StringIO()):
                def ignore_input(model, question):
                    return model.invoke("What is the price?").content

                with self.assertRaisesRegex(LearningCheck, "Expected human messages"):
                    check_function(lesson["id"], ignore_input)


class HttpRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.http.jobs = Jobs()
        cls.worker = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.worker.start()
        cls.url = "http://127.0.0.1:" + str(cls.http.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.worker.join()
        cls.http.server_close()

    def request(self, path, payload=None):
        body = None if payload is None else json.dumps(payload).encode()
        with urlopen(Request(self.url + path, data=body, headers={"Content-Type": "application/json"}), timeout=5) as res:
            return json.load(res)

    def start(self, code, mode="check", **extra):
        result = self.request("/runs", dict(lesson="a-small-client", mode=mode, code=code, **extra))
        return "/runs/" + result["id"]

    def finish(self, path):
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline:
            result = self.request(path)
            if result["status"] != "running":
                return result
            time.sleep(0.05)
        self.fail("Runner did not publish a result in time")

    def test_check_with_real_model_and_feedback(self):
        result = self.finish(self.start(ALTERNATIVES["a-small-client"]))
        self.assertEqual(result["status"], "passed", result["output"])
        self.assertEqual(len(result["cases"]), 2)
        self.assertTrue(all(row["passed"] for row in result["cases"]))
        bad = self.finish(self.start("def reply_text(model, question): return model.invoke(question)"))
        self.assertEqual(bad["status"], "failed")
        self.assertIn("Received AIMessage", bad["output"])
        self.assertFalse(bad["cases"][0]["passed"])
        self.assertIn("AIMessage", bad["cases"][0]["observed"])
        self.assertIn("return", bad["cases"][0]["action"])

    def test_stop_active_run(self):
        path = self.start("import time\nwhile True: time.sleep(1)", mode="run")
        self.assertEqual(self.request(path + "/stop", {})["status"], "stopped")
        self.assertEqual(self.finish(path)["status"], "stopped")

    def test_custom_preview_passes_inputs_to_learner_function(self):
        custom = {"questions": ["Where is my book?"], "reply": "Next to the window."}
        result = self.finish(self.start(ALTERNATIVES["a-small-client"], "run", preview=custom))
        self.assertEqual(result["status"], "finished")
        self.assertIn("Input: 'Where is my book?'", result["output"])
        self.assertIn("Returned: 'Next to the window.'", result["output"])
        for preview in ({"questions": ["x" * 501], "reply": ""}, {"questions": [], "reply": ""}):
            with self.assertRaises(HTTPError) as error:
                self.start("", "run", preview=preview)
            self.assertEqual(error.exception.code, 400)

    def test_custom_transcript_preview_preserves_whitespace_and_duplicates(self):
        custom = {"questions": [" A? ", "", " A? "], "reply": "Reply."}
        run = self.request("/runs", dict(lesson="transcript-workshop", mode="run",
                                        code=ALTERNATIVES["transcript-workshop"], preview=custom))
        result = self.finish("/runs/" + run["id"])
        self.assertEqual(result["status"], "finished")
        self.assertIn("Input: [' A? ', '', ' A? ']", result["output"])
        self.assertEqual(result["output"].count("'answer': 'Reply.'"), 2)

    def test_run_shows_the_sample_result_described_to_beginners(self):
        for lesson in COURSE["chapters"][0]["lessons"]:
            with self.subTest(activity=lesson["id"]):
                job = self.request("/runs", {"lesson": lesson["id"], "code": lesson["solution"], "mode": "run"})
                result = self.finish("/runs/" + job["id"])
                self.assertEqual(result["status"], "finished", result["output"])
                expected = lesson["inputs"][0].split(" → ", 1)[1]
                self.assertIn("Returned: " + expected, result["output"])

    def test_new_chapter_runs_in_its_course_with_custom_arguments(self):
        lesson = COURSE["chapters"][1]["lessons"][0]
        job = {"course": COURSE["id"], "lesson": lesson["id"], "mode": "run", "code": lesson["solution"],
               "preview": {"args": ["Harbour", "  Is {A} open?"]}}
        receipt = self.request("/runs", job)
        result = self.finish("/runs/" + receipt["id"])
        self.assertEqual(result["status"], "finished", result["output"])
        self.assertIn("'Desk: Harbour'", result["output"])
        self.assertIn("['human', '  Is {A} open?']", result["output"])
        for changes in ({"course": "unknown-course"}, {"preview": {"args": ["only-one-argument"]}},
                        {"mode": "live", "preview": None, "apiKey": "unused"}):
            with self.assertRaises(HTTPError) as error:
                self.request("/runs", {**job, **changes})
            self.assertEqual(error.exception.code, 400)

    def test_offline_mode_has_no_provider_key_and_limits_output(self):
        result = self.finish(self.start(
            "import os\nprint('key=' + str(os.getenv('OPENAI_API_KEY')))\nprint('x' * 80000)",
            mode="run", apiKey="test-ignored-key",
        ))
        self.assertEqual(result["status"], "finished", result["output"][:100])
        self.assertIn("key=None", result["output"])
        self.assertIn("[Output limit reached.]", result["output"])
        self.assertLess(len(result["output"]), MAX_OUTPUT + 100)

    def test_live_error_redacts_key(self):
        key = "test-secret-for-no-provider-call"
        result = self.finish(self.start(
            "import os\nraise RuntimeError(os.environ['OPENAI_API_KEY'])", mode="live", apiKey=key
        ))
        self.assertEqual(result["status"], "error")
        self.assertIn("[redacted]", result["output"])
        self.assertNotIn(key, result["output"])

    def test_missing_live_key(self):
        with self.assertRaises(HTTPError) as error:
            self.start("", mode="live")
        self.assertEqual(error.exception.code, 400)

    def test_worked_example_executes_only_the_example(self):
        lesson = COURSE["chapters"][0]["lessons"][0]
        result = self.request("/runs", {"lesson": lesson["id"], "mode": "example", "code": lesson["example"]})
        outcome = self.finish("/runs/" + result["id"])
        self.assertEqual(outcome["status"], "finished", outcome["output"])
        self.assertEqual(outcome["output"].strip().splitlines(), ["AIMessage", "Gate C opens at noon."])


if __name__ == "__main__":
    unittest.main()
