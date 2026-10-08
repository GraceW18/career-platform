from .models import Message


def unread_messages(request):
    count = Message.objects.unread_for(request.user).count() if request.user.is_authenticated else 0
    return {"unread_message_count": count}
