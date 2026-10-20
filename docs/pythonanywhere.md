# Deploying to PythonAnywhere

This repository deploys as one Django WSGI application. Django templates and static JavaScript provide the frontend; no React build, Node server, API proxy, or background worker is required. The separate `career_platform.production` settings module keeps hosted secrets, HTTPS, and database configuration out of development settings.

## 1. Get the reviewed code onto the host

Commit and push the reviewed local changes to the branch you intend to deploy first. A clone of the current GitHub branch will not include uncommitted local changes.

In a PythonAnywhere Bash console:

```sh
git clone https://github.com/GraceW18/career-platform.git
cd ~/career-platform
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Choose a Python version offered by your account (3.10 or later for Django 5.2); use **the same version** when creating the virtualenv and Web app. The CI configuration uses Python 3.13. If you clone into a differently named directory, adjust every path below and the WSGI template.

## 2. Choose a database and configure secrets

SQLite is sufficient for a small class demonstration with light writes. PythonAnywhere discourages it for production because its network filesystem can cause locking and performance problems. Use MySQL for a more durable deployment. As of this review, MySQL is included with paid accounts and free accounts created before January 15, 2026 (US) or January 8, 2026 (EU). Check [current database availability](https://help.pythonanywhere.com/pages/KindsOfDatabases/) for your account.

```sh
mkdir -p ~/.config/career-platform ~/.local/share/career-platform
cp deploy/production.env.example ~/.config/career-platform/production.env
chmod 600 ~/.config/career-platform/production.env
python -c 'import secrets; print(secrets.token_urlsafe(64))'
```

Edit `~/.config/career-platform/production.env` in the Files tab or a console editor:

- Replace `CHANGE_ME` with the generated secret. Keep it private and stable across deployments.
- Set `DJANGO_ALLOWED_HOSTS` to the exact hostname in your Web tab, without `https://` or a slash. EU/custom domains must use their actual hostname. Separate additional owned hostnames with commas.
- For SQLite, replace `YOUR_USERNAME` in the absolute `DJANGO_DB_PATH`. Keeping the database outside the checkout protects it during code updates. This creates an empty database; it does not import your local demo data.
- For MySQL, create a database in the Databases tab, install `pip install -r requirements-pythonanywhere-mysql.txt`, change `DJANGO_DB_ENGINE=mysql`, and fill all four `MYSQL_*` entries from that tab. The database name normally includes `username$`. Keep values quoted as in the template, especially passwords containing `#` or spaces. Set the database character set to `utf8mb4` when creating it.

Do not source this file as a shell script. Django loads it with python-dotenv for both management commands and WSGI. Never commit it or upload a local `.env` containing unrelated credentials.

## 3. Initialize Django

From the repository, with its virtualenv active:

```sh
export DJANGO_SETTINGS_MODULE=career_platform.production
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
python manage.py createsuperuser
```

The production configuration refuses to start without a valid secret and allowed host. `check --deploy` may recommend HSTS subdomains/preloading; these are deliberately disabled because no nested subdomain policy or permanent preload commitment has been established for this deployment. HSTS is initially one hour. Resolve any other warnings before exposing the app.

## 4. Configure the Web tab

1. Add a web app using **Manual configuration**, selecting the same Python version as the virtualenv. Do not create another Django scaffold.
2. Set **Source code** and **Working directory** to `/home/YOUR_USERNAME/career-platform`.
3. Set **Virtualenv** to `/home/YOUR_USERNAME/career-platform/.venv`.
4. Open the **WSGI configuration file linked in the Web tab**. Replace its contents with `deploy/pythonanywhere_wsgi.py` from this repository. Do not merely edit `career_platform/wsgi.py`; PythonAnywhere uses the Web-tab file. The supplied template assumes a checkout at `~/career-platform`.
5. Under **Static files**, map URL `/static/` to directory `/home/YOUR_USERNAME/career-platform/staticfiles`. Also map URL `/media/` to `/home/YOUR_USERNAME/career-platform/media` for the newly added resume uploads, and create that directory with `mkdir -p ~/career-platform/media`. This matches the current upstream upload implementation: files served through this mapping are accessible to anyone with their URL. Authenticated resume downloads would require a separate application change.
6. Enable HTTPS/Force HTTPS for your hostname and reload the web app. Production cookies and browser geolocation require HTTPS.

See PythonAnywhere's official [Django deployment guide](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/) and [static file configuration](https://help.pythonanywhere.com/pages/DjangoStaticFiles/).

## 5. Verify the hosted app

- Open the HTTPS homepage, sign up/log in, and verify cookies work after reload.
- Create a recruiter and an open posting with a location string, valid latitude/longitude, salary range, and skills. Searchable location text and map coordinates are separate fields; the app does not geocode addresses.
- Verify combined filters at `/jobs/`, then follow the map link and confirm the filters persist.
- Allow browser location access at `/jobs/map/`, choose a radius, and check that pins, list, count, and boundary agree. Reload and verify the radius preference. Test denial and reset as well.
- Check that `/static/career_platform/jobs_map.js` and `/static/career_platform/geo.js` load as JavaScript, with no console errors. Leaflet and map tiles require browser access to their external providers.
- Review the Web tab error log if startup fails. Database errors usually mean a missing directory, incorrect credentials, an unavailable database plan, or migrations run against development settings instead of production.

The local automated suite verifies SQLite and production settings. A real PythonAnywhere deployment and MySQL backend must still be smoke-tested on the selected account; they have not been exercised locally.

## Updating safely

Back up uploaded files in `media/` as well as the database. Back up the hosted database using the database's supported backup tool before migrations (use SQLite's backup API/command for a consistent live backup). Then, in the repository's activated virtualenv:

```sh
export DJANGO_SETTINGS_MODULE=career_platform.production
git pull --ff-only
pip install -r requirements.txt
# MySQL deployments: pip install -r requirements-pythonanywhere-mysql.txt
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
```

Reload in the Web tab and repeat the smoke checks. Do not copy a development database over the hosted database or rotate the secret during routine updates.

For KAN-17/KAN-20, the same update commands create saved-search tables and optional applicant coordinates. No worker, scheduler, new environment variable, or Node runtime is needed. Smoke-test saved searches and applicant clusters using the [recruiter discovery guide](recruiter-discovery.md). Existing applicants remain listed without a map point until they choose an approximate location in Edit Profile.


## Missing maps after an update

Applicant-map sizing and discovery styles are served from `career_platform/recruiter_discovery.css`, independently of the older base stylesheet that returning browsers may have cached. After pulling, run `collectstatic --noinput` with the same settings as the Web app and reload it so the updated template references the new file. Verify `/static/career_platform/recruiter_discovery.css` returns CSS and includes `.applicant-map` with a height of 420px. A hard refresh (Command+Shift+R on macOS) is a useful first diagnostic for stale assets.

A map tile 403 is a separate failure from a zero-height map. Inspect the failed request's URL in browser developer tools: an app/static URL points to deployment configuration, while an external tile URL points to the tile service or browser/network restrictions. Tiles are loaded by the visitor's browser, not fetched by Django on PythonAnywhere. Preserve the `strict-origin-when-cross-origin` referrer policy; do not proxy tiles or change security settings to evade a provider's block. Applicant clusters and the applicant list remain usable when tile requests fail.
