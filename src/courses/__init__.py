"""Read the same course and assessment definitions in Django and the runner."""

import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from threading import RLock


_import_lock = RLock()


def read_course(path):
    path = Path(path).resolve()
    content = json.loads(path.read_text(encoding="utf-8-sig"))
    curriculum = path.with_name("curriculum.py")
    if curriculum.is_file():
        # Treat the course folder as a private package, including on test mounts.
        name = "_atlas_course_" + hashlib.sha256(str(path).encode()).hexdigest()[:16]
        with _import_lock:
            if name not in sys.modules:
                spec = importlib.util.spec_from_file_location(name, curriculum, submodule_search_locations=[str(path.parent)])
                module = importlib.util.module_from_spec(spec)
                sys.modules[name] = module
                try:
                    spec.loader.exec_module(module)
                except BaseException:
                    sys.modules.pop(name, None)
                    raise
        content = sys.modules[name].build_course(content)
    return content
