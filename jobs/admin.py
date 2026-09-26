from django.contrib import admin

from .models import JobPosting

@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
        # colums shown in admin's list view for /admin/jobs/jobposting
        list_display = ("title", "recruiter", "status", "employment_type", "created_at")

        # adds filter sidebar in admin
        list_filter = ("status", "employment_type", "is_remote")

        # enables search box in admin list page
        search_fields = ("title", "company_name")
