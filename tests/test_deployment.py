"""Run with python -m unittest discover -s tests -p 'test_*.py'."""

import os
import secrets
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DeploymentSettingsTests(unittest.TestCase):
    def run_settings(self, extra, code):
        with tempfile.TemporaryDirectory() as directory:
            env = {
                key: value
                for key, value in os.environ.items()
                if not key.startswith(("DJANGO_", "MYSQL_"))
            }
            env.update(
                DJANGO_SETTINGS_MODULE="career_platform.production",
                DJANGO_ENV_FILE=str(Path(directory) / "missing.env"),
                DJANGO_SECRET_KEY=secrets.token_urlsafe(64),
                DJANGO_ALLOWED_HOSTS="testserver",
                DJANGO_DB_PATH=str(Path(directory) / "db.sqlite3"),
            )
            env.update(extra)
            return subprocess.run(
                [sys.executable, "-c", code],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
            )

    def test_secure_defaults_and_proxy(self):
        result = self.run_settings(
            {},
            """import django; django.setup()
from django.conf import settings
from django.test import Client
assert not settings.DEBUG
assert settings.SESSION_COOKIE_SECURE and settings.CSRF_COOKIE_SECURE
assert settings.DATABASES['default']['ENGINE'] == 'django.db.backends.sqlite3'
assert settings.STATIC_ROOT.is_absolute()
c = Client()
assert c.get('/').status_code == 301
assert c.get('/', HTTP_X_FORWARDED_PROTO='https').status_code == 200
assert c.get('/', HTTP_HOST='evil.example', HTTP_X_FORWARDED_PROTO='https').status_code == 400
""",
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_fresh_production_database_and_search_routes(self):
        result = self.run_settings(
            {},
            """import django; django.setup()
from django.core.management import call_command
from django.test import Client
from jobs.models import JobPosting
call_command('migrate', verbosity=0)
JobPosting.objects.create(title='Hosted Engineer', location='Atlanta', status='open', latitude=33.77, longitude=-84.39)
client = Client(HTTP_X_FORWARDED_PROTO='https')
for path in ['/jobs/?location=atlanta', '/jobs/map/?location=atlanta']:
    response = client.get(path)
    assert response.status_code == 200
    assert b'Hosted Engineer' in response.content
""",
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_or_unsafe_configuration_fails_closed(self):
        for values in [
            {"DJANGO_SECRET_KEY": ""},
            {"DJANGO_ALLOWED_HOSTS": "*"},
            {"DJANGO_ALLOWED_HOSTS": ""},
            {"DJANGO_DB_PATH": "relative.sqlite3"},
            {"DJANGO_DB_ENGINE": "unknown"},
            {"DJANGO_DB_ENGINE": "mysql"},
        ]:
            with self.subTest(values=values):
                result = self.run_settings(values, "import django; django.setup()")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("ImproperlyConfigured", result.stderr)
