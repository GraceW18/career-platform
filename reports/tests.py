from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from accounts.models import RecruiterProfile
from jobs.models import JobPosting

from .models import Report


class ReportSubmissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.reporter = User.objects.create_user(username="reporter", password="pw")
        cls.recruiter_user = User.objects.create_user(username="recruiter", password="pw")
        cls.recruiter = RecruiterProfile.objects.create(
            user=cls.recruiter_user, company_name="Co"
        )
        cls.job = JobPosting.objects.create(
            title="Suspicious role", recruiter=cls.recruiter, status=JobPosting.Status.OPEN
        )

    def test_login_required_to_report(self):
        resp = self.client.get(reverse("reports:report_job", args=[self.job.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp["Location"])

    def test_report_a_job(self):
        self.client.login(username="reporter", password="pw")
        resp = self.client.post(
            reverse("reports:report_job", args=[self.job.pk]),
            {"reason": Report.Reason.SPAM, "details": "fake listing"},
        )
        self.assertEqual(resp.status_code, 302)
        report = Report.objects.get()
        self.assertEqual(report.reported_job, self.job)
        self.assertEqual(report.reporter, self.reporter)
        self.assertEqual(report.status, Report.Status.PENDING)
        self.assertEqual(report.target_type, "job")

    def test_report_a_user(self):
        self.client.login(username="reporter", password="pw")
        resp = self.client.post(
            reverse("reports:report_user", args=[self.recruiter_user.pk]),
            {"reason": Report.Reason.HARASSMENT, "details": "abusive"},
        )
        self.assertEqual(resp.status_code, 302)
        report = Report.objects.get()
        self.assertEqual(report.reported_user, self.recruiter_user)
        self.assertEqual(report.target_type, "user")

    def test_cannot_report_self(self):
        self.client.login(username="reporter", password="pw")
        resp = self.client.post(
            reverse("reports:report_user", args=[self.reporter.pk]),
            {"reason": Report.Reason.OTHER, "details": "x"},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Report.objects.exists())


class ReportAdminReviewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(username="admin", password="pw", is_staff=True)
        cls.plain = User.objects.create_user(username="plain", password="pw")
        cls.reported = User.objects.create_user(username="reported", password="pw")
        cls.report = Report.objects.create(
            reporter=cls.plain,
            reported_user=cls.reported,
            reason=Report.Reason.INAPPROPRIATE,
            details="bad",
        )

    def test_non_admin_cannot_view_reports(self):
        self.client.login(username="plain", password="pw")
        resp = self.client.get(reverse("admin_reports"))
        self.assertNotEqual(resp.status_code, 200)

    def test_admin_sees_report_list(self):
        self.client.login(username="admin", password="pw")
        resp = self.client.get(reverse("admin_reports"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "reported")

    def test_open_filter_hides_resolved(self):
        self.report.status = Report.Status.RESOLVED
        self.report.save()
        self.client.login(username="admin", password="pw")
        resp = self.client.get(reverse("admin_reports"), {"status": "open"})
        self.assertNotContains(resp, self.reported.username)
        self.assertContains(resp, "No reports found.")

    def test_admin_updates_status_and_notes(self):
        self.client.login(username="admin", password="pw")
        resp = self.client.post(
            reverse("admin_report_update", args=[self.report.pk]),
            {"status": Report.Status.RESOLVED, "admin_notes": "account warned"},
        )
        self.assertEqual(resp.status_code, 302)
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, Report.Status.RESOLVED)
        self.assertEqual(self.report.admin_notes, "account warned")
        self.assertEqual(self.report.reviewed_by, self.admin)

    def test_invalid_status_rejected(self):
        self.client.login(username="admin", password="pw")
        self.client.post(
            reverse("admin_report_update", args=[self.report.pk]),
            {"status": "bogus"},
        )
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, Report.Status.PENDING)
