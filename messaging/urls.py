from django.urls import path
from . import views

app_name = "messaging"
urlpatterns = [
    path("", views.inbox, name="inbox"),
    path("new/", views.new_message, name="new"),
    path("<int:pk>/", views.conversation, name="conversation"),
]
