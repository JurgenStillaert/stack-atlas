"""Small constructors for data shared by the lesson workspace and the runner."""

from math import ceil
from textwrap import dedent
from urllib.parse import urlparse


def code(source):
    return dedent(source).strip("\n") + "\n" if source.strip() else ""


def case(label, args, expected, action):
    return {"label": label, "args": args, "expected": expected, "action": action}


def lesson(id, title, objective, explanation, example, task, source, starter, hints,
           solution, cases, alternative, mistake, *, kind="lesson", function="solve", skill=None, rubric=None,
           task_steps=None, example_explanation=None, editor_placeholder=None):
    sample = cases[0]
    source_path = urlparse(source).path.rstrip("/").split("/")[-1]
    section = source_path.replace("-", " ").replace("_", " ")
    call = f"{function}({', '.join(repr(arg) for arg in sample['args'])})"
    return {
        "id": id, "title": title, "objective": objective, "kind": kind, "skill": skill or title,
        "practiceFocus": objective, "explanation": explanation, "example": code(example), "task": task,
        "source": {"label": "Official documentation · " + section, "url": source},
        "starter": code(starter), "hints": hints, "solution": code(solution),
        "criteria": [f"{fixture['label']} · {fixture['action']}" for fixture in cases],
        "inputs": [call + " → " + repr(sample["expected"])],
        "sampleArgs": sample["args"], "previewKind": "cases", "transfer": kind in ("assignment", "project", "revision"),
        "rubric": rubric or [], "function": function, "cases": cases,
        "alternative": code(alternative), "mistake": code(mistake),
        "taskSteps": task_steps or [], "exampleExplanation": example_explanation or "",
        "editorPlaceholder": editor_placeholder or "",
    }


def question(id, prompt, options, answer, explanation, practiceLesson):
    return {"id": id, "prompt": prompt, "options": options, "answer": answer,
            "explanation": explanation, "practiceLesson": practiceLesson}


def assessment(questions, lessons):
    skill_names = {item["id"]: item["skill"] for item in lessons}
    return {"passMark": ceil(len(questions) * 0.7), "questions": [
        {**q, "skill": skill_names.get(q["practiceLesson"], q["practiceLesson"].replace("-", " ").capitalize())}
        for q in questions
    ]}


def chapter(id, title, level, outcome, lessons, questions, review=None, *, introduction=""):
    content = {"id": id, "title": title, "level": level, "outcome": outcome, "introduction": introduction,
               "lessons": lessons, "quiz": assessment(questions, lessons)}
    if review:
        content["review"] = assessment(review, lessons)
    return content
