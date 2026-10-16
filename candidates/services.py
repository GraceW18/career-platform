from django.db import transaction
from django.utils import timezone

from .models import CandidateSearchMatch, SavedCandidateSearch
from .search import criteria_fingerprint, matches_criteria, public_candidates


@transaction.atomic
def save_search(recruiter, data):
    criteria = {key: data[key] for key in ("skills", "location", "projects")}
    search, created = SavedCandidateSearch.objects.get_or_create(
        recruiter=recruiter,
        fingerprint=criteria_fingerprint(criteria),
        defaults={"name": data["name"], **criteria},
    )
    if created:
        CandidateSearchMatch.objects.bulk_create(
            [
                CandidateSearchMatch(
                    search=search, candidate=candidate, read_at=timezone.now()
                )
                for candidate in public_candidates()
                if matches_criteria(candidate, criteria)
            ]
        )
    return search, created


def refresh_candidate(candidate):
    visible = (
        candidate.user.is_active
        and candidate.privacy_level == candidate.PrivacyLevel.PUBLIC
    )
    if not visible:
        CandidateSearchMatch.objects.filter(candidate=candidate).delete()
        return
    for search in SavedCandidateSearch.objects.filter(
        recruiter__user__is_active=True
    ).iterator():
        if matches_criteria(candidate, search.criteria):
            CandidateSearchMatch.objects.get_or_create(
                search=search, candidate=candidate
            )
        else:
            CandidateSearchMatch.objects.filter(
                search=search, candidate=candidate
            ).delete()


def refresh_searches(recruiter=None):
    searches = SavedCandidateSearch.objects.filter(recruiter__user__is_active=True)
    if recruiter is not None:
        searches = searches.filter(recruiter=recruiter)
    if not searches.exists():
        return
    candidates = list(public_candidates())
    for search in searches.iterator():
        matched_ids = {
            candidate.pk
            for candidate in candidates
            if matches_criteria(candidate, search.criteria)
        }
        with transaction.atomic():
            search.matches.exclude(candidate_id__in=matched_ids).delete()
            existing = set(search.matches.values_list("candidate_id", flat=True))
            CandidateSearchMatch.objects.bulk_create(
                [
                    CandidateSearchMatch(search=search, candidate_id=pk)
                    for pk in matched_ids - existing
                ],
                ignore_conflicts=True,
            )


def visible_matches(recruiter):
    return CandidateSearchMatch.objects.filter(
        search__recruiter=recruiter,
        candidate__privacy_level="public",
        candidate__user__is_active=True,
    ).select_related("search", "candidate__user")
