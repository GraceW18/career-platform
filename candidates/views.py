from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import SavedCandidateSearch
from .search import SaveCandidateSearchForm
from .services import refresh_searches, save_search, visible_matches


@login_required
@require_POST
def save_candidate_search(request):
    if not hasattr(request.user, "recruiter_profile"):
        return redirect("home")
    form = SaveCandidateSearchForm(request.POST)
    if not form.is_valid():
        return render(
            request, "candidates/save_search.html", {"form": form}, status=400
        )
    search, created = save_search(request.user.recruiter_profile, form.cleaned_data)
    messages.success(
        request,
        "Search saved. New public matches will appear in Notifications."
        if created
        else "You have already saved this search.",
    )
    return redirect("candidates:saved_searches")


@login_required
def saved_searches(request):
    if not hasattr(request.user, "recruiter_profile"):
        return redirect("home")
    recruiter = request.user.recruiter_profile
    refresh_searches(recruiter)
    return render(
        request,
        "candidates/saved_searches.html",
        {
            "searches": recruiter.saved_candidate_searches.all(),
            "match_page": Paginator(
                visible_matches(recruiter).filter(read_at__isnull=True), 25
            ).get_page(request.GET.get("page")),
        },
    )


@login_required
@require_POST
def delete_saved_search(request, pk):
    search = get_object_or_404(
        SavedCandidateSearch, pk=pk, recruiter__user=request.user
    )
    search.delete()
    messages.success(request, "Saved search deleted.")
    return redirect("candidates:saved_searches")


@login_required
@require_POST
def mark_search_read(request, pk):
    search = get_object_or_404(
        SavedCandidateSearch, pk=pk, recruiter__user=request.user
    )
    search.matches.filter(read_at__isnull=True).update(read_at=timezone.now())
    return redirect("candidates:saved_searches")
