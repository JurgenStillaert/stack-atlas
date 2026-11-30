import json
import os
import re
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.db import OperationalError, close_old_connections, transaction

from .course import uses_bundled_definition
from .http import ApiError
from .models import ExerciseRun, LessonState


def runner_call(path, method="GET", payload=None, timeout=4):
    data = None if payload is None else json.dumps(payload).encode()
    request = Request(f"{settings.RUNNER_URL}{path}", method=method, data=data,
                      headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=timeout) as response:
            value = json.load(response)
        if not isinstance(value, dict):
            raise ValueError("Invalid response")
        return value
    except HTTPError as exc:
        if exc.code == 400:
            raise ApiError("Check the input length and number of questions, then run again.", 400) from exc
        if exc.code == 404:
            raise ApiError("The runner restarted and this run is no longer available. Run the exercise again.", 404) from exc
        if exc.code in (409, 429, 503):
            raise ApiError("The Python runner is busy. Try again shortly.", 503) from exc
        raise ApiError("The Python runner could not accept this request.", 502) from exc
    except (OSError, URLError, ValueError) as exc:
        raise ApiError("The Python runner is unavailable. Check its connection and try again.", 503) from exc


def start_run(learner, state, code, mode, preview_input=None):
    payload = {"course": state.course, "lesson": state.lesson, "mode": mode, "code": code}
    if preview_input is not None:
        payload["preview"] = preview_input
    if mode == "live":
        if not uses_bundled_definition(state.course):
            raise ApiError("Downloaded courses run with local fixtures. Use the lesson tutor for AI questions.", 409)
        key = os.getenv("OPENAI_API_KEY", "").strip()
        if not key:
            raise ApiError("Configure OPENAI_API_KEY and recreate the web container to run a live model.", 409)
        payload.update(apiKey=key, model=os.getenv("OPENAI_MODEL") or "gpt-4.1-mini")
    result = runner_call("/runs", "POST", payload)
    run_id = result.get("id")
    if not isinstance(run_id, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", run_id):
        raise ApiError("The runner did not return a valid run ID.", 502)
    run = ExerciseRun.objects.create(
        learner=learner, course=state.course, lesson=state.lesson, runner_id=run_id, mode=mode,
        assisted=bool(state.help_level or state.solution_seen or state.tutor_help_seen), submitted_code=code,
    )
    if mode == "check":
        # A completed check must still reach SQLite when the learner closes their browser.
        transaction.on_commit(lambda: threading.Thread(
            target=record_finished_check, args=(run.pk,), daemon=True,
        ).start())
    return run


def record_finished_check(run_pk):
    close_old_connections()
    try:
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            time.sleep(1)
            try:
                run = ExerciseRun.objects.get(pk=run_pk)
                if sync_run(run).status != "running":
                    return
            except ExerciseRun.DoesNotExist:
                return
            except (ApiError, OperationalError):
                continue
    finally:
        close_old_connections()


def sync_run(run, stop=False, timeout=4):
    if run.status != "running":
        return run
    path = f"/runs/{run.runner_id}"
    try:
        result = runner_call(path + "/stop" if stop else path, "POST" if stop else "GET", timeout=timeout)
    except ApiError as exc:
        if exc.status != 404:
            raise
        result = {"status": "error", "output": str(exc)}
    status, output = result.get("status"), result.get("output", "")
    if status not in ("running", "passed", "failed", "finished", "stopped", "error") or not isinstance(output, str):
        raise ApiError("The Python runner returned an unreadable result.", 502)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if api_key:
        output = output.replace(api_key, "[redacted]")
    output = output[:128 * 1024]
    if status == "running":
        run.output = output
        return run
    with transaction.atomic():
        cases = result.get("cases", []) if run.mode == "check" else []
        updated = ExerciseRun.objects.filter(pk=run.pk, status="running").update(
            status=status, output=output, case_results=cases,
        )
        if updated and run.mode == "check" and status == "passed":
            LessonState.objects.filter(learner_id=run.learner_id, course=run.course, lesson=run.lesson).update(completed=True)
    run.refresh_from_db()
    return run


def reconcile(learner, course_id, lesson=None):
    active = ExerciseRun.objects.filter(learner=learner, course=course_id, status="running")
    if lesson:
        active = active.filter(lesson=lesson)
    for run in active.order_by("created_at")[:8]:
        try:
            sync_run(run, timeout=1)
        except ApiError:
            break


def serialized_run(run):
    return {"id": run.runner_id, "status": run.status, "output": run.output, "cases": run.case_results}
