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
