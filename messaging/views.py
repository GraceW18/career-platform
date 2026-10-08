from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Max, OuterRef, Q, Subquery
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from accounts.models import JobSeekerProfile
from .forms import MessageForm
from .models import Conversation, Message


def user_conversations(user):
    return Conversation.objects.filter(
        Q(recruiter__user=user) | Q(candidate__user=user)
    ).select_related("recruiter__user", "candidate__user")


@login_required
@require_http_methods(["GET"])
def inbox(request):
    conversations = user_conversations(request.user).annotate(
        last_sent=Max("messages__sent_at"),
        unread_count=Count("messages", filter=Q(messages__is_read=False) & ~Q(messages__sender=request.user)),
        latest_body=Subquery(Message.objects.filter(conversation=OuterRef("pk")).order_by("-sent_at", "-pk").values("body")[:1]),
    ).order_by("-last_sent", "-pk")
    for thread in conversations:
        thread.contact = thread.candidate.user if thread.recruiter.user_id == request.user.pk else thread.recruiter.user
    return render(request, "messaging/inbox.html", {"conversations": conversations})


@login_required
@require_http_methods(["GET", "POST"])
def new_message(request):
    recruiter = getattr(request.user, "recruiter_profile", None)
    if recruiter is None:
        raise PermissionDenied
    candidates = JobSeekerProfile.objects.filter(
        Q(privacy_level=JobSeekerProfile.PrivacyLevel.PUBLIC)
        | Q(applications__job_posting__recruiter=recruiter)
    ).filter(user__is_active=True).exclude(user=request.user).select_related("user").distinct().order_by("user__username")
    form = MessageForm(request.POST if request.method == "POST" else None)
    selected = request.POST.get("candidate", "") if request.method == "POST" else request.GET.get("candidate", "")
    if request.method == "POST" and form.is_valid():
        try:
            candidate_id = int(selected)
        except (TypeError, ValueError):
            form.add_error(None, "Choose a candidate.")
        else:
            candidate = get_object_or_404(candidates, pk=candidate_id)
            with transaction.atomic():
                thread, _ = Conversation.objects.get_or_create(recruiter=recruiter, candidate=candidate)
                Message.objects.create(conversation=thread, sender=request.user, body=form.cleaned_data["body"])
            return redirect("messaging:conversation", pk=thread.pk)
    return render(request, "messaging/new.html", {"form": form, "candidates": candidates, "selected": selected})


@login_required
@require_http_methods(["GET", "POST"])
def conversation(request, pk):
    thread = get_object_or_404(user_conversations(request.user), pk=pk)
    contact = thread.candidate.user if thread.recruiter.user_id == request.user.pk else thread.recruiter.user
    form = MessageForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        Message.objects.create(conversation=thread, sender=request.user, body=form.cleaned_data["body"])
        return redirect("messaging:conversation", pk=thread.pk)
    thread_messages = list(thread.messages.select_related("sender"))
    # Mark only the messages being displayed; a later arrival remains unread.
    Message.objects.unread_for(request.user).filter(
        pk__in=[message.pk for message in thread_messages]
    ).update(is_read=True)
    return render(request, "messaging/conversation.html", {
        "contact": contact, "form": form, "thread_messages": thread_messages,
    })
