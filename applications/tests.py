from django.contrib.auth import get_user_model
from django.core import mail
from django.http import Http404
from django.test import TestCase, override_settings
from django.test.client import RequestFactory
from django.urls import reverse
from smtplib import SMTPServerDisconnected
from unittest.mock import patch

from accounts.models import JobSeekerProfile, RecruiterProfile
from jobs.models import JobPosting

from . import views
from .models import Application


@override_settings(
	DEBUG=False,
	EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class RecruiterEmailCandidateTests(TestCase):
	def setUp(self):
		user_model = get_user_model()

		self.recruiter_user = user_model.objects.create_user(
			username="recruiter",
			email="recruiter@example.com",
		)
		self.recruiter = RecruiterProfile.objects.create(
			user=self.recruiter_user,
			company_name="Example Company",
		)

		self.candidate_user = user_model.objects.create_user(
			username="candidate",
			email="candidate@example.com",
		)
		self.candidate = JobSeekerProfile.objects.create(
			user=self.candidate_user,
			headline="Software Developer",
		)

		self.posting = JobPosting.objects.create(
			recruiter=self.recruiter,
			title="Software Developer",
		)
		self.application = Application.objects.create(
			job_seeker=self.candidate,
			job_posting=self.posting,
		)
		self.email_url = reverse(
			"applications:email_candidate",
			args=[self.application.pk],
		)

	def test_recruiter_can_email_candidate(self):
		self.client.force_login(self.recruiter_user)

		response = self.client.post(
			self.email_url,
			{
				"subject": "Interview opportunity",
				"message": "We would like to invite you to an interview.",
			},
		)

		self.assertEqual(response.status_code, 302)
		self.assertEqual(
			response["Location"],
			reverse("applications:applicant_detail", args=[self.application.pk]),
		)
		self.assertEqual(len(mail.outbox), 1)
		sent_email = mail.outbox[0]
		self.assertEqual(sent_email.to, ["candidate@example.com"])
		self.assertEqual(sent_email.from_email, "recruiter@example.com")
		self.assertEqual(sent_email.reply_to, ["recruiter@example.com"])
		self.assertEqual(sent_email.subject, "Interview opportunity")
		self.assertIn("invite you to an interview", sent_email.body)

	def test_candidate_without_valid_email_is_not_contacted(self):
		self.candidate_user.email = ""
		self.candidate_user.save(update_fields=["email"])
		self.client.force_login(self.recruiter_user)

		response = self.client.post(
			self.email_url,
			{"subject": "Test", "message": "Test message"},
		)

		self.assertEqual(response.status_code, 302)
		self.assertEqual(
			response["Location"],
			reverse("applications:applicant_detail", args=[self.application.pk]),
		)
		self.assertEqual(len(mail.outbox), 0)

	def test_smtp_failure_redirects_with_error_message(self):
		self.client.force_login(self.recruiter_user)

		with patch(
			"applications.views.EmailMessage.send",
			side_effect=SMTPServerDisconnected("Connection unexpectedly closed"),
		):
			response = self.client.post(
				self.email_url,
				{"subject": "Test", "message": "Test message"},
				follow=True,
			)

		self.assertEqual(response.status_code, 200)
		self.assertContains(
			response,
			"The email could not be sent because the mail service "
			"was temporarily unavailable. Please try again.",
		)
		self.assertEqual(len(mail.outbox), 0)

	def test_another_recruiter_cannot_email_application(self):
		other_user = get_user_model().objects.create_user(
			username="other-recruiter",
			email="other@example.com",
		)
		RecruiterProfile.objects.create(
			user=other_user,
			company_name="Other Company",
		)
		request = RequestFactory().get(self.email_url)
		request.user = other_user

		with self.assertRaises(Http404):
			views.email_candidate(request, self.application.pk)
		self.assertEqual(len(mail.outbox), 0)

	def test_job_seeker_cannot_email_candidate(self):
		self.client.force_login(self.candidate_user)

		response = self.client.get(self.email_url)

		self.assertEqual(response.status_code, 302)
		self.assertEqual(response["Location"], reverse("home"))
		self.assertEqual(len(mail.outbox), 0)
