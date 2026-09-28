import csv
import io

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from accounts.models import JobSeekerProfile, RecruiterProfile
from applications.models import Application
from jobs.models import JobPosting


class AdminStoriesTestCase(TestCase):
    """
    Tests for the Administrator user stories (21-23):
      21. Manage users and roles
      22. Moderate or remove job posts
      23. Export data (CSV)
    """

    def setUp(self):
        # Admin (staff) user
        self.admin = User.objects.create_user(
            username="admin", password="pass12345", is_staff=True
        )

        # Job seeker user + profile
        self.seeker = User.objects.create_user(username="seeker", password="pass12345")
        Group.objects.get_or_create(name="Job Seeker")[0].user_set.add(self.seeker)
        self.seeker_profile = JobSeekerProfile.objects.create(user=self.seeker)

        # Recruiter user + profile
        self.recruiter = User.objects.create_user(username="recruiter", password="pass12345")
        Group.objects.get_or_create(name="Recruiter")[0].user_set.add(self.recruiter)
        self.recruiter_profile = RecruiterProfile.objects.create(
            user=self.recruiter, company_name="Acme Inc"
        )

        # A job posting + one application to it
        self.job = JobPosting.objects.create(
            title="Spam Job Post",
            company_name="Acme Inc",
            recruiter=self.recruiter_profile,
            status=JobPosting.Status.OPEN,
        )
        self.application = Application.objects.create(
            job_seeker=self.seeker_profile, job_posting=self.job
        )

    def login_admin(self):
        self.client.login(username="admin", password="pass12345")

    # --- Access control -----------------------------------------------------

    def test_dashboard_requires_login(self):
        resp = self.client.get(reverse("admin_dashboard"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp.url)

    def test_dashboard_blocks_non_staff(self):
        self.client.login(username="seeker", password="pass12345")
        resp = self.client.get(reverse("admin_dashboard"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp.url)

    def test_dashboard_allows_admin(self):
        self.login_admin()
        resp = self.client.get(reverse("admin_dashboard"))
        self.assertEqual(resp.status_code, 200)

    def test_non_staff_cannot_delete_job(self):
        self.client.login(username="recruiter", password="pass12345")
        resp = self.client.post(reverse("admin_job_delete", args=[self.job.id]))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp.url)
        self.assertTrue(JobPosting.objects.filter(id=self.job.id).exists())

    # --- Story 21: manage users and roles -----------------------------------

    def test_users_list_shows_all_users(self):
        self.login_admin()
        resp = self.client.get(reverse("admin_users"))
        self.assertEqual(resp.status_code, 200)
        for name in ("admin", "seeker", "recruiter"):
            self.assertContains(resp, name)

    def test_set_role_to_recruiter(self):
        self.login_admin()
        resp = self.client.post(
            reverse("admin_user_set_role", args=[self.seeker.id]), {"role": "Recruiter"}
        )
        self.assertRedirects(resp, reverse("admin_users"))
        self.seeker.refresh_from_db()
        self.assertEqual(
            list(self.seeker.groups.values_list("name", flat=True)), ["Recruiter"]
        )
        self.assertFalse(self.seeker.is_staff)

    def test_set_role_to_admin_sets_staff(self):
        self.login_admin()
        self.client.post(
            reverse("admin_user_set_role", args=[self.seeker.id]), {"role": "Admin"}
        )
        self.seeker.refresh_from_db()
        self.assertTrue(self.seeker.is_staff)
        self.assertEqual(self.seeker.groups.count(), 0)

    def test_set_role_to_job_seeker_clears_staff(self):
        self.login_admin()
        self.client.post(
            reverse("admin_user_set_role", args=[self.admin.id]), {"role": "Job Seeker"}
        )
        self.admin.refresh_from_db()
        self.assertFalse(self.admin.is_staff)
        self.assertEqual(
            list(self.admin.groups.values_list("name", flat=True)), ["Job Seeker"]
        )

    def test_set_role_rejects_invalid_role(self):
        self.login_admin()
        resp = self.client.post(
            reverse("admin_user_set_role", args=[self.seeker.id]), {"role": "SuperKing"}
        )
        self.assertRedirects(resp, reverse("admin_users"))
        self.seeker.refresh_from_db()
        # Original Job Seeker group untouched
        self.assertEqual(
            list(self.seeker.groups.values_list("name", flat=True)), ["Job Seeker"]
        )

    def test_deactivate_and_reactivate_user(self):
        self.login_admin()
        self.client.post(reverse("admin_user_toggle_active", args=[self.seeker.id]))
        self.seeker.refresh_from_db()
        self.assertFalse(self.seeker.is_active)
        # Toggle again reactivates
        self.client.post(reverse("admin_user_toggle_active", args=[self.seeker.id]))
        self.seeker.refresh_from_db()
        self.assertTrue(self.seeker.is_active)

    def test_admin_cannot_deactivate_self(self):
        self.login_admin()
        self.client.post(reverse("admin_user_toggle_active", args=[self.admin.id]))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_role_endpoint_rejects_get(self):
        self.login_admin()
        resp = self.client.get(reverse("admin_user_set_role", args=[self.seeker.id]))
        self.assertEqual(resp.status_code, 405)

    # --- Story 22: moderate or remove job posts -----------------------------

    def test_jobs_list_shows_postings(self):
        self.login_admin()
        resp = self.client.get(reverse("admin_jobs"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Spam Job Post")

    def test_close_job_hides_it(self):
        self.login_admin()
        resp = self.client.post(reverse("admin_job_close", args=[self.job.id]))
        self.assertRedirects(resp, reverse("admin_jobs"))
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, JobPosting.Status.CLOSED)

    def test_delete_job_removes_it(self):
        self.login_admin()
        resp = self.client.post(reverse("admin_job_delete", args=[self.job.id]))
        self.assertRedirects(resp, reverse("admin_jobs"))
        self.assertFalse(JobPosting.objects.filter(id=self.job.id).exists())

    def test_delete_missing_job_returns_404(self):
        self.login_admin()
        resp = self.client.post(reverse("admin_job_delete", args=[9999]))
        self.assertEqual(resp.status_code, 404)

    def test_job_actions_reject_get(self):
        self.login_admin()
        self.assertEqual(
            self.client.get(reverse("admin_job_close", args=[self.job.id])).status_code, 405
        )
        self.assertEqual(
            self.client.get(reverse("admin_job_delete", args=[self.job.id])).status_code, 405
        )

    # --- Story 23: export data (CSV) ----------------------------------------

    def _read_csv(self, url):
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "text/csv")
        self.assertIn("attachment", resp["Content-Disposition"])
        content = resp.content.decode("utf-8")
        return resp, list(csv.reader(io.StringIO(content)))

    def test_export_users_csv(self):
        self.login_admin()
        resp, rows = self._read_csv(reverse("admin_export_users"))
        self.assertIn("users.csv", resp["Content-Disposition"])
        self.assertEqual(
            rows[0], ["id", "username", "email", "role", "is_active", "date_joined"]
        )
        # header + 3 users
        self.assertEqual(len(rows), 4)
        usernames = {r[1] for r in rows[1:]}
        self.assertEqual(usernames, {"admin", "seeker", "recruiter"})
        roles = {r[1]: r[3] for r in rows[1:]}
        self.assertEqual(roles["admin"], "Admin")
        self.assertEqual(roles["seeker"], "Job Seeker")
        self.assertEqual(roles["recruiter"], "Recruiter")

    def test_export_jobs_csv(self):
        self.login_admin()
        resp, rows = self._read_csv(reverse("admin_export_jobs"))
        self.assertIn("job_postings.csv", resp["Content-Disposition"])
        self.assertEqual(len(rows), 2)  # header + 1 job
        self.assertEqual(rows[1][1], "Spam Job Post")
        self.assertEqual(rows[1][3], "recruiter")  # recruiter username

    def test_export_applications_csv(self):
        self.login_admin()
        resp, rows = self._read_csv(reverse("admin_export_applications"))
        self.assertIn("applications.csv", resp["Content-Disposition"])
        self.assertEqual(len(rows), 2)  # header + 1 application
        self.assertEqual(rows[1][1], "seeker")
        self.assertEqual(rows[1][2], "Spam Job Post")

    def test_export_requires_admin(self):
        self.client.login(username="seeker", password="pass12345")
        resp = self.client.get(reverse("admin_export_users"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp.url)


class CandidateSearchTestCase(TestCase):
    def setUp(self):
        self.recruiter = User.objects.create_user(
            username="search-recruiter", password="pass12345"
        )
        RecruiterProfile.objects.create(
            user=self.recruiter, company_name="Search Co"
        )
        self.atlanta = User.objects.create_user(
            username="search-atlanta", first_name="Atlanta", last_name="Candidate"
        )
        JobSeekerProfile.objects.create(
            user=self.atlanta,
            skills=["Python", "Django"],
            location="Atlanta",
            projects="Career platform API",
        )
        self.austin = User.objects.create_user(
            username="search-austin", first_name="Austin", last_name="Candidate"
        )
        JobSeekerProfile.objects.create(
            user=self.austin,
            skills=["Figma"],
            location="Austin",
            projects="Mobile app prototype",
        )
        self.private = User.objects.create_user(
            username="search-private", first_name="Private", last_name="Candidate"
        )
        JobSeekerProfile.objects.create(
            user=self.private,
            skills=["Python"],
            location="Atlanta",
            privacy_level=JobSeekerProfile.PrivacyLevel.PRIVATE,
        )

    def login_recruiter(self):
        self.client.login(username="search-recruiter", password="pass12345")

    def test_recruiter_can_filter_by_skills_location_and_projects(self):
        self.login_recruiter()
        response = self.client.get(
            reverse("candidates_page"),
            {"skills": "python", "location": "atlanta", "projects": "API"},
        )
        self.assertContains(response, "Atlanta Candidate")
        self.assertNotContains(response, "Austin Candidate")
        self.assertNotContains(response, "Private Candidate")

    def test_private_profiles_are_not_listed(self):
        self.login_recruiter()
        response = self.client.get(reverse("candidates_page"))
        self.assertContains(response, "Atlanta Candidate")
        self.assertContains(response, "Austin Candidate")
        self.assertNotContains(response, "Private Candidate")

    def test_search_shows_empty_state(self):
        self.login_recruiter()
        response = self.client.get(
            reverse("candidates_page"), {"skills": "nonexistent"}
        )
        self.assertContains(response, "No matching candidates")
