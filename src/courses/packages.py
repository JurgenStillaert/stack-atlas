"""The course file format shared by the publisher, the local library and the runner."""

from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile, ZipInfo

from . import read_course


FORMAT = 1
MAX_ZIP = 24 * 1024 * 1024
MAX_EXPANDED = 64 * 1024 * 1024
SLUG = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}\Z")
VERSION = re.compile(r"(?:0|[1-9]\d{0,6})(?:\.(?:0|[1-9]\d{0,6})){2}\Z")
DIGEST = re.compile(r"[a-f0-9]{64}\Z")
ASSET_TYPES = {".csv", ".txt", ".json", ".png", ".jpg", ".jpeg", ".webp", ".xlsx", ".ods", ".pdf"}
PROFILES = {"python-fixtures-v1", "langchain-python-v1", "application-v1"}
PUBLISHED_FIELDS = {
    "id", "title", "description", "version", "runtimeProfile", "courseType", "runtime", "verifiedOn",
    "testedWith", "introduction", "learningPath", "prerequisites", "readiness", "chapters", "quiz",
}
SECRET = re.compile(
    rb"\b(?:sk-(?:proj-|svcacct-|ant-)?[A-Za-z0-9_-]{24,}|gh[pousr]_[A-Za-z0-9]{30,}|"
    rb"github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16})\b|"
    rb"-----BEGIN (?:RSA |OPENSSH |EC |DSA |ENCRYPTED )?PRIVATE KEY-----"
)


class PackageError(ValueError):
    pass


def matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def version_key(value):
    if not matches(VERSION, value):
        raise PackageError("Specify a course version as three numbers, such as 1.0.0.")
    return tuple(map(int, value.split(".")))


def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def profile_for(course):
    if course.get("courseType") == "application":
        return "application-v1"
    return "langchain-python-v1" if course["id"] == "langchain-python" else "python-fixtures-v1"


def texts(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def web_link(value):
    if not isinstance(value, str):
        return False
    parsed = urlsplit(value)
    return parsed.scheme in ("http", "https") and bool(parsed.hostname) and not parsed.username and not parsed.password


def check_activity(lesson):
    activity = lesson.get("activity")
    if (not isinstance(activity, dict) or activity.get("type") not in ("csv-table", "checklist")
            or not texts(activity.get("criteria")) or not activity["criteria"] or not isinstance(activity.get("application"), str)
            or not texts(lesson.get("taskSteps")) or not texts(lesson.get("explanation"))):
        raise PackageError("Application activities need a supported type, task steps and review criteria.")
    for name in ("starterFile", "referenceFile"):
        if name not in activity and (name != "referenceFile" or activity["type"] != "csv-table"):
            continue
        table = activity.get(name)
        rows = table.get("rows") if isinstance(table, dict) else None
        if (not isinstance(rows, list) or not rows or not isinstance(table.get("name"), str)
                or not all(isinstance(row, list) and row and len(row) == len(rows[0])
                           and all(type(cell) in (str, float, int) for cell in row) for row in rows)):
            raise PackageError("Each CSV resource needs a filename and a rectangular table with column headings.")
    for name in ("starterAsset", "referenceAsset"):
        asset = activity.get(name)
        if asset is not None and (not isinstance(asset, dict) or not isinstance(asset.get("path"), str)
                                  or not is_asset("assets/" + asset["path"]) or not isinstance(asset.get("label"), str)):
            raise PackageError("Each activity resource needs a valid relative path and label.")


def check_quiz(quiz):
    if not isinstance(quiz, dict):
        raise PackageError("An assessment must contain its questions and pass mark.")
    questions, mark = quiz.get("questions"), quiz.get("passMark")
    if not isinstance(questions, list) or type(mark) != int or not 1 <= mark <= len(questions):
        raise PackageError("An assessment needs questions and a valid pass mark.")
    seen = set()
    for q in questions:
        if not isinstance(q, dict) or not matches(SLUG, q.get("id")) or q["id"] in seen:
            raise PackageError("Quiz questions need unique identifiers.")
        options, answer = q.get("options"), q.get("answer")
        if (not texts(options) or len(options) < 2 or type(answer) != int or not 0 <= answer < len(options)
                or not isinstance(q.get("prompt"), str) or not isinstance(q.get("explanation"), str)
                or ("feedback" in q and (not texts(q["feedback"]) or len(q["feedback"]) != len(options)))):
            raise PackageError("Each quiz question needs a prompt, options, an answer and valid feedback.")
        seen.add(q["id"])


def validate_course(content):
    def objects(rows, label):
        if not isinstance(rows, list) or not rows or not all(isinstance(row, dict) for row in rows):
            raise PackageError(f"The course needs a list of {label}.")
        ids = [row.get("id") for row in rows]
        if not all(matches(SLUG, value) for value in ids) or len(ids) != len(set(ids)):
            raise PackageError(f"The {label} need unique stable identifiers.")
        return rows

    def strings(row, keys):
        if not isinstance(row, dict) or not all(isinstance(row.get(key), str) for key in keys):
            raise PackageError("Missing text in the course definition: " + ", ".join(keys))

    if not isinstance(content, dict) or not matches(SLUG, content.get("id")):
        raise PackageError("The course identifier is invalid.")
    strings(content, ("title", "description"))
    if not texts(content.get("prerequisites")) or any(not texts(content.get(key, [])) for key in ("introduction", "learningPath")):
        raise PackageError("The introduction, learning path and prerequisites must be lists of text.")
    readiness = content.get("readiness")
    if readiness is not None and readiness != "python":
        if not isinstance(readiness, list) or not readiness:
            raise PackageError("The readiness assessment is invalid.")
        for skill in readiness:
            if not isinstance(skill, dict) or not web_link(skill.get("source")) or not isinstance(skill.get("cases"), list) or not skill["cases"]:
                raise PackageError("Readiness skills need an official source and practice cases.")
            for case in skill["cases"]:
                strings(case, ("prompt", "answer", "explanation"))
    if "quiz" in content:
        check_quiz(content["quiz"])
    version_key(content.get("version"))
    profile = content.get("runtimeProfile")
    if profile not in PROFILES or profile != profile_for(content):
        raise PackageError("This course requires an unsupported runtime. Update Stack Atlas and retry.")
    lesson_ids = set()
    for chapter in objects(content.get("chapters"), "chapters"):
        strings(chapter, ("title", "level"))
        for key in ("quiz", "review"):
            if key in chapter:
                check_quiz(chapter[key])
        for lesson in objects(chapter.get("lessons"), "lessons"):
            strings(lesson, ("title", "kind", "objective", "task", "solution"))
            source = lesson.get("source")
            if not isinstance(source, dict) or not isinstance(source.get("label"), str) or not web_link(source.get("url")):
                raise PackageError("Each lesson needs a documentation label and an HTTP or HTTPS source URL.")
            if not texts(lesson.get("explanation")) and not isinstance(lesson.get("explanation"), str):
                raise PackageError("Each lesson needs an explanation in text.")
            if profile != "application-v1":
                strings(lesson, ("starter",))
            if lesson["id"] in lesson_ids:
                raise PackageError("Lesson identifiers must be unique across a course.")
            lesson_ids.add(lesson["id"])
            if not isinstance(lesson.get("hints"), list) or not all(isinstance(item, str) for item in lesson["hints"]):
                raise PackageError("Lesson hints must be a list of text.")
            if profile == "application-v1":
                check_activity(lesson)
            elif lesson.get("previewKind") == "chat":
                if profile != "langchain-python-v1" or lesson["id"] not in (
                    "inspect-a-message", "a-small-client", "debug-the-request", "support-preview", "transcript-workshop"
                ):
                    raise PackageError("The chat activity needs an unavailable runner adapter.")
            elif lesson.get("previewKind") != "cases" or not isinstance(lesson.get("function"), str) or not isinstance(lesson.get("sampleArgs"), list) or not isinstance(lesson.get("cases"), list) or not lesson["cases"]:
                raise PackageError("The Python exercise is missing its runnable behavior checks.")
            else:
                for case in lesson["cases"]:
                    if (not isinstance(case, dict) or not isinstance(case.get("args"), list) or "expected" not in case
                            or not isinstance(case.get("label"), str) or not isinstance(case.get("action"), str)):
                        raise PackageError("A Python behavior check needs arguments, an expected result, a label and feedback.")
    return content


def is_asset(name):
    path = PurePosixPath(name)
    return (name == path.as_posix() and len(path.parts) >= 2 and path.parts[0] == "assets"
            and len(name) <= 240 and path.suffix.lower() in ASSET_TYPES
            and all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", part) for part in path.parts))


def check_asset_references(course, files):
    for chapter in course["chapters"]:
        for lesson in chapter["lessons"]:
            activity = lesson.get("activity") or {}
            for key in ("starterAsset", "referenceAsset"):
                if key in activity and "assets/" + activity[key]["path"] not in files:
                    raise PackageError("A referenced activity file is missing from the package.")


def check_resource(name, data):
    if SECRET.search(data):
        raise PackageError(f"A possible credential was found in {name}. Remove it before publishing.")
    if PurePosixPath(name).suffix.lower() in (".xlsx", ".ods"):
        try:
            with ZipFile(BytesIO(data)) as archive:
                rows = archive.infolist()
                if len(rows) > 2048 or sum(e.file_size for e in rows) > MAX_EXPANDED:
                    raise PackageError(f"The document in {name} is too large to inspect.")
                for entry in rows:
                    if SECRET.search(archive.read(entry)):
                        raise PackageError(f"A possible credential was found in {name}. Remove it before publishing.")
        except BadZipFile as exc:
            raise PackageError(f"The document in {name} is invalid.") from exc


def make_package(directory):
    content = {k: v for k, v in read_course(directory / "course.json").items() if k in PUBLISHED_FIELDS}
    content.setdefault("version", "1.0.0")
    content.setdefault("runtimeProfile", profile_for(content))
    validate_course(content)
    course_bytes = encode(content)
    manifest = {"format": FORMAT, "id": content["id"], "version": content["version"], "runtimeProfile": content["runtimeProfile"]}
    files = {"manifest.json": encode(manifest), "course.json": course_bytes}
    for path in sorted((directory / "assets").rglob("*")):
        if path.is_dir():
            continue
        name = path.relative_to(directory).as_posix()
        if not is_asset(name) or path.is_symlink() or not path.resolve().is_relative_to(directory.resolve()):
            raise PackageError("Unsupported asset: " + name)
        files[name] = path.read_bytes()
    check_asset_references(content, files)
    if sum(map(len, files.values())) > MAX_EXPANDED or len(files) > 256:
        raise PackageError("This course exceeds the package limits.")
    output = BytesIO()
    with ZipFile(output, "w") as archive:
        for name, data in sorted(files.items()):
            check_resource(name, data)
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = ZIP_DEFLATED
            archive.writestr(entry, data)
    data = output.getvalue()
    if len(data) > MAX_ZIP:
        raise PackageError("This course exceeds the download size limit.")
    record = {key: content[key] for key in ("id", "title", "description", "version", "runtimeProfile")}
    record.update(courseType=content.get("courseType", "programming"), chapters=len(content["chapters"]),
                  lessons=sum(len(ch["lessons"]) for ch in content["chapters"]),
                  sha256=sha256(data).hexdigest(), size=len(data),
                  file=f"packages/{content['id']}-{content['version']}.zip")
    return record, data


def unpack(data):
    if not data or len(data) > MAX_ZIP:
        raise PackageError("Choose a course ZIP of at most 24 MiB.")
    try:
        with ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            names = {entry.filename for entry in entries}
            if (not {"manifest.json", "course.json"} <= names or len(entries) != len(names) or len(names) > 256
                    or sum(entry.file_size for entry in entries) > MAX_EXPANDED):
                raise PackageError("Invalid or oversized Stack Atlas course package.")
            if any(name not in ("manifest.json", "course.json") and not is_asset(name) for name in names):
                raise PackageError("The package includes an unsupported file or asset path.")
            files = {entry.filename: archive.read(entry) for entry in entries}
        for name, value in files.items():
            check_resource(name, value)
        manifest = json.loads(files["manifest.json"])
        course = validate_course(json.loads(files["course.json"]))
        check_asset_references(course, files)
        if (not isinstance(manifest, dict) or manifest.get("format") != FORMAT
                or any(manifest.get(key) != course[key] for key in ("id", "version", "runtimeProfile"))):
            raise PackageError("Unsupported package format or mismatched manifest.")
        return course, files
    except PackageError:
        raise
    except (ValueError, OSError, RuntimeError, NotImplementedError, BadZipFile, KeyError, TypeError, RecursionError) as exc:
        raise PackageError("The archive does not contain a valid course package.") from exc


def installed_paths(library):
    if not library:
        return {}
    root = Path(library)
    paths = {}
    for pointer in root.glob("*/current"):
        slug = pointer.parent.name
        digest = pointer.read_text(encoding="ascii").strip()
        if matches(SLUG, slug) and matches(DIGEST, digest):
            path = pointer.parent / digest / "course.json"
            if path.is_file():
                paths[slug] = path
    return paths


@lru_cache(maxsize=96)
def contents(path):
    return read_course(path)


def course_paths(bundled, library):
    paths = {p.parent.name: p for p in sorted(Path(bundled).glob("*/course.json"))}
    for slug, path in installed_paths(library).items():
        # Upgrading the app can supply a newer built-in course than an older download.
        if slug not in paths or version_key(contents(path)["version"]) >= version_key(contents(paths[slug]).get("version", "1.0.0")):
            paths[slug] = path
    return paths


@contextmanager
def install_lock(library):
    # Docker runs Linux. Lock across both Gunicorn workers before publishing a revision.
    import fcntl
    with (library / ".install.lock").open("a+b") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def install(data, bundled, library, expected=None):
    digest = sha256(data).hexdigest()
    if expected and digest != expected["sha256"]:
        raise PackageError("The download does not match the published checksum.")
    course, files = unpack(data)
    slug, version = course["id"], course["version"]
    if expected and (slug != expected["id"] or version != expected["version"]):
        raise PackageError("The package does not match the catalog entry.")
    library = Path(library)
    library.mkdir(parents=True, exist_ok=True)
    with install_lock(library):
        active = course_paths(bundled, library).get(slug)
        if active:
            previous = contents(active).get("version", "1.0.0")
            if version_key(version) < version_key(previous):
                raise PackageError(f"Version {previous} is already installed. Choose that version or a newer one.")
            if version == previous:
                if active == Path(bundled) / slug / "course.json":
                    _, bundled_zip = make_package(active.parent)
                    _, bundled_files = unpack(bundled_zip)
                    same_version = files == bundled_files
                else:
                    same_version = active.parent.name == digest or files == {
                        p.relative_to(active.parent).as_posix(): p.read_bytes()
                        for p in active.parent.rglob("*") if p.is_file()
                    }
                if not same_version:
                    raise PackageError("Different content already uses this version. Publish it with a new version number.")
                return {"id": slug, "version": version}
        directory = library / slug
        directory.mkdir(exist_ok=True)
        revision = directory / digest
        if not revision.is_dir():
            with TemporaryDirectory(dir=directory) as temporary:
                staging = Path(temporary) / "revision"
                staging.mkdir()
                for name, value in files.items():
                    target = staging / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(value)
                staging.rename(revision)
        with NamedTemporaryFile(dir=directory, delete=False) as handle:
            handle.write(digest.encode("ascii"))
        Path(handle.name).replace(directory / "current")
    return {"id": slug, "version": version}

