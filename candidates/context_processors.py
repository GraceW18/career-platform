from .services import visible_matches


def saved_search_notifications(request):
    if request.user.is_authenticated and hasattr(request.user, "recruiter_profile"):
        return {
            "unread_search_matches": visible_matches(request.user.recruiter_profile)
            .filter(read_at__isnull=True)
            .count()
        }
    return {"unread_search_matches": 0}
