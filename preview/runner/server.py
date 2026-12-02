"""Accept paired browser requests and run exercises inside the local container."""

import contextlib
import ctypes
import hmac
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


PORT = 54897
HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
PRODUCTION_ORIGIN = "https://stackatlas.codefondo.eu"
MAX_BODY = 128 * 1024
MAX_CODE = 16 * 1024
MAX_OUTPUT = 16 * 1024
RUN_TIMEOUT = 12
EXERCISE = Path(__file__).with_name("exercise.py").resolve()


def browser_origin():
    origin = os.environ.get("STACK_ATLAS_PREVIEW_ORIGIN", PRODUCTION_ORIGIN)
    parsed = urlsplit(origin)
    local_http = parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1"}
    if (
        parsed.scheme != "https" and not local_http
        or not parsed.hostname
        or parsed.username is not None
        or origin != f"{parsed.scheme}://{parsed.netloc}"
    ):
        raise ValueError("Set STACK_ATLAS_PREVIEW_ORIGIN to a single HTTPS origin or a localhost development origin.")
    return origin


def run_exercise(code, mode):
    with tempfile.TemporaryDirectory() as workdir, tempfile.TemporaryFile(dir=workdir) as output:
        source = Path(workdir) / "main.py"
        source.write_text(code, encoding="utf-8")
        with subprocess.Popen(
            [sys.executable, "-IBu", str(EXERCISE), mode, str(source), str(MAX_OUTPUT)],
            cwd=workdir,
            env={
                "HOME": workdir,
                "TMPDIR": workdir,
                "OPENBLAS_NUM_THREADS": "1",
                "OMP_NUM_THREADS": "1",
                "MKL_NUM_THREADS": "1",
            },
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        ) as process:
            try:
                return_code = process.wait(timeout=RUN_TIMEOUT)
            except subprocess.TimeoutExpired:
                return {"status": "failed", "output": f"Time limit exceeded ({RUN_TIMEOUT} seconds)."}
            finally:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
        output.seek(0)
        data = output.read(MAX_OUTPUT)
        text = data.decode("utf-8", errors="replace")
        if len(data) == MAX_OUTPUT:
            text += "\n[Output truncated.]"
        status = "passed" if mode == "check" else "finished"
        if return_code != 0:
            status = "failed"
            text = text or "The local Python process stopped before the exercise finished."
        return {"status": status, "output": text}


class CompanionHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(4)

    def log_message(self, format, *args):
        pass

    def _respond(self, status, value=None, preflight=False):
        data = b"" if value is None else json.dumps(value, ensure_ascii=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Vary", "Origin, Access-Control-Request-Method, Access-Control-Request-Headers")
        if data:
            self.send_header("Content-Type", "application/json")
        if self.headers.get("Origin") == self.server.origin and self.headers.get("Host") in HOSTS:
            self.send_header("Access-Control-Allow-Origin", self.server.origin)
            if preflight:
                self.send_header("Access-Control-Allow-Methods", "POST")
                self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.end_headers()
        if data:
            self.wfile.write(data)

    def _trusted_browser(self):
        return (
            self.path == "/run"
            and self.headers.get_all("Origin") == [self.server.origin]
            and self.headers.get("Host") in HOSTS
        )

    def do_GET(self):
        if self.path == "/health" and self.headers.get("Host") in HOSTS:
            self._respond(200, {"status": "ready"})
        else:
            self._respond(404, {"error": "Unknown runner route."})

    def do_OPTIONS(self):
        if (
            self._trusted_browser()
            and self.headers.get("Access-Control-Request-Method") == "POST"
            and all(name.strip().lower() in {"authorization", "content-type"} for name in
                    self.headers.get("Access-Control-Request-Headers", "").split(",") if name.strip())
        ):
            self._respond(204, preflight=True)
        else:
            self._respond(403, {"error": "This site is not allowed to use the local runner."})

    def do_POST(self):
        if self.path != "/run":
            self._respond(404, {"error": "Unknown runner route."})
            return
        if not self._trusted_browser():
            self._respond(403, {"error": "This site is not allowed to use the local runner."})
            return
        header = self.headers.get("Authorization", "").encode("latin-1")
        if not hmac.compare_digest(header, self.server.authorization):
            self._respond(401, {"error": "The pairing code is invalid. Copy the current code from Docker logs."})
            return
        if self.headers.get_content_type() != "application/json" or self.headers.get("Transfer-Encoding"):
            self._respond(415, {"error": "The local runner expects a JSON request."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not 0 < length <= MAX_BODY:
            self._respond(413, {"error": "The exercise request is empty or too large."})
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            code = payload["code"]
            mode = payload["mode"]
            if not isinstance(code, str) or not code.strip() or len(code.encode("utf-8")) > MAX_CODE:
                raise ValueError
            if mode not in ("run", "check"):
                raise ValueError
        except (ValueError, KeyError, TypeError, TimeoutError, RecursionError):
            self._respond(400, {"error": "Send Python source and choose Run or Check."})
            return
        if not self.server.run_lock.acquire(blocking=False):
            self._respond(409, {"error": "The local runner is busy. Try again shortly."})
            return
        try:
            result = run_exercise(code, mode)
        except OSError:
            self._respond(500, {"error": "The local Python process could not start."})
        else:
            self._respond(200, result)
        finally:
            self.server.run_lock.release()


class CompanionServer(ThreadingHTTPServer):
    def __init__(self, address, origin, token):
        self.origin = origin
        self.authorization = f"Bearer {token}".encode("ascii")
        self.run_lock = threading.Lock()
        super().__init__(address, CompanionHandler)


def main():
    # Keep the pairing token out of /proc/<pid>/mem for learner subprocesses.
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(4, 0, 0, 0, 0) != 0:  # PR_SET_DUMPABLE
        raise OSError(ctypes.get_errno(), "Could not protect the runner process.")
    origin = browser_origin()
    token = secrets.token_urlsafe(24)
    with CompanionServer(("0.0.0.0", PORT), origin, token) as server:
        print(f"Pairing code: {token}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
