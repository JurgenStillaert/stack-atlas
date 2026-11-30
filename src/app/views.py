import os

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, HttpResponseNotFound, JsonResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from django.views.decorators.http import require_safe

from .course import assessments, catalog, course, get_lesson, public_lesson, summary, uses_bundled_definition
from .evidence import skill_evidence
from .execution import reconcile, serialized_run, start_run, sync_run
from .http import ApiError, body, endpoint, source_code
from .models import ExerciseRun, Learner, LessonState, QuizAttempt
from .local_profile import SESSION_PROFILE, available_profiles


def csrf_failure(request, reason=""):
    return JsonResponse({"error": "Your session token has changed. Refresh the page and try again."}, status=403)


@require_safe
def health(request):
    return JsonResponse({"status": "ok"})


@require_safe
def shell(request):
    index = settings.FRONTEND_DIR / "index.html"
    if not index.is_file():
        return HttpResponseNotFound("The frontend build is unavailable.")
    response = FileResponse(index.open("rb"), content_type="text/html; charset=utf-8")
    response["Cache-Control"] = "no-cache"
    return response


def practice_recommendation(learner, content):
    lessons = [item for chapter in content["chapters"] for item in chapter["lessons"]]
    by_id = {item["id"]: item for item in lessons}
    recent = ExerciseRun.objects.filter(
        learner=learner, course=content["id"], mode="check", status__in=["passed", "failed"],
    ).order_by("-created_at").values("lesson", "status", "assisted")[:30]
    latest = {}
    for attempt in recent:
        if attempt["lesson"] in by_id:
            latest.setdefault(attempt["lesson"], attempt)
    for lesson_id, attempt in latest.items():
        if attempt["status"] == "failed":
            focus = by_id[lesson_id].get("practiceFocus", "Rerun the exercise and inspect the first failed check.")
            return {"lessonId": lesson_id, "reason": "Your last check on this exercise found a mismatch. " + focus}

    assisted = next((item["lesson"] for item in latest.values() if item["assisted"]), None)
    if assisted is None:
        return None
    used = LessonState.objects.filter(learner=learner, course=content["id"]).filter(
        Q(completed=True) | Q(solution_seen=True) | Q(help_level__gt=0) | Q(tutor_help_seen=True)
    ).values_list("lesson", flat=True)
    used_ids = set(used)
    chapter = next(ch for ch in content["chapters"] if any(item["id"] == assisted for item in ch["lessons"]))
    for lesson in chapter["lessons"]:
        is_transfer_task = lesson.get("transfer") or lesson["kind"] in ("assignment", "project", "revision")
        if is_transfer_task and lesson["id"] not in used_ids:
            return {"lessonId": lesson["id"], "reason": (
                "You passed an exercise with help. Try the same skills on a fresh brief. "
                + lesson.get("practiceFocus", "")
            ).strip()}
    return None


def boot_data(request, course_id=None):
    content = course(course_id)
    reconcile(request.user, content["id"])
    user = {"id": request.user.pk, "email": request.user.email}
    states = LessonState.objects.filter(learner=request.user, course=content["id"])
    passed = [
        chapter if kind == "quiz" else chapter + "-review"
        for chapter, kind in QuizAttempt.objects.filter(learner=request.user, course=content["id"], passed=True)
        .values_list("chapter", "kind").distinct()
    ]
    progress = {
        "completed": list(states.filter(completed=True).values_list("lesson", flat=True)),
        "lastLesson": states.order_by("-opened_at", "-pk").values_list("lesson", flat=True).first(),
        "quizPassed": bool(content["chapters"] and content["chapters"][0]["id"] in passed),
        "passedQuizzes": passed,
        "recommendation": practice_recommendation(request.user, content),
        "skills": skill_evidence(request.user, content["chapters"], content["id"]),
    }
    return {"user": user, "profiles": available_profiles(), "csrfToken": get_token(request), "course": summary(content), "progress": progress,
            "catalog": [{"id": item["id"], "title": item["title"]} for item in catalog().values()],
            "liveExercisesAllowed": uses_bundled_definition(content["id"]),
            "liveAvailable": bool(os.getenv("OPENAI_API_KEY", "").strip())}


@endpoint("GET")
def bootstrap(request, course_id=None):
    return boot_data(request, course_id)


@endpoint("POST")
def select_profile(request):
    profile_id = body(request).get("profileId")
    if type(profile_id) is not int or not Learner.objects.filter(pk=profile_id).exists():
        raise ApiError("This local profile could not be found.", 404)
    request.session[SESSION_PROFILE] = profile_id
    return {"selected": profile_id}


def material(lesson_id, course_id=None):
    lesson = get_lesson(lesson_id, course_id)
    if lesson is None:
        raise ApiError("This lesson could not be found.", 404)
    return lesson


def lesson_state(learner, lesson, course_id=None):
    starter = lesson.get("starter", "")
    state, _ = LessonState.objects.get_or_create(
        learner=learner, course=course_id or settings.DEFAULT_COURSE, lesson=lesson["id"], defaults={"draft": starter},
    )
    if state.revision == 0 and state.draft != starter:
        # Revision zero is the untouched seed. An edit in another tab wins this race.
        LessonState.objects.filter(pk=state.pk, revision=0).update(draft=starter)
        state.refresh_from_db()
    return state


@endpoint("GET")
def lesson_detail(request, lesson_id, course_id=None):
    course_id = course_id or settings.DEFAULT_COURSE
    lesson = material(lesson_id, course_id)
    reconcile(request.user, course_id, lesson_id)
    state = lesson_state(request.user, lesson, course_id)
    state.opened_at = timezone.now()
    state.save(update_fields=["opened_at"])
    active = ExerciseRun.objects.filter(learner=request.user, course=course_id, lesson=lesson_id, status="running").order_by("-pk").first()
    baseline = None
    previous_id = lesson.get("previousLesson")
    if previous_id:
        previous = material(previous_id, course_id)
        previous_state = LessonState.objects.filter(learner=request.user, course=course_id, lesson=previous_id).first()
        baseline = {"id": previous_id, "title": previous["title"], "draft": previous_state.draft if previous_state else ""}
    return {
        "lesson": public_lesson(lesson), "draft": state.draft, "draftRevision": state.revision,
        "completed": state.completed, "helpLevel": state.help_level, "solutionSeen": state.solution_seen,
        "seenHints": lesson["hints"][:state.help_level],
        "previousRelease": baseline,
        "activeRunId": active.runner_id if active else None, "activeRunMode": active.mode if active else None,
    }


def save_code(state, code, base_revision=None):
    if state.draft == code:
        return
    if base_revision is not None and (type(base_revision) is not int or base_revision != state.revision):
        raise ApiError("A newer draft was saved in another tab. Reload before saving more changes.",
                       409, draftRevision=state.revision)
    state.draft = code
    state.revision += 1
    state.save(update_fields=["draft", "revision"])


@endpoint("PUT")
def draft(request, lesson_id, course_id=None):
    lesson = material(lesson_id, course_id)
    payload = body(request)
    code = source_code(payload)
    with transaction.atomic():
        state = lesson_state(request.user, lesson, course_id)
        save_code(state, code, payload.get("baseRevision"))
    return {"saved": True, "draftRevision": state.revision}


@endpoint("POST")
def help_view(request, lesson_id, course_id=None):
    lesson = material(lesson_id, course_id)
    kind = body(request).get("kind")
    with transaction.atomic():
        state = lesson_state(request.user, lesson, course_id)
        if kind == "solution":
            state.solution_seen = True
            state.save(update_fields=["solution_seen"])
            activity = lesson.get("activity", {})
            return {"solution": lesson["solution"],
                    **{key: activity[key] for key in ("referenceFile", "referenceAsset") if key in activity}}
        if kind != "hint" or not lesson["hints"]:
            raise ApiError("Choose an available hint or solution.")
        state.help_level = min(state.help_level + 1, len(lesson["hints"]))
        state.save(update_fields=["help_level"])
        return {"hint": lesson["hints"][state.help_level - 1], "helpLevel": state.help_level}


@endpoint("POST")
def new_run(request, lesson_id, course_id=None):
    lesson = material(lesson_id, course_id)
    if lesson.get("activity"):
        raise ApiError("Open the exercise in its application and submit the activity instead.")
    payload = body(request)
    mode = payload.get("mode")
    if mode not in ("run", "check", "live", "example"):
        raise ApiError("Choose Run, Run example, Check exercise, or Run with live model.")
    if mode == "live" and lesson.get("previewKind") != "chat":
        raise ApiError("This exercise uses local fixtures.")
    code = lesson["example"] if mode == "example" else source_code(payload)
    with transaction.atomic():
        state = lesson_state(request.user, lesson, course_id)
        if mode != "example":
            save_code(state, code, payload.get("baseRevision"))
    preview_input = payload.get("preview")
    if preview_input is not None and mode != "run":
        raise ApiError("Custom input is available for local previews only.")
    run = start_run(request.user, state, code, mode, preview_input)
    return {"id": run.runner_id, "draftRevision": state.revision}


def owned_run(learner, run_id):
    try:
        return ExerciseRun.objects.get(learner=learner, runner_id=run_id)
    except ExerciseRun.DoesNotExist:
        raise ApiError("This run could not be found.", 404) from None


@endpoint("GET")
def run_detail(request, run_id):
    return serialized_run(sync_run(owned_run(request.user, run_id)))


@endpoint("POST")
def stop_run(request, run_id):
    return serialized_run(sync_run(owned_run(request.user, run_id), stop=True))


@endpoint("GET", "POST")
def quiz(request, course_id=None, assessment_id=None):
    content = course(course_id)
    if assessment_id is None and content["chapters"]:
        assessment_id = content["chapters"][0]["id"]
    match = next(((chapter, info, value)
                  for chapter in content["chapters"] for info, value in assessments(content, chapter)
                  if info["id"] == assessment_id), None)
    if not match:
        raise ApiError("This assessment could not be found.", 404)
    chapter, info, assessment = match
    questions = assessment["questions"]
    if request.method == "GET":
        return {"questions": [{k: q[k] for k in ("id", "prompt", "options", "skill", "practiceLesson") if k in q}
                              for q in questions],
                "passMark": assessment["passMark"], "chapterId": chapter["id"], **info}
    answers = body(request).get("answers")
    if not isinstance(answers, dict) or set(answers) != {q["id"] for q in questions}:
        raise ApiError("Answer every question before checking the quiz.")
    feedback = []
    for question in questions:
        answer = answers[question["id"]]
        if type(answer) is not int or not 0 <= answer < len(question["options"]):
            raise ApiError("Choose an available answer for each question.")
        selected_feedback = question.get("feedback")
        explanation = selected_feedback[answer] if isinstance(selected_feedback, list) else question["explanation"]
        feedback.append({"id": question["id"], "correct": answer == question["answer"], "explanation": explanation})
    score = sum(item["correct"] for item in feedback)
    passed = score >= assessment["passMark"]
    QuizAttempt.objects.create(learner=request.user, course=content["id"], chapter=chapter["id"],
                               kind=info["kind"], score=score, passed=passed, answers=answers)
    return {"score": score, "total": len(questions), "passed": passed, "feedback": feedback}
