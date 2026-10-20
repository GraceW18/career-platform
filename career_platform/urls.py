"""
URL configuration for career_platform project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from accounts import views as accounts_views
from . import admin_views, views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),

    # Administrator dashboard (User Stories 21-23)
    path('manage/', admin_views.dashboard, name='admin_dashboard'),
    path('manage/users/', admin_views.users_list, name='admin_users'),
    path('manage/users/<int:user_id>/role/', admin_views.user_set_role, name='admin_user_set_role'),
    path('manage/users/<int:user_id>/toggle-active/', admin_views.user_toggle_active, name='admin_user_toggle_active'),
    path('manage/jobs/', admin_views.jobs_list, name='admin_jobs'),
    path('manage/jobs/<int:job_id>/close/', admin_views.job_close, name='admin_job_close'),
    path('manage/jobs/<int:job_id>/delete/', admin_views.job_delete, name='admin_job_delete'),
    path('manage/export/users/', admin_views.export_users, name='admin_export_users'),
    path('manage/export/jobs/', admin_views.export_jobs, name='admin_export_jobs'),
    path('manage/export/applications/', admin_views.export_applications, name='admin_export_applications'),
    path('manage/reports/', admin_views.reports_list, name='admin_reports'),
    path('manage/reports/<int:report_id>/', admin_views.report_detail, name='admin_report_detail'),
    path('manage/reports/<int:report_id>/update/', admin_views.report_update, name='admin_report_update'),

    # Job seeker listing
    path('jobs/', views.jobs_page, name='jobs_page'),
    path('jobs/map/', views.jobs_map_page, name='jobs_map_page'),
    path('jobs/<int:job_id>/add-to-cart/', views.add_to_cart, name='add_to_cart'),

    # Recommendations
    path('notifications/', views.notifications_page, name='notifications_page'),

    # Recruiter job management (User Story 11)
    path('jobs/', include('jobs.urls')),

    path('cart/', views.cart_page, name='cart_page'),
    path('cart/<int:job_id>/remove/', views.remove_from_cart, name='remove_from_cart'),
    path('candidates/', views.candidates_page, name='candidates_page'),
    path('candidates/', include('candidates.urls')),
    path('candidates/<int:pk>/', views.candidate_profile, name='candidate_profile'),
    path('messages/', include('messaging.urls')),
    path('report/', include('reports.urls')),
    path('applications/', views.applications_page, name='applications_page'),
    path('applications/', include('applications.urls')),

    path('accounts/', include('accounts.urls')), # signup + profile

    # working Django auth
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
]

# Serve uploaded media (e.g. resumes) during development.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
