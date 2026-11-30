"""Build a static catalog website and reusable course ZIPs from trusted author sources."""

import argparse
from html import escape
from pathlib import Path

from courses.packages import FORMAT, contents, encode, make_package


ROOT = Path(__file__).resolve().parent


def card(record, content):
    chapters = "".join(f"<li>{escape(chapter['title'])}</li>" for chapter in content["chapters"])
    label = "Application skills" if record["courseType"] == "application" else "Programming"
    projects = sum(chapter.get("level") == "Capstone" for chapter in content["chapters"])
    chapter_count = record["chapters"] - projects
    scope = f"{chapter_count} chapter" + ("" if chapter_count == 1 else "s")
    if projects:
        scope += " + final projects"
    return f"""<article data-course><div class="meta">{label} <span>·</span> Version {record['version']}</div>
<h2>{escape(record['title'])}</h2><p>{escape(record['description'])}</p>
<p class="counts">{scope} · {record['lessons']} activities</p>
<details><summary>Course outline</summary><ol>{chapters}</ol></details>
<a class="download" href="{escape(record['file'])}" download>Download course ZIP <span aria-hidden="true">↓</span></a></article>"""


def publish(sources, output):
    output.mkdir(parents=True, exist_ok=True)
    (output / "packages").mkdir(exist_ok=True)
    entries, cards = [], []
    for path in sorted(sources.glob("*/course.json")):
        record, archive = make_package(path.parent)
        if record["id"] != path.parent.name:
            raise ValueError(f"Match the course directory to its identifier: {path}")
        (output / record["file"]).write_bytes(archive)
        entries.append(record)
        cards.append(card(record, contents(path)))
    if not entries:
        raise ValueError("No courses were found in the source directory.")
    (output / "catalog.json").write_bytes(encode({"format": FORMAT, "courses": entries}))
    template = (ROOT / "catalog-site" / "index.html").read_text(encoding="utf-8")
    (output / "index.html").write_text(template.replace("<!-- COURSES -->", "\n".join(cards)), encoding="utf-8")
    (output / ".nojekyll").touch()
    return entries


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--courses", type=Path, default=ROOT / "courses")
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    for entry in publish(args.courses, args.output):
        print(f"{entry['title']} {entry['version']} -> {entry['file']}")

