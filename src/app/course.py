from django.conf import settings
from courses.packages import contents, course_paths

from .http import ApiError


def catalog():
    paths = course_paths(settings.COURSES_DIR, settings.INSTALLED_COURSES_DIR)
    return {slug: contents(path) for slug, path in paths.items()}


def uses_bundled_definition(course_id):
    paths = course_paths(settings.COURSES_DIR, settings.INSTALLED_COURSES_DIR)
    return paths.get(course_id) == settings.COURSES_DIR / course_id / "course.json"


def course(course_id=None):
    try:
        return catalog()[course_id or settings.DEFAULT_COURSE]
    except KeyError:
        raise ApiError("This course could not be found.", 404) from None


def assessments(content, chapter):
    for kind in ("quiz", "review"):
        assessment = chapter.get(kind)
        if kind == "quiz" and not assessment and chapter is content["chapters"][0]:
            assessment = content.get("quiz")
        if assessment:
            assessment_id = chapter["id"] if kind == "quiz" else chapter["id"] + "-review"
            title = assessment.get("title") or "Chapter quiz"
            if kind == "review" and not assessment.get("title"):
                end = content["chapters"].index(chapter) + 1
                title = f"Review of chapters {max(1, end - 4)}–{end}"
            yield {"id": assessment_id, "title": title, "kind": kind}, assessment


def summary(content=None):
    content = content or course()
    chapters = []
    for chapter in content["chapters"]:
        chapters.append({
            **{key: chapter[key] for key in ("id", "title", "level", "outcome", "introduction") if key in chapter},
            "assessments": [info for info, _ in assessments(content, chapter)],
            "lessons": [
                {key: lesson[key] for key in ("id", "title", "kind", "objective", "skill") if key in lesson}
                for lesson in chapter["lessons"]
            ],
        })
    fields = ("id", "title", "description", "introduction", "learningPath", "prerequisites",
              "runtime", "verifiedOn", "testedWith", "readiness")
    return {key: content[key] for key in fields if key in content} | {"chapters": chapters}


def get_lesson(lesson_id, course_id=None):
    for chapter in course(course_id)["chapters"]:
        for lesson in chapter["lessons"]:
            if lesson["id"] == lesson_id:
                return lesson
    return None


def public_lesson(lesson):
    fields = ("id", "title", "kind", "objective", "explanation", "example", "exampleExplanation",
              "task", "taskSteps", "expectedResult", "source", "starter", "editorPlaceholder",
              "criteria", "inputs", "rubric", "previewKind", "multipleQuestions", "sampleArgs", "samplePreview",
              "prediction", "changeRequest")
    response = {key: lesson[key] for key in fields if key in lesson} | {"hintCount": len(lesson["hints"])}
    if "activity" in lesson:
        activity = lesson["activity"]
        response["activity"] = {key: activity[key] for key in ("type", "application", "starterFile", "starterAsset", "criteria") if key in activity}
    return response
