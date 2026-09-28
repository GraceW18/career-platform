"""PythonAnywhere settings; secrets are loaded identically by WSGI and manage.py."""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

from .settings import *  # noqa: F403

load_dotenv(
    os.environ.get(
        "DJANGO_ENV_FILE", str(Path.home() / ".config/career-platform/production.env")
    ),
    override=False,
)
DEBUG = False
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if len(SECRET_KEY) < 50 or SECRET_KEY.startswith("django-insecure-"):
    raise ImproperlyConfigured(
        "Set DJANGO_SECRET_KEY to a private random value of at least 50 characters."
    )
ALLOWED_HOSTS = [
    value.strip()
    for value in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")
    if value.strip()
]
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "Set DJANGO_ALLOWED_HOSTS to your exact PythonAnywhere hostname."
    )
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
# Trust only the hosting reverse proxy. Revisit this if moving to another host.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = 3600
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False

engine = os.environ.get("DJANGO_DB_ENGINE", "sqlite")
if engine == "sqlite":
    database_path = Path(
        os.environ.get(
            "DJANGO_DB_PATH",
            str(Path.home() / ".local/share/career-platform/db.sqlite3"),
        )
    )
    if not database_path.is_absolute():
        raise ImproperlyConfigured("DJANGO_DB_PATH must be absolute.")
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": database_path,
            "OPTIONS": {"timeout": 20},
        }
    }
elif engine == "mysql":
    required = ["MYSQL_DATABASE", "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_HOST"]
    if any(not os.environ.get(key) for key in required):
        raise ImproperlyConfigured(
            "MySQL requires MYSQL_DATABASE, MYSQL_USER, MYSQL_PASSWORD, MYSQL_HOST."
        )
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.environ["MYSQL_DATABASE"],
            "USER": os.environ["MYSQL_USER"],
            "PASSWORD": os.environ["MYSQL_PASSWORD"],
            "HOST": os.environ["MYSQL_HOST"],
            "PORT": os.environ.get("MYSQL_PORT", "3306"),
            "CONN_MAX_AGE": 0,
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
            },
        }
    }
else:
    raise ImproperlyConfigured("DJANGO_DB_ENGINE must be sqlite or mysql.")
