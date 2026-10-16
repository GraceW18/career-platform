from django.contrib import admin

from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("id", "reason", "status", "target_label", "reporter", "created_at")
    list_filter = ("status", "reason")
    search_fields = ("details", "admin_notes")
