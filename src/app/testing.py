from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import override_settings
from django.test.runner import DiscoverRunner


class LocalWorkspaceTestRunner(DiscoverRunner):
    """Give the test database an equally isolated course library."""

    def run_tests(self, *args, **kwargs):
        with TemporaryDirectory() as directory:
            with override_settings(INSTALLED_COURSES_DIR=Path(directory)):
                return super().run_tests(*args, **kwargs)
