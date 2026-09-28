# Samik's search and radius stories

KAN-4, KAN-9, and KAN-10 extend the team's Django templates, JobPosting model, and Leaflet map. There is no second application, API schema, or React build to deploy. Applications, recruiter editing, and shopping-cart routes retain their existing behavior. Node is used only for tests; PythonAnywhere serves the existing Django application and static files.

## Setup and checks

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

Migration `0003_jobposting_location` adds an optional location string. Existing postings remain valid; recruiters can edit their locations through the existing job form. It does not guess addresses from coordinates or contact a geocoding service. Required skills remain the existing JSON list. Editing a job renders those skills as comma-separated text instead of a Python/JSON list literal.

```sh
.venv/bin/python manage.py test
.venv/bin/python -m unittest discover -s tests -p 'test_*.py'
node --test tests/geo.test.mjs
npm ci
npx playwright install chromium
npm run test:browser
```

The browser suite creates a temporary database on port 8011 and cleans it up afterward. It must not reuse a development or hosted database. Test positions are synthetic. Runtime dependencies are pinned to the tested Django 5.2 LTS release; the application has no Node runtime dependency.

## Search contract

`/jobs/` and `/jobs/map/` use `jobs/search.py` for identical search semantics. Filters are submitted together with Apply filters; links between those pages preserve the query. All supplied filters use AND. Title and location use case-insensitive substrings. Skills use exact names, case-insensitive, requiring every comma-separated skill. The existing model supports remote or on-site, so hybrid has not been introduced as an incompatible parallel field. Sponsorship can be yes, no, or unrestricted.

Salary inputs are nonnegative decimal annual USD amounts. Matching uses inclusive overlap: a posted maximum must meet the requested minimum, and a posted minimum must not exceed the requested maximum. A missing bound cannot satisfy its corresponding comparison. Invalid input displays field errors and no results, rather than silently broadening the search. Only open roles are included.

Skill comparison runs in Python after SQL filters because SQLite does not support Django's JSON containment lookup. This preserves the team's existing schema and behavior across databases. If catalog size later makes this a bottleneck, normalize skills with a planned migration and paginate the shared query; avoid substring searches over serialized JSON, which falsely match skills such as Java and JavaScript.

## Radius contract

The map and its adjacent list share one array of jobs. Each radius update computes distances once and derives pin visibility, row visibility, and count from the same condition. The boundary uses the same radius converted to meters. Jobs exactly on the boundary are included. Panning does not change a user-centered radius.

Radius choices are 5, 10, 25, 50, and 100 miles, or any distance. The preference lives in sessionStorage for this browser tab, with storage failures handled gracefully. Coordinates are kept in memory, never put in query strings or sent to Django. On reload or search submission, the radius is restored and a fresh position is requested automatically only if the browser reports location permission is already granted. Otherwise it is explicitly inactive until the user selects Use my location. Coordinates are never persisted. Browsers without the Permissions API retain the explicit button fallback. Denial, timeout, unsupported geolocation, and unavailable Leaflet each have explanatory states.

The map uses the existing external Leaflet and tile providers. Like any online tile map, those providers receive tile requests for the viewed area. Distances are straight-line measurements, not driving times. The adjacent list remains usable if map loading fails. Matching jobs without finite, in-range coordinates are omitted from the map and reported in the page text; they remain available in the regular list.

## PythonAnywhere

Run migrations and collect static files when deploying. Include `geo.js` alongside `jobs_map.js`; ensure the static host serves JavaScript modules with a JavaScript content type. Geolocation requires HTTPS. The host needs no Node process, API proxy, geocoder key, or spatial database extension for these stories. Follow the [PythonAnywhere deployment guide](pythonanywhere.md) for the dedicated production settings, secrets, database, WSGI, and static mappings.
