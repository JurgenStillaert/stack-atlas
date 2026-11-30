from django.db import transaction

from .course import course, get_lesson
from .http import ApiError, body, endpoint
from .models import LessonNote


def serialize(note, lesson):
    return {
        "lessonId": lesson["id"], "title": lesson["title"],
        "text": note.text if note else "", "revision": note.revision if note else 0,
        "updatedAt": note.updated_at.isoformat() if note else None,
    }


@endpoint("GET")
def index(request, course_id=None):
    course_id = course(course_id)["id"]
    notes = LessonNote.objects.filter(learner=request.user, course=course_id).exclude(text="").order_by("-updated_at")
    entries = []
    for note in notes:
        lesson = get_lesson(note.lesson, course_id)
        if lesson:
            entries.append(serialize(note, lesson))
    return {"notes": entries}


@endpoint("GET", "PUT")
def entry(request, lesson_id, course_id=None):
    course_id = course(course_id)["id"]
    lesson = get_lesson(lesson_id, course_id)
    if lesson is None:
        raise ApiError("Unknown lesson.", 404)
    query = LessonNote.objects.filter(learner=request.user, course=course_id, lesson=lesson_id)
    if request.method == "GET":
        return serialize(query.first(), lesson)

    payload = body(request)
    text, revision = payload.get("text"), payload.get("baseRevision")
    if not isinstance(text, str) or len(text) > 4000 or type(revision) is not int or revision < 0:
        raise ApiError("Send a note of up to 4,000 characters and its saved revision.")
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        raise ApiError("This note contains invalid text.") from None

    with transaction.atomic():
        note = query.select_for_update().first()
        if (note.text if note else "") == text:
            return serialize(note, lesson)
        if (note.revision if note else 0) != revision:
            raise ApiError("Another tab saved a newer note. Review it before saving.", 409,
                           latest=serialize(note, lesson))
        if note is None:
            note = LessonNote(learner=request.user, course=course_id, lesson=lesson_id)
        note.text = text
        note.revision += 1
        note.save()
        return serialize(note, lesson)
