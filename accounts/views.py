from django.shortcuts import render
from django.db.models import Q
from .models import JobSeekerProfile

def search_candidates(request):
    # We first fetch the search parameters from the GET request.
    skills = request.GET.get("skills", "").strip()
    location = request.GET.get("location", "").strip()
    projects = request.GET.get("projects", "").strip()

    # Start with all candidates, then filter the results when a search value is provided.
    candidates = JobSeekerProfile.objects.select_related("user")
    if skills:
        candidates = candidates.filter(skills__icontains=skills)
    if location:
        candidates = candidates.filter(location__icontains=location)
    if projects:
        candidates = candidates.filter(projects__icontains=projects)

    # Keep track of whether the user submitted at least one search filter.
    search_performed = bool(skills or location or projects)
    return render(
        request,
        "accounts/search.html",
        {
            "candidates": candidates,
            "search_performed": search_performed,
            "skill_query": skills,
            "location_query": location,
            "project_query": projects,
        },
    )


