import csv
import io
import unittest

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.forms import JobSeekerProfileForm
from accounts.models import JobSeekerProfile, RecruiterProfile
from applications.models import Application
from jobs.forms import JobPostingCreateForm
from jobs.models import JobPosting


class UserStoryTestDataMixin:
    def make_job_seeker(self, username="story-seeker", **profile_fields):
        user = User.objects.create_user(
            username=username,
            password="pass12345",
            email=f"{username}@example.com",
            first_name="Story",
            last_name="Seeker",
        )
        profile = JobSeekerProfile.objects.create(
            user=user,
            headline="Backend developer",
            skills=["Python", "Django"],
            education="State University",
            experience="Two years experience",
            links="https://github.com/story-seeker",
            **profile_fields,
        )
        return user, profile

    def make_recruiter(self, username="story-recruiter"):
        user = User.objects.create_user(username=username, password="pass12345")
        profile = RecruiterProfile.objects.create(
            user=user, company_name="Story Company"
        )
        return user, profile

    def make_job(self, recruiter, **fields):
        defaults = {
            "title": "Backend Engineer",
            "company_name": "Story Company",
            "description": "Build useful software.",
            "qualifications": "Python experience",
            "required_skills": ["Python", "Django"],
            "employment_type": JobPosting.EmploymentType.FULL_TIME,
            "status": JobPosting.Status.OPEN,
        }
        defaults.update(fields)
        return JobPosting.objects.create(recruiter=recruiter, **defaults)


class AdministratorUserStoriesTests(UserStoryTestDataMixin, TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="story-admin", password="pass12345", is_staff=True
        )
        self.recruiter_user, self.recruiter = self.make_recruiter()
        self.seeker_user, self.seeker = self.make_job_seeker()
        self.job = self.make_job(self.recruiter)
        self.application = Application.objects.create(
            job_seeker=self.seeker, job_posting=self.job
        )
        self.client.login(username="story-admin", password="pass12345")

    def test_kan22_admin_manages_users_and_roles(self):
        response = self.client.post(
            reverse("admin_user_set_role", args=[self.seeker_user.pk]),
            {"role": "Recruiter"},
        )
        self.assertRedirects(response, reverse("admin_users"))
        self.seeker_user.refresh_from_db()
        self.assertTrue(self.seeker_user.groups.filter(name="Recruiter").exists())
        self.assertFalse(self.seeker_user.is_staff)

    def test_kan23_admin_moderates_and_removes_job_posts(self):
        response = self.client.post(reverse("admin_job_close", args=[self.job.pk]))
        self.assertRedirects(response, reverse("admin_jobs"))
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, JobPosting.Status.CLOSED)

        response = self.client.post(reverse("admin_job_delete", args=[self.job.pk]))
        self.assertRedirects(response, reverse("admin_jobs"))
        self.assertFalse(JobPosting.objects.filter(pk=self.job.pk).exists())

    def test_kan24_admin_exports_users_jobs_and_applications_as_csv(self):
        for url_name, header, filename in (
            (
                "admin_export_users",
                ["id", "username", "email", "role", "is_active", "date_joined"],
                "users.csv",
            ),
            (
                "admin_export_jobs",
                [
                    "id", "title", "company_name", "recruiter", "status",
                    "employment_type", "is_remote", "created_at",
                ],
                "job_postings.csv",
            ),
            (
                "admin_export_applications",
                ["id", "job_seeker", "job_posting", "status", "created_at"],
                "applications.csv",
            ),
        ):
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response["Content-Type"], "text/csv")
                self.assertIn(filename, response["Content-Disposition"])
                rows = list(csv.reader(io.StringIO(response.content.decode())))
                self.assertEqual(rows[0], header)


class JobSeekerUserStoriesTests(UserStoryTestDataMixin, TestCase):
    def setUp(self):
        self.seeker_user, self.seeker = self.make_job_seeker()
        self.recruiter_user, self.recruiter = self.make_recruiter()
        self.job = self.make_job(self.recruiter)

    def test_kan1_job_seeker_can_create_profile_with_requested_fields(self):
        user = User.objects.create_user(
            username="new-profile-seeker", password="pass12345", email="new@example.com"
        )
        form = JobSeekerProfileForm(
            {
                "email": "new@example.com",
                "headline": "Data engineer",
                "skills": "Python, SQL",
                "education": "Tech University",
                "experience": "Internship",
                "links": "https://example.com",
                "privacy_level": JobSeekerProfile.PrivacyLevel.PUBLIC,
            },
            instance=JobSeekerProfile(user=user),
        )
        self.assertTrue(form.is_valid(), form.errors)
        profile = form.save()
        self.assertEqual(profile.skill_list, ["Python", "SQL"])
        self.assertEqual(profile.headline, "Data engineer")
        self.assertEqual(profile.user.email, "new@example.com")

    def test_kan3_job_seeker_applies_with_tailored_note(self):
        self.client.login(username="story-seeker", password="pass12345")
        response = self.client.post(
            reverse("applications:apply", args=[self.job.pk]),
            {"tailored_note": "I am excited to apply because I use Django daily."},
        )
        application = Application.objects.get(job_seeker=self.seeker, job_posting=self.job)
        self.assertRedirects(
            response, reverse("applications:confirmation", args=[application.pk])
        )
        self.assertEqual(application.tailored_note[:15], "I am excited to")
        self.assertEqual(application.status, Application.Status.APPLIED)

    def test_kan5_job_seeker_can_see_application_status(self):
        application = Application.objects.create(
            job_seeker=self.seeker,
            job_posting=self.job,
            status=Application.Status.INTERVIEW,
        )
        self.client.login(username="story-seeker", password="pass12345")
        response = self.client.get(reverse("applications_page"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.job.title)
        self.assertContains(response, "Interview")
        self.assertEqual(application.status, Application.Status.INTERVIEW)

    def test_kan6_job_seeker_can_set_private_profile_visibility(self):
        self.seeker.privacy_level = JobSeekerProfile.PrivacyLevel.PRIVATE
        self.seeker.save(update_fields=["privacy_level"])
        self.client.login(username=self.recruiter_user.username, password="pass12345")
        response = self.client.get(reverse("candidates_page"))
        self.assertNotContains(response, self.seeker_user.get_full_name())

    def test_kan11_job_seeker_can_add_and_remove_job_from_cart(self):
        self.client.login(username="story-seeker", password="pass12345")
        response = self.client.post(reverse("add_to_cart", args=[self.job.pk]))
        self.assertRedirects(response, reverse("jobs_page"))
        self.assertEqual(self.client.session["job_cart"], [self.job.pk])
        response = self.client.get(reverse("cart_page"))
        self.assertContains(response, self.job.title)
        self.client.post(reverse("remove_from_cart", args=[self.job.pk]))
        self.assertEqual(self.client.session["job_cart"], [])

    def test_kan8_job_seeker_can_view_jobs_on_interactive_map(self):
        self.job.latitude = 33.7756
        self.job.longitude = -84.3963
        self.job.save(update_fields=["latitude", "longitude"])
        self.client.login(username="story-seeker", password="pass12345")
        response = self.client.get(reverse("jobs_map_page"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "jobs-map")
        self.assertContains(response, self.job.title)
        self.assertContains(response, "33.7756")


class RecruiterUserStoriesTests(UserStoryTestDataMixin, TestCase):
    def setUp(self):
        self.recruiter_user, self.recruiter = self.make_recruiter()
        self.other_recruiter_user, self.other_recruiter = self.make_recruiter("other-recruiter")
        self.seeker_user, self.seeker = self.make_job_seeker()
        self.job = self.make_job(self.recruiter)

    def test_kan12_recruiter_can_post_and_edit_job_role(self):
        self.client.login(username="story-recruiter", password="pass12345")
        response = self.client.post(
            reverse("jobs:post"),
            {
                "title": "New Role",
                "company_name": "Story Company",
                "description": "A new opportunity",
                "qualifications": "Python",
                "required_skills": "Python, Django",
                "employment_type": "full_time",
                "employment_period": "Full time",
                "salary_min": "70000",
                "salary_max": "90000",
            },
        )
        created = JobPosting.objects.get(title="New Role")
        self.assertRedirects(response, reverse("jobs:detail", args=[created.pk]))
        self.assertEqual(created.status, JobPosting.Status.OPEN)
        self.assertEqual(created.recruiter, self.recruiter)

        response = self.client.post(
            reverse("jobs:edit", args=[created.pk]),
            {**{
                "title": "Updated Role",
                "company_name": "Story Company",
                "description": "Updated opportunity",
                "qualifications": "Python",
                "required_skills": "Python",
                "employment_type": "full_time",
                "employment_period": "Full time",
                "salary_min": "70000",
                "salary_max": "95000",
                "status": JobPosting.Status.OPEN,
            }},
        )
        self.assertRedirects(response, reverse("jobs:detail", args=[created.pk]))
        created.refresh_from_db()
        self.assertEqual(created.title, "Updated Role")

    def test_kan19_recruiter_can_pin_office_location(self):
        self.client.login(username="story-recruiter", password="pass12345")
        form = JobPostingCreateForm(
            {
                "title": "Mapped Role",
                "employment_type": "full_time",
                "latitude": "33.7756",
                "longitude": "-84.3963",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["latitude"], 33.7756)
        self.assertEqual(form.cleaned_data["longitude"], -84.3963)

        self.job.latitude = 33.7756
        self.job.longitude = -84.3963
        self.job.save(update_fields=["latitude", "longitude"])
        response = self.client.get(reverse("jobs:detail", args=[self.job.pk]))
        self.assertContains(response, "location-display")
        self.assertContains(response, "33.7756")

    def test_kan21_recruiter_reviews_profile_and_application_together(self):
        application = Application.objects.create(
            job_seeker=self.seeker,
            job_posting=self.job,
            tailored_note="I built similar APIs.",
        )
        self.client.login(username="story-recruiter", password="pass12345")
        response = self.client.get(
            reverse("applications:applicant_detail", args=[application.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.seeker.headline)
        self.assertContains(response, application.tailored_note)
        self.assertContains(response, self.job.title)

    def test_kan13_recruiter_searches_by_skills_location_and_projects(self):
        self.seeker.location = "Atlanta"
        self.seeker.projects = "Career platform API"
        self.seeker.save(update_fields=["location", "projects"])
        self.client.login(username="story-recruiter", password="pass12345")
        response = self.client.get(
            reverse("candidates_page"),
            {"skills": "python", "location": "atlanta", "projects": "API"},
        )
        self.assertContains(response, self.seeker_user.get_full_name())
        self.assertTrue(response.context["search_performed"])

    @unittest.expectedFailure
    def test_kan10_commute_radius_control_is_not_yet_implemented(self):
        self.client.login(username="story-seeker", password="pass12345")
        response = self.client.get(reverse("jobs_map_page"))
        self.assertContains(response, "commute radius")

    @unittest.expectedFailure
    def test_kan4_job_search_filters_are_not_yet_implemented(self):
        self.client.login(username="story-seeker", password="pass12345")
        response = self.client.get(reverse("jobs_page"))
        self.assertContains(response, 'name="title"')
        self.assertContains(response, 'name="required_skills"')


class MapDistanceStoryTests(UserStoryTestDataMixin, TestCase):
    @unittest.expectedFailure
    def test_kan9_map_exposes_nearby_distance_filtering(self):
        user, _ = self.make_job_seeker()
        recruiter_user, recruiter = self.make_recruiter()
        job = self.make_job(
            recruiter,
            latitude=33.7756,
            longitude=-84.3963,
        )
        self.client.login(username=user.username, password="pass12345")
        response = self.client.get(reverse("jobs_map_page"))
        self.assertContains(response, "distance")
        self.assertContains(response, "miles")
        self.assertContains(response, job.title)
