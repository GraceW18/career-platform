"""Cross-feature regression checks for the mainline/search integration."""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from accounts.models import JobSeekerProfile, RecruiterProfile
from applications.models import Application
from jobs.models import JobPosting


class CareerWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(username="workflow-recruiter")
        cls.recruiter = RecruiterProfile.objects.create(
            user=cls.owner, company_name="Fixture Co"
        )
        cls.seeker = User.objects.create_user(
            username="workflow-seeker", email="seeker@example.test"
        )
        cls.profile = JobSeekerProfile.objects.create(
            user=cls.seeker, headline="Engineer", skills=["Python"]
        )
        cls.job = JobPosting.objects.create(
            recruiter=cls.recruiter,
            title="Integration Engineer",
            location="Atlanta",
            employment_period="Summer 2027",
            required_skills=["Python", "SQL"],
            status="open",
            latitude=33.77,
            longitude=-84.39,
        )

    def test_profile_search_apply_review_and_status(self):
        self.client.force_login(self.seeker)
        for url in [
            "/",
            "/accounts/profile/",
            "/accounts/profile/edit/",
            "/cart/",
            "/applications/",
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(
            reverse("accounts:profile_edit"),
            {
                "headline": "Backend Engineer",
                "email": "seeker@example.test",
                "skills": "Python, SQL",
                "privacy_level": "public",
                "links": "https://example.test/portfolio",
            },
        )
        self.assertRedirects(response, reverse("accounts:profile"))
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.skills, ["Python", "SQL"])
        for route in ["jobs_page", "jobs_map_page"]:
            response = self.client.get(
                reverse(route), {"location": "atlanta", "skills": "python, sql"}
            )
            self.assertContains(response, self.job.title)
        apply_url = reverse("applications:apply", args=[self.job.pk])
        self.assertEqual(self.client.get(apply_url).status_code, 200)
        response = self.client.post(
            apply_url, {"tailored_note": "Integration test application"}
        )
        application = Application.objects.get(
            job_seeker=self.profile, job_posting=self.job
        )
        self.assertRedirects(
            response, reverse("applications:confirmation", args=[application.pk])
        )
        self.client.post(apply_url, {})
        self.assertEqual(Application.objects.count(), 1)
        self.assertContains(self.client.get("/jobs/"), "Applied")

        self.client.force_login(self.owner)
        for route, args in [
            ("jobs:my_postings", []),
            ("jobs:edit", [self.job.pk]),
            ("jobs:posting_applications", [self.job.pk]),
            ("applications:applicant_list", [self.job.pk]),
            ("applications:applicant_detail", [application.pk]),
        ]:
            with self.subTest(route=route):
                self.assertEqual(
                    self.client.get(reverse(route, args=args)).status_code, 200
                )
        response = self.client.post(
            reverse("jobs:posting_applications", args=[self.job.pk]),
            {
                "application_id": application.pk,
                "status": "interview",
            },
        )
        self.assertEqual(response.status_code, 302)
        application.refresh_from_db()
        self.assertEqual(application.status, "interview")
        self.client.force_login(self.seeker)
        self.assertContains(self.client.get("/applications/"), "Interview")

    def test_recruiter_edit_keeps_search_fields_and_new_mainline_fields(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("jobs:edit", args=[self.job.pk]),
            {
                "title": self.job.title,
                "location": "Boston",
                "required_skills": "Python, SQL",
                "employment_type": "internship",
                "employment_period": "Summer 2027",
                "status": "closed",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.job.refresh_from_db()
        self.assertEqual(self.job.location, "Boston")
        self.assertEqual(self.job.employment_period, "Summer 2027")
        self.assertEqual(self.job.required_skills, ["Python", "SQL"])
        self.client.force_login(self.seeker)
        for route in ["jobs_page", "jobs_map_page"]:
            self.assertNotContains(self.client.get(reverse(route)), self.job.title)

    def test_other_recruiter_cannot_review_or_change_application(self):
        application = Application.objects.create(
            job_seeker=self.profile, job_posting=self.job
        )
        outsider = User.objects.create_user(username="other-recruiter")
        RecruiterProfile.objects.create(user=outsider, company_name="Other Co")
        self.client.force_login(outsider)
        for route, pk in [
            ("applications:applicant_list", self.job.pk),
            ("applications:applicant_detail", application.pk),
            ("applications:applicant_resume", application.pk),
            ("jobs:edit", self.job.pk),
        ]:
            with self.subTest(route=route):
                self.assertEqual(
                    self.client.get(reverse(route, args=[pk])).status_code, 404
                )
        response = self.client.post(
            reverse("jobs:posting_applications", args=[self.job.pk]),
            {
                "application_id": application.pk,
                "status": "offer",
            },
        )
        self.assertEqual(response.status_code, 404)
        application.refresh_from_db()
        self.assertEqual(application.status, "applied")
