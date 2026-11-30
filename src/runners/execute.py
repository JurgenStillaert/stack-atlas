"""Run one learner submission inside its temporary working directory."""

import json
import os
from pathlib import Path
import runpy
import sys
import traceback


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from courses import read_course
from runners.grading import grade


def chat_exercise(item, function, mode, custom):
    from exercises import LearningCheck, check_function, preview

    if mode == "check":
        rows = []
        try:
            check_function(item["id"], function, rows)
        except LearningCheck as error:
            print(error)
            return "failed"
        finally:
            Path(".check-cases.json").write_text(json.dumps(rows), encoding="utf-8")
        return "passed"
    model = None
    if mode == "live":
        from langchain_openai import ChatOpenAI
        model = ChatOpenAI(model=os.environ["OPENAI_MODEL"], timeout=20, max_retries=0)
    inputs = item.get("samplePreview") if custom is None else custom
    preview(item["id"], function, live_model=model, custom_input=inputs)
    return "finished"


def execute(course_id, lesson_id, mode, course_file=None):
    course_path = ROOT / "courses" / course_id
    course = read_course(Path(course_file) if course_file else course_path / "course.json")
    item = next(item for chapter in course["chapters"] for item in chapter["lessons"] if item["id"] == lesson_id)
    # Executable course adapters come only from the runner image. Downloaded courses contain data.
    if course_path.is_dir():
        sys.path.insert(0, str(course_path))
    sys.path.append(str(Path.cwd()))
    preview_file = Path("preview.json")
    custom = json.loads(preview_file.read_text(encoding="utf-8")) if preview_file.exists() else None
    try:
        namespace = runpy.run_path("main.py", run_name="__main__")
        if mode == "example":
            return "finished"
        if item["previewKind"] == "chat":
            from exercises import FUNCTIONS
            name = FUNCTIONS[lesson_id]
        else:
            name = item["function"]
        function = namespace.get(name)
        if not callable(function):
            print(f"Define the function {name} as described in the exercise, then try again.")
            return "failed" if mode == "check" else "finished"
        if item["previewKind"] == "chat":
            return chat_exercise(item, function, mode, custom)
        if mode == "check":
            rows = grade(function, item["cases"])
            Path(".check-cases.json").write_text(json.dumps(rows), encoding="utf-8")
            for row in rows:
                if row["passed"]:
                    print("PASS ", row["name"])
                else:
                    print(f"RETRY  {row['name']}\n  Expected {row['expected']}, observed {row['observed']}. {row['action']}")
            return "passed" if all(row["passed"] for row in rows) else "failed"
        args = custom["args"] if custom else item["sampleArgs"]
        print(f"Input: {args!r}")
        print(f"Returned: {function(*args)!r}")
        return "finished"
    except BaseException:
        traceback.print_exc(limit=8)
        return "failed" if mode == "check" else "error"


if __name__ == "__main__":
    outcome = execute(*sys.argv[1:])
    Path(".outcome.json").write_text(json.dumps(outcome), encoding="utf-8")
