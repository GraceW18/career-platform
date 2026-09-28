"""Run an isolated, deterministic database for browser tests; never use real data."""

import os
import signal
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["DJANGO_SETTINGS_MODULE"] = "career_platform.settings"
from django.conf import settings

# Let the temporary-directory context clean up when Playwright stops the server.
signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))

with tempfile.TemporaryDirectory(prefix="career-browser-") as folder:
    settings.DATABASES["default"]["NAME"] = str(Path(folder) / "test.sqlite3")
    settings.ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
    import django

    django.setup()
    from django.core.management import call_command
    from jobs.models import JobPosting
    from django.contrib.auth.models import User
    from accounts.models import RecruiterProfile

    call_command("migrate", verbosity=0)
    owner = User.objects.create_user(username="browser-recruiter", password="FixtureOnly-2340")
    recruiter = RecruiterProfile.objects.create(user=owner, company_name="Browser test fixture")
    for title, latitude in [("Nearby Engineer", 33.78), ("Distant Engineer", 34.77)]:
        JobPosting.objects.create(
            title=title,
            recruiter=recruiter,
            location="Atlanta, GA",
            company_name="Browser test fixture",
            status="open",
            latitude=latitude,
            longitude=-84.39,
            required_skills=["Python", "React"],
            salary_min=90000,
            salary_max=120000,
            is_remote=True,
            visa_sponsorship=True,
        )
    call_command("runserver", "127.0.0.1:8011", use_reloader=False)
