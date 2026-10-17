# career-platform: Project 2 of CS 2340
A web app connecting early-career job seekers with recruiters through professional profiles, job listings, application tracking, and map-based opportunity discovery.

https://gwg.pythonanywhere.com/

## Context:
Early-career job seekers often face challenges finding roles that match their skills, interests, and location preferences. At the same time, recruiters struggle to identify and evaluate applicants who are a good fit for their openings, especially when managing large pools of candidates.

Our web application bridges this gap to help young professionals find opportunities and help recruiters look for talent more easily.

## Team Members:
- Samik Shah: Scrum Master + Full-Stack
- Lochana Janardhanan: Product Owner + Back-End
- Aniketh Chadive: Developer + Full-Stack
- Grace Wang: Developer + Full-Stack
- Krish Visram: Developer + Front-End

  Designated Client: Om Patil (CS 2340 TA)

## Search and nearby jobs

Samik's KAN-4, KAN-9, and KAN-10 are integrated with the existing Django list and Leaflet map. Run `python manage.py migrate` for the new location field. See [search setup, behavior, and tests](docs/search-stories.md).

For hosting, follow the [PythonAnywhere deployment guide](docs/pythonanywhere.md). Production configuration, static collection, and SQLite/MySQL options are included.

## Messages

The Messages tab shows an unread count on each page load. The inbox highlights conversations with unread messages and previews the latest message. Opening a conversation marks incoming messages as read; your own sent messages do not count as unread.

Run `python manage.py migrate` to create the messaging tables. Recruiters can use the Messages tab's New message form or the Message link on a candidate card or applicant list. Public candidates and applicants to the recruiter's own jobs can be contacted. Candidates can read and reply from their Messages tab; conversation history is saved inside the platform. Run `python manage.py test messaging` to check messaging and participant access.

## Email

For host email testing, please do the onboarding steps below:

  1. when signing up as recruiter, use your own gmail or create a new one (the gmail must be a valid one for this function to work)
  2. go 'myaccount.google.com' -> security -> sign in
  3. select on 2 step verfication, turn that on
  4. refresh page
  5. in a new tab, go to'myaccount.google.com/apppasswords'
  6. enter a app name of your choosing (ex. 'career_platform')
  7. click 'create'
  8. save the generated passkey in 'HOST_PASSWORD' in the env file

## Saved candidate searches and applicant maps

KAN-17 adds named candidate searches and persistent in-app notifications for new matches. KAN-20 adds location clusters of applicants to a recruiter's own postings, with optional approximate coordinates in job-seeker profiles. See [behavior, privacy, deployment, and verification](docs/recruiter-discovery.md). Run migrations and collect static files before reloading the hosted app.
