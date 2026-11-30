import os
import secrets
from pathlib import Path
from tempfile import NamedTemporaryFile

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("APP_DATA_DIR", Path.home() / ".tutorialsapp"))
DATA_DIR.mkdir(parents=True, exist_ok=True)


def local_secret():
    key_file = DATA_DIR / "session.key"
    if not key_file.exists():
        with NamedTemporaryFile(mode="w", dir=DATA_DIR, delete=False) as temporary:
            temporary.write(secrets.token_urlsafe(64))
        try:
            os.link(temporary.name, key_file)
        except FileExistsError:
            pass
        finally:
            Path(temporary.name).unlink()
    return key_file.read_text(encoding="ascii")


SECRET_KEY = local_secret()
DEBUG = False
ALLOWED_HOSTS = [host.strip() for host in os.getenv(
    "DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]"
).split(",") if host.strip()]
ROOT_URLCONF = "app.urls"
WSGI_APPLICATION = "app.wsgi.application"
INSTALLED_APPS = [
    "django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions", "app",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
APPEND_SLASH = False
DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": DATA_DIR / "tutorials.sqlite3",
    "OPTIONS": {"timeout": 10, "transaction_mode": "IMMEDIATE"},
}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
TEST_RUNNER = "app.testing.LocalWorkspaceTestRunner"
AUTH_USER_MODEL = "app.Learner"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
]
USE_TZ = True
TIME_ZONE = "UTC"
SESSION_COOKIE_SAMESITE = "Strict"
CSRF_COOKIE_SAMESITE = "Strict"
CSRF_FAILURE_VIEW = "app.views.csrf_failure"
DATA_UPLOAD_MAX_MEMORY_SIZE = 512 * 1024
FRONTEND_DIR = Path(os.environ.get("FRONTEND_DIR", "/opt/frontend"))
STATIC_URL = "/assets/"
WHITENOISE_ROOT = FRONTEND_DIR
RUNNER_URL = os.getenv("RUNNER_URL", "http://runner:8090").rstrip("/")
COURSES_DIR = BASE_DIR / "courses"
DEFAULT_COURSE = "langchain-python"
INSTALLED_COURSES_DIR = Path(os.environ.get("INSTALLED_COURSES_DIR", DATA_DIR / "courses"))
CATALOG_DIR = Path(os.environ.get("CATALOG_DIR", "/opt/catalog"))
STACK_ATLAS_CATALOG_URL = os.environ.get("STACK_ATLAS_CATALOG_URL", "https://jurgenstillaert.github.io/stack-atlas/catalog.json")
