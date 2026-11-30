from django.db.models import Count, Max, Q
from django.conf import settings

from .models import ExerciseRun, LessonState


def skill_evidence(learner, chapters, course_id=None):
    """Summarize each published task using only this learner's saved work."""
    states = {
        state["lesson"]: state
        for state in LessonState.objects.filter(learner=learner, course=course_id or settings.DEFAULT_COURSE).values(
            "lesson", "completed", "revision", "help_level", "solution_seen", "tutor_help_seen"
        )
    }
    checks = Q(mode="check", status__in=["passed", "failed"])
    passing = Q(mode="check", status="passed")
    summary = {
        row["lesson"]: row
        for row in ExerciseRun.objects.filter(learner=learner, course=course_id or settings.DEFAULT_COURSE).values("lesson").annotate(
            checks=Count("pk", filter=checks),
            last_check=Max("created_at", filter=checks),
            pass_alone=Max("created_at", filter=passing & Q(assisted=False)),
            pass_helped=Max("created_at", filter=passing & Q(assisted=True)),
            previews=Count("pk", filter=Q(mode__in=["run", "live"], status="finished")),
        )
    }
    rows = []
    for chapter in chapters:
        for lesson in chapter["lessons"]:
            state = states.get(lesson["id"], {})
            record = summary.get(lesson["id"], {})
            if record.get("pass_alone"):
                stage = "passed-alone"
            elif record.get("pass_helped"):
                stage = "passed-helped"
            elif state.get("completed"):
                stage = "self-reviewed" if lesson.get("activity", {}).get("type") == "checklist" else "completed"
            elif record.get("checks"):
                stage = "retry"
            elif state.get("revision") or record.get("previews"):
                stage = "practicing"
            elif state.get("help_level") or state.get("solution_seen") or state.get("tutor_help_seen"):
                stage = "reviewed"
            else:
                stage = "unseen"
            rows.append({
                "lessonId": lesson["id"],
                "skill": lesson.get("skill", lesson["title"]),
                "status": stage,
                "checks": record.get("checks", 0),
                "lastCheck": record.get("last_check"),
                "evidenceDate": record.get("pass_alone") or record.get("pass_helped"),
            })
    return rows

