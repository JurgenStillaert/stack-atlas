"""Smoke tests for an already running local preview (python test_companion.py)."""

import json
import re
import subprocess
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen


ORIGIN = "https://stackatlas.codefondo.eu"
BASE = "http://127.0.0.1:54897"
SOLUTION = """import torch

def mean_squared_error(predictions, targets):
    return ((predictions - targets) ** 2).mean()
"""


def call(method, route="/run", fields=None, **headers):
    data = None if fields is None else json.dumps(fields).encode()
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = Request(BASE + route, method=method, data=data, headers=headers)
    try:
        response = urlopen(request, timeout=16)
    except HTTPError as error:
        response = error
    with response:
        body = response.read()
        return response.status, response.headers, json.loads(body) if body else None


class CompanionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        logs = subprocess.check_output(["docker", "compose", "logs", "--no-color", "runner"], text=True)
        codes = re.findall(r"Pairing code: ([A-Za-z0-9_-]+)", logs)
        if not codes:
            raise RuntimeError("Start the runner with docker compose up --build -d --wait first.")
        cls.headers = {"Origin": ORIGIN, "Authorization": f"Bearer {codes[-1]}"}

    def test_preflight_is_limited_to_the_configured_origin(self):
        preflight = {
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        }
        status, headers, _ = call("OPTIONS", Origin=ORIGIN, **preflight)
        self.assertEqual(status, 204)
        self.assertEqual(headers["Access-Control-Allow-Origin"], ORIGIN)
        self.assertEqual(headers["Access-Control-Allow-Headers"], "Authorization, Content-Type")
        status, headers, _ = call("OPTIONS", Origin="https://another.example", **preflight)
        self.assertEqual(status, 403)
        self.assertIsNone(headers["Access-Control-Allow-Origin"])

    def test_requests_require_origin_and_pairing_code(self):
        fields = {"mode": "run", "code": SOLUTION}
        self.assertEqual(call("POST", fields=fields, Origin=ORIGIN)[0], 401)
        self.assertEqual(call("POST", fields=fields, Authorization=self.headers["Authorization"])[0], 403)

    def test_native_pytorch_run_and_autograd_check(self):
        status, _, info = call("POST", fields={"mode": "run", "code": SOLUTION}, **self.headers)
        self.assertEqual(status, 200, info)
        self.assertEqual(info["status"], "finished", info)
        self.assertIn("PyTorch", info["output"])
        self.assertIn("3.333", info["output"])

        status, _, info = call("POST", fields={"mode": "check", "code": SOLUTION}, **self.headers)
        self.assertEqual(status, 200, info)
        self.assertEqual(info["status"], "passed", info)
        self.assertIn("autograd", info["output"])

    def test_wrong_solution_and_network_access_fail(self):
        wrong = "def mean_squared_error(predictions, targets):\n    return predictions.mean()"
        status, _, info = call("POST", fields={"mode": "check", "code": wrong}, **self.headers)
        self.assertEqual(status, 200)
        self.assertEqual(info["status"], "failed")
        self.assertIn("Average the squared errors", info["output"])

        status, _, info = call("POST", fields={"mode": "run", "code": "import socket\nsocket.socket()"}, **self.headers)
        self.assertEqual(status, 200)
        self.assertEqual(info["status"], "failed")
        self.assertIn("PermissionError", info["output"])


if __name__ == "__main__":
    unittest.main()
