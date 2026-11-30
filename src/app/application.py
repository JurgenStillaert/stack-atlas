"""Local grading for application exercises, using the saved file as evidence."""
import csv
import io
from collections import Counter
from uuid import uuid4

from django.db import transaction

from .http import ApiError, body, endpoint
from .models import ExerciseRun
from .views import lesson_state, material


def grade_csv(text, reference):
    if not isinstance(text, str):
        raise ApiError("Choose an exported CSV file.")
    text = text.lstrip("\ufeff")
    if not text.strip():
        raise ApiError("Choose an exported CSV file.")
    if len(text) > 131072 or "\x00" in text:
        raise ApiError("Choose a UTF-8 CSV up to 128 KiB.")
    expected = [tuple(str(cell) for cell in row) for row in reference["rows"]]
    try:
        header = text.splitlines()[0]
        delimiter = next((char for char in (",", ";", "\t")
                          if tuple(next(csv.reader([header], delimiter=char))) == expected[0]), ",")
        rows = [tuple(row) for row in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True) if row]
    except (csv.Error, StopIteration):
        raise ApiError("The file could not be read. Export it as UTF-8 Text CSV.") from None
    if not rows:
        raise ApiError("This file contains no rows.")
    header_ok = rows[0] == expected[0]
    records_ok = Counter(rows[1:]) == Counter(expected[1:])
    order_ok = rows[1:] == expected[1:]
    return [
        {"label": "Column headings", "passed": header_ok, "detail": "Expected " + ", ".join(expected[0]) + "."},
        {"label": "Complete records", "passed": records_ok,
         "detail": f"Expected {len(expected) - 1} complete data rows. Found {len(rows) - 1}. Compare each row with the source records."},
        {"label": "Row order", "passed": order_ok,
         "detail": "Compare the sort order with the task criteria."},
    ]


@endpoint("POST")
def submit_activity(request, lesson_id, course_id=None):
    lesson = material(lesson_id, course_id)
    activity = lesson.get("activity", {})
    payload = body(request)
    if activity.get("type") == "csv-table":
        results = grade_csv(payload.get("text"), activity["referenceFile"])
        passed = all(item["passed"] for item in results)
    elif activity.get("type") == "checklist":
        flags = payload.get("checked")
        criteria = activity["criteria"]
        if not isinstance(flags, list) or len(flags) != len(criteria) or not criteria or not all(x is True for x in flags):
            raise ApiError("Review each criterion in the application before recording completion.")
        results, passed = [], True
    else:
        raise ApiError("This lesson has no file or self-review activity.", 404)
    with transaction.atomic():
        state = lesson_state(request.user, lesson, course_id)
        if activity["type"] == "csv-table":
            ExerciseRun.objects.create(
                learner=request.user, course=state.course, lesson=lesson_id, runner_id="file-" + uuid4().hex,
                mode="check", status="passed" if passed else "failed", case_results=results,
                submitted_code="", assisted=bool(state.help_level or state.solution_seen or state.tutor_help_seen),
            )
        if passed and not state.completed:
            state.completed = True
            state.save(update_fields=["completed"])
    return {"passed": passed, "completed": state.completed, "results": results}
