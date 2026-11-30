"""Browse the configured public catalog and install course data on this computer."""

from http.client import HTTPException
import json
from urllib.error import URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

from django.conf import settings
from django.http import FileResponse, Http404

from courses.packages import (
    DIGEST, FORMAT, MAX_ZIP, SLUG, PackageError, course_paths, install, is_asset, matches, version_key,
)
from .course import catalog
from .http import ApiError, body, endpoint


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def remote_bytes(url, limit):
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.netloc or parts.username or parts.password:
        raise PackageError("Set STACK_ATLAS_CATALOG_URL to an HTTPS catalog URL.")
    try:
        with build_opener(NoRedirect()).open(Request(url, headers={"User-Agent": "StackAtlas/1"}), timeout=4) as response:
            data = response.read(limit + 1)
    except (OSError, HTTPException, URLError, ValueError) as exc:
        raise PackageError("The public catalog is unreachable.") from exc
    if len(data) > limit:
        raise PackageError("The catalog download exceeds the supported size.")
    return data


def parse_index(raw):
    try:
        value = json.loads(raw)
        if value["format"] != FORMAT or not isinstance(value["courses"], list):
            raise ValueError()
        records = {}
        for item in value["courses"]:
            slug, version = item["id"], item["version"]
            version_key(version)
            if (not matches(SLUG, slug) or slug in records or not matches(DIGEST, item["sha256"])
                    or item["file"] != f"packages/{slug}-{version}.zip"
                    or not all(isinstance(item.get(k), str) for k in ("title", "description", "courseType", "runtimeProfile"))
                    or not all(type(item.get(k)) is int and item[k] >= 0 for k in ("size", "chapters", "lessons"))
                    or not 0 < item["size"] <= MAX_ZIP):
                raise ValueError()
            records[slug] = item
        return records
    except (ValueError, TypeError, AttributeError, KeyError, RecursionError) as exc:
        raise PackageError("This is not a supported Stack Atlas catalog.") from exc


def library_index():
    url = settings.STACK_ATLAS_CATALOG_URL.strip()
    notice = ""
    if url:
        try:
            return parse_index(remote_bytes(url, 1024 * 1024)), "remote", ""
        except PackageError:
            notice = "The public catalog is unavailable. Showing the catalog shipped with this app."
    try:
        return parse_index((settings.CATALOG_DIR / "catalog.json").read_bytes()), "bundled", notice
    except (OSError, PackageError):
        return {}, "bundled", "The course catalog is unavailable. You can still open installed courses or import a course ZIP."


@endpoint("GET")
def browse(request):
    records, source, notice = library_index()
    installed = catalog()
    rows = []
    for slug in dict.fromkeys([*records, *installed]):
        local = installed.get(slug)
        current = local.get("version", "1.0.0") if local else None
        if slug in records:
            entry = {k: records[slug][k] for k in ("id", "title", "description", "version", "courseType", "chapters", "lessons")}
        else:
            entry = {k: local[k] for k in ("id", "title", "description")}
            entry.update(version=current, courseType=local.get("courseType", "programming"),
                         chapters=len(local["chapters"]), lessons=sum(len(ch["lessons"]) for ch in local["chapters"]))
        status = "available" if current is None else ("update" if version_key(entry["version"]) > version_key(current) else "installed")
        rows.append({**entry, "installedVersion": current, "status": status})
    return {"courses": rows, "source": source, "notice": notice}


def save(data, expected=None):
    try:
        return install(data, settings.COURSES_DIR, settings.INSTALLED_COURSES_DIR, expected)
    except PackageError as exc:
        raise ApiError(str(exc), 400) from exc


@endpoint("POST")
def install_catalog(request):
    slug = body(request).get("id")
    entries, source, _ = library_index()
    if not matches(SLUG, slug) or slug not in entries:
        raise ApiError("This course is unavailable in the current catalog.", 404)
    entry = entries[slug]
    if source == "remote":
        try:
            data = remote_bytes(urljoin(settings.STACK_ATLAS_CATALOG_URL, entry["file"]), MAX_ZIP)
        except PackageError as exc:
            raise ApiError("The package could not be downloaded. Retry or import the course ZIP.", 502) from exc
    else:
        try:
            data = (settings.CATALOG_DIR / entry["file"]).read_bytes()
        except OSError as exc:
            raise ApiError("The offline package is unavailable.", 404) from exc
    return save(data, entry)


@endpoint("POST")
def import_package(request):
    upload = request.FILES.get("package") if request.content_type == "multipart/form-data" else None
    if not upload or upload.size > MAX_ZIP:
        raise ApiError("Choose a Stack Atlas course ZIP of at most 24 MiB.")
    return save(upload.read(MAX_ZIP + 1))


def asset(request, course_id, filename):
    if request.method != "GET" or not is_asset("assets/" + filename):
        raise Http404()
    path = course_paths(settings.COURSES_DIR, settings.INSTALLED_COURSES_DIR).get(course_id)
    if not path:
        raise Http404()
    root = (path.parent / "assets").resolve()
    target = (root / filename).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise Http404()
    is_image = target.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
    response = FileResponse(target.open("rb"), as_attachment=not is_image, filename=target.name)
    response["X-Content-Type-Options"] = "nosniff"
    return response

