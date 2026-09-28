"""Copy into the WSGI file linked on PythonAnywhere's Web tab."""

import os
import sys
from pathlib import Path

from django.core.wsgi import get_wsgi_application

project = Path.home() / "career-platform"
sys.path.insert(0, str(project))
os.environ["DJANGO_SETTINGS_MODULE"] = "career_platform.production"
application = get_wsgi_application()
