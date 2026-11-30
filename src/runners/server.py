"""Local runner HTTP service. The app container is its only published client."""

import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from courses.packages import contents, course_paths

def available_paths():
    return course_paths(ROOT / "courses", os.environ.get("INSTALLED_COURSES_DIR"))


COURSES = {slug: contents(path) for slug, path in available_paths().items()}
MAX_ACTIVE = 2
MAX_HISTORY = 128
MAX_CODE = 64 * 1024
MAX_OUTPUT = 32 * 1024
TIME_LIMIT = 25
LIVE_TIME_LIMIT = 60


class RequestError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def preview_data(value, item, mode):
    if value is None:
        return None
    if mode != "run" or not isinstance(value, dict):
        raise RequestError(400, "A custom preview requires a local run.")
    if item.get("previewKind") == "cases":
        args = value.get("args")
        if not isinstance(args, list) or len(args) != len(item["sampleArgs"]) or len(json.dumps(args)) > 16384:
            raise RequestError(400, "Supply a JSON array matching the sample argument count and at most 16 KiB.")
        return {"args": args}
    questions = value.get("questions")
    reply = value.get("reply")
    valid_questions = (
        isinstance(questions, list) and len(questions) <= 12
        and all(isinstance(q, str) and len(q) <= 500 for q in questions)
        and (item.get("multipleQuestions") or len(questions) == 1)
    )
    if not valid_questions or not isinstance(reply, str) or len(reply) > 500:
        raise RequestError(400, "Supply up to 12 questions and a scripted reply, each under 501 characters.")
    return {"questions": questions, "reply": reply}


class Job:
    def __init__(self, course, lesson, code, mode, key, model, preview_input, course_file):
        self.id = uuid.uuid4().hex
        self.status = "running"
        self.mode = mode
        self.output = bytearray()
        self.cases = []
        self.truncated = False
        self.secret = key if mode == "live" else ""
        self.finished = None
        self.lock = threading.Lock()
        self.workspace = tempfile.TemporaryDirectory(prefix="tutorial-")
        location = Path(self.workspace.name)
        try:
            (location / "main.py").write_text(code, encoding="utf-8")
            if preview_input is not None:
                (location / "preview.json").write_text(json.dumps(preview_input), encoding="utf-8")
            child_env = {name: os.environ[name] for name in (
                "PATH", "SystemRoot", "WINDIR", "SSL_CERT_FILE", "SSL_CERT_DIR", "LANG"
            ) if name in os.environ}
            child_env.update(HOME=str(location), TMPDIR=str(location), TMP=str(location), TEMP=str(location))
            if mode == "live":
                child_env.update(OPENAI_API_KEY=key, OPENAI_MODEL=model)
            self.process = subprocess.Popen(
                [sys.executable, "-I", "-B", "-u", "-X", "utf8", str(ROOT / "runners/execute.py"),
                 course, lesson, mode, str(course_file)],
                cwd=location, env=child_env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, start_new_session=os.name == "posix",
            )
        except BaseException:
            self.workspace.cleanup()
            raise
        self.reader = threading.Thread(target=self.read_output, daemon=True)
        self.reader.start()
        threading.Thread(target=self.wait, daemon=True).start()

    def read_output(self):
        with self.process.stdout as stream:
            while chunk := stream.read1(4096):
                with self.lock:
                    remaining = MAX_OUTPUT - len(self.output)
                    self.output.extend(chunk[:remaining])
                    if len(chunk) > remaining:
                        self.truncated = True

    def terminate_tree(self):
        if os.name == "posix":
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        elif self.process.poll() is None:
            self.process.kill()

    def wait(self):
        timed_out = False
        try:
            self.process.wait(timeout=LIVE_TIME_LIMIT if self.mode == "live" else TIME_LIMIT)
        except subprocess.TimeoutExpired:
            timed_out = True
        finally:
            self.terminate_tree()
            self.process.wait()
            self.reader.join(timeout=1)
        verdict = "error"
        cases = []
        try:
            outcome = Path(self.workspace.name, ".outcome.json")
            if self.process.returncode == 0 and outcome.exists() and outcome.stat().st_size < 100:
                value = json.loads(outcome.read_text(encoding="utf-8"))
                allowed = {"passed", "failed"} if self.mode == "check" else {"finished", "error"}
                if value in allowed:
                    verdict = value
            if self.mode == "check" and verdict in ("passed", "failed"):
                report = Path(self.workspace.name, ".check-cases.json")
                if report.is_file() and report.stat().st_size <= 64 * 1024:
                    rows = json.loads(report.read_text(encoding="utf-8"))
                    fields = ("name", "input", "expected", "observed", "action")
                    if isinstance(rows, list):
                        cases = [dict({f: row[f][:280] for f in fields}, passed=row["passed"])
                                 for row in rows[:12] if isinstance(row, dict)
                                 and type(row.get("passed")) is bool
                                 and all(isinstance(row.get(f), str) for f in fields)]
        except (OSError, ValueError, TypeError):
            pass
        try:
            self.workspace.cleanup()
        finally:
            with self.lock:
                if self.status != "stopped":
                    self.status = verdict
                    self.cases = cases
                    if timed_out:
                        self.output.extend(b"\nTime limit reached. Stop long loops or reduce the workload.")
                    elif verdict == "error" and not self.output:
                        self.output.extend(b"Execution ended before a result was produced.")
                if self.secret:
                    self.output = bytearray(self.safe_output().encode("utf-8"))
                    self.secret = ""
                self.finished = time.monotonic()

    def stop(self):
        with self.lock:
            if self.status == "running":
                self.status = "stopped"
                self.terminate_tree()
        return self.snapshot()

    def safe_output(self):
        text = self.output.decode("utf-8", errors="replace")
        if self.secret:
            text = text.replace(self.secret, "[redacted]")
            # A key that straddles a streaming chunk or the output limit must stay private.
            for length in range(min(len(text), len(self.secret) - 1), 0, -1):
                if text.endswith(self.secret[:length]):
                    text = text[:-length]
                    break
        return text

    def snapshot(self):
        with self.lock:
            output = self.safe_output()
            if self.truncated:
                output += "\n[Output limit reached.]"
            return {"id": self.id, "status": self.status, "output": output, "cases": self.cases}


class Jobs:
    def __init__(self):
        self.lock = threading.Lock()
        self.entries = {}

    def start(self, payload):
        lesson = payload.get("lesson")
        mode = payload.get("mode")
        code = payload.get("code")
        course = payload.get("course", "langchain-python")  # Older web clients omit the course.
        course_file = available_paths().get(course) if isinstance(course, str) else None
        if not course_file or not isinstance(lesson, str):
            raise RequestError(400, "Unknown exercise.")
        definition = contents(course_file)
        item = next((row for chapter in definition["chapters"] for row in chapter["lessons"] if row["id"] == lesson), None)
        if not item or definition.get("courseType") == "application":
            raise RequestError(400, "This activity is not a Python exercise.")
        if mode not in ("run", "check", "live", "example") or not isinstance(code, str) or len(code.encode("utf-8")) > MAX_CODE:
            raise RequestError(400, "Supply an execution mode and at most 64 KiB of Python code.")
        if mode == "live":
            if course_file != ROOT / "courses" / course / "course.json":
                raise RequestError(400, "Downloaded courses run with local fixtures.")
            if item.get("previewKind") != "chat":
                raise RequestError(400, "This activity runs with local fixtures.")
        preview_input = preview_data(payload.get("preview"), item, mode)
        key = payload.get("apiKey", "")
        model = payload.get("model") or "gpt-4.1-mini"
        if mode == "live" and not (isinstance(key, str) and 0 < len(key) <= 4096 and
                                   isinstance(model, str) and 0 < len(model) <= 200):
            raise RequestError(400, "Configure the model and API key before starting a live run.")
        with self.lock:
            now = time.monotonic()
            for identifier, job in list(self.entries.items()):
                if job.finished is not None and now - job.finished > 1800:
                    del self.entries[identifier]
            if sum(job.finished is None for job in self.entries.values()) >= MAX_ACTIVE:
                raise RequestError(429, "Two exercises are running. Stop one or retry shortly.")
            if len(self.entries) >= MAX_HISTORY:
                oldest = min((job for job in self.entries.values() if job.finished is not None),
                             key=lambda job: job.finished)
                del self.entries[oldest.id]
            job = Job(course, lesson, code, mode, key, model, preview_input, course_file)
            self.entries[job.id] = job
            return job.id

    def get(self, identifier):
        with self.lock:
            if identifier not in self.entries:
                raise RequestError(404, "The run is unavailable. Start it again.")
            return self.entries[identifier]


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def log_message(self, fmt, *args):
        # Polling is frequent and request bodies can contain the learner's private key.
        pass

    def respond(self, status, payload):
        data = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def dispatch(self, method):
        try:
            if method == "GET" and self.path == "/health":
                return self.respond(200, {"status": "ok"})
            if method == "POST" and self.path == "/runs":
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 450000:
                    raise RequestError(413, "Request size is outside the supported range.")
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise RequestError(400, "Expected a JSON object.")
                return self.respond(201, {"id": self.server.jobs.start(payload)})
            match = re.fullmatch(r"/runs/([0-9a-f]{32})(/stop)?", self.path)
            if match:
                job = self.server.jobs.get(match[1])
                if method == "GET" and not match[2]:
                    return self.respond(200, job.snapshot())
                if method == "POST" and match[2]:
                    return self.respond(200, job.stop())
            raise RequestError(404, "Unknown runner endpoint.")
        except RequestError as error:
            self.respond(error.status, {"error": str(error)})
        except (ValueError, UnicodeError):
            self.respond(400, {"error": "Expected a valid JSON request."})
        except OSError:
            self.respond(503, {"error": "Runner unavailable. Please retry."})

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 8090), Handler)
    server.jobs = Jobs()
    server.serve_forever()
