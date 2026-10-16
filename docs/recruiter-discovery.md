# Recruiter discovery: KAN-17 and KAN-20

## Saved candidate searches (KAN-17)

Recruiters can name and save the applied Skills, Location, and Projects filters from Find Candidates. Saved searches reopen those filters and can be deleted independently. Matching uses case-insensitive substrings within each skill, location, and projects; supplied filters are combined with AND. Equivalent criteria, ignoring case and surrounding whitespace, reuse the existing search.

Existing matches are recorded when a search is saved, without notifying about old results. New public, active matching profiles appear in Notifications and Saved Searches. A badge updates on page loads. Profile edits also trigger matching, so existing candidates who newly qualify are included. Marking a search read persists across visits. Private, inactive, deleted, and no-longer-matching profiles are removed from results. A candidate who leaves and later reenters a search can produce a new notification.

Notifications are in-app, not email or browser push. Normal profile/account saves update matches synchronously. Notifications and Saved Searches read stored matches without running a full reconciliation. Imports or updates that bypass model save signals must run `python manage.py refresh_candidate_searches` afterward to reconcile matches. Visibility checks still hide private or inactive candidates immediately, even before that command runs. No worker or scheduled task is required. Reconciliation scans public profiles per saved search; a much larger deployment should move this work to an indexed matching service rather than adding polling to every page.

## Applicant location clusters (KAN-20)

My Postings links to an applicant map across the recruiter's own postings. Each posting's applicant pipeline links to its filtered map. Applicants are deduplicated across postings, including those who have applied to multiple jobs. An invalid or another recruiter's posting identifier displays a validation error without revealing applicants.

Job seekers can optionally enter a city/region and approximate map coordinates in Edit Profile. Coordinates must be paired, finite, and in range; they are rounded to two decimal places. Text locations are not automatically geocoded. Applicants without coordinates remain in the list and are counted separately. Private profiles are included only for recruiters whose jobs they applied to, following existing applicant access rules.

Nearby map points are grouped into 64-pixel grid cells at the current zoom. Counts represent distinct applicants; selecting a cluster filters the adjacent accessible list, and Show All or zooming resets it. Coordinates shared by multiple applicants remain grouped. If Leaflet or tiles are unavailable, applicant details remain available in the list.

## Deployment and verification

Use the existing Django WSGI app on PythonAnywhere. After pulling the deployed branch with the production virtualenv/settings active, run `python manage.py migrate`, `python manage.py collectstatic --noinput`, and `python manage.py check --deploy`, then reload the Web app. These migrations add optional profile coordinates and saved-search tables; existing profiles need no backfill. No additional dependencies or services are introduced.

Run `python manage.py test`, `npm run test:geo`, and `npm run test:browser`. The browser fixture uses an isolated temporary database. Smoke-test a named search, a new public match, mark-read/delete, and a posting with multiple applicants at the same approximate coordinates. Confirm a second recruiter cannot access those applicants and a candidate without coordinates remains listed. See [deployment instructions](pythonanywhere.md).
