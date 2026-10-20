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

    def test_recruiter_maps_send_referrer_policy_and_collect_script(self):
        result = self.run_settings(
            {},
            """import django; django.setup()
from pathlib import Path
from tempfile import TemporaryDirectory
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client, override_settings
from accounts.models import RecruiterProfile
from jobs.models import JobPosting
call_command('migrate', verbosity=0)
user = User.objects.create_user(username='map-review')
recruiter = RecruiterProfile.objects.create(user=user, company_name='Map review')
job = JobPosting.objects.create(title='Map review', recruiter=recruiter,
    status='open', latitude=33.77, longitude=-84.39)
client = Client(HTTP_X_FORWARDED_PROTO='https')
client.force_login(user)
for path, container in [('/candidates/applicant-map/', 'applicant-map'),
                        ('/jobs/post/', 'location-picker'),
                        (f'/jobs/{job.pk}/edit/', 'location-picker'),
                        (f'/jobs/{job.pk}/', 'location-display')]:
    response = client.get(path)
    assert response.status_code == 200, path
    assert response.headers['Referrer-Policy'] == 'strict-origin-when-cross-origin', path
    html = response.content.decode()
    assert f'id="{container}"' in html, path
    script = 'applicant_map.js' if container == 'applicant-map' else 'job_location.js'
    assert f'/static/career_platform/{script}' in html, path
    assert html.index('leaflet.js') < html.index(script), path
    assert '/static/career_platform/recruiter_discovery.css' in html, path
with TemporaryDirectory() as static_root:
    with override_settings(STATIC_ROOT=static_root):
        call_command('collectstatic', interactive=False, verbosity=0)
    collected = Path(static_root) / 'career_platform/job_location.js'
    source = settings.BASE_DIR / 'career_platform/static/career_platform/job_location.js'
    assert collected.read_bytes() == source.read_bytes()
    discovery_css = Path(static_root) / 'career_platform/recruiter_discovery.css'
    assert '.applicant-map' in discovery_css.read_text()
    assert 'height: 420px' in discovery_css.read_text()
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
