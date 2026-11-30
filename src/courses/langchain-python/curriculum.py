"""Assemble the published course from the original chapter and the four study blocks."""

from copy import deepcopy
import json
from pathlib import Path

from .blocks import advanced, foundations


def build_course(content):
    first = content["chapters"][0]
    workspace = json.loads(Path(__file__).with_name("workspace.json").read_text(encoding="utf-8"))
    first["quiz"] = content["quiz"]
    first["outcome"] = "Turn travellers’ questions into a list of answers the next ticket clerk can read."
    for item in first["lessons"]:
        item.update(workspace[item["id"]])
        item["previewKind"] = "chat"
        item["multipleQuestions"] = item["id"] == "transcript-workshop"
        item["transfer"] = item["id"] in ("support-preview", "transcript-workshop")
    content["chapters"].extend(deepcopy([*foundations.CHAPTERS, *advanced.CHAPTERS]))
    projects = deepcopy([*foundations.PROJECTS, *advanced.PROJECTS])
    for index, project in enumerate(projects):
        if project["kind"] == "revision":
            project["previousLesson"] = projects[index - 1]["id"]
    content["chapters"].append({
        "id": "final-projects", "title": "Final projects", "level": "Capstone",
        "introduction": "Choose a desk to build for: one answers handbook questions, one handles order changes, and one sends requests to the right team. Each project starts with a small example. After your first version works, open its change request to adapt it to a new situation.",
        "outcome": "Build three working desk applications and keep both versions of each one.",
        "lessons": projects,
    })
    return content
