from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from jobs.forms import JobPostingCreateForm

from accounts.models import JobSeekerProfile, RecruiterProfile
from applications.models import Application

from .models import JobPosting
from .recommendations import MAX_RECOMMENDATIONS, recommend_jobs


class LocationPinFormTests(TestCase):
	base = {"title": "Dev", "employment_type": "full_time"}

	def test_valid_pin(self):
		form = JobPostingCreateForm({**self.base, "latitude": "33.7756", "longitude": "-84.3963"})
		self.assertTrue(form.is_valid(), form.errors)

	def test_no_pin_is_allowed(self):
		self.assertTrue(JobPostingCreateForm(self.base).is_valid())

	def test_half_a_pin_rejected(self):
		form = JobPostingCreateForm({**self.base, "latitude": "33.7"})
		self.assertFalse(form.is_valid())

	def test_out_of_range_rejected(self):
		form = JobPostingCreateForm({**self.base, "latitude": "95", "longitude": "10"})
		self.assertFalse(form.is_valid())

class RecommendationTests(TestCase):
	@classmethod
	def setUpTestData(cls):
		cls.recruiter_user = User.objects.create_user(username="rec-recruiter")
		cls.recruiter = RecruiterProfile.objects.create(
			user=cls.recruiter_user, company_name="Rec Co"
		)
		cls.seeker_user = User.objects.create_user(
			username="rec-seeker", email="rec@example.test"
		)
		cls.seeker = JobSeekerProfile.objects.create(
			user=cls.seeker_user, headline="Dev", skills=["python", "SQL"]
		)

	def make_job(self, title, skills, status="open"):
		return JobPosting.objects.create(
			title=title, recruiter=self.recruiter, required_skills=skills, status=status
		)

	def titles(self):
		return [rec.job.title for rec in recommend_jobs(self.seeker)]

	def test_requires_at_least_one_shared_skill_case_insensitively(self):
		self.make_job("Match", ["Python", "Go"])
		self.make_job("No overlap", ["Figma"])
		self.make_job("Substring only", ["Java"])
		self.assertEqual(self.titles(), ["Match"])
		self.assertEqual(recommend_jobs(self.seeker)[0].matched_skills, ["Python"])

	def test_only_open_postings(self):
		self.make_job("Open", ["Python"])
		self.make_job("Closed", ["Python"], status="closed")
		self.make_job("Draft", ["Python"], status="draft")
		self.assertEqual(self.titles(), ["Open"])

	def test_already_applied_jobs_are_excluded(self):
		applied = self.make_job("Applied", ["Python"])
		self.make_job("Fresh", ["Python"])
		Application.objects.create(job_seeker=self.seeker, job_posting=applied)
		self.assertEqual(self.titles(), ["Fresh"])

	def test_more_shared_skills_rank_first(self):
		self.make_job("One", ["Python"])
		self.make_job("Two", ["Python", "SQL"])
		self.assertEqual(self.titles(), ["Two", "One"])

	def test_no_skills_means_no_recommendations(self):
		self.make_job("Any", ["Python"])
		self.seeker.skills = []
		self.seeker.save()
		self.assertEqual(recommend_jobs(self.seeker), [])

	def test_malformed_required_skills_do_not_crash(self):
		self.make_job("Dict", {"Python": True})
		self.make_job("Mixed", ["Python", 1, None])
		self.assertEqual(self.titles(), ["Mixed"])

	def test_results_are_capped(self):
		for i in range(MAX_RECOMMENDATIONS + 3):
			self.make_job(f"Job {i}", ["Python"])
		self.assertEqual(len(recommend_jobs(self.seeker)), MAX_RECOMMENDATIONS)

class NotificationsPageTests(TestCase):
	def setUp(self):
		self.recruiter_user = User.objects.create_user(username="np-recruiter")
		self.recruiter = RecruiterProfile.objects.create(
			user=self.recruiter_user, company_name="NP Co"
		)
		self.seeker_user = User.objects.create_user(
			username="np-seeker", email="np@example.test"
		)
		self.seeker = JobSeekerProfile.objects.create(
			user=self.seeker_user, headline="Dev", skills=["Python"]
		)
		self.url = reverse("notifications_page")

	def test_no_skills_shows_prompt_to_add_skills(self):
		self.seeker.skills = []
		self.seeker.save()
		self.client.force_login(self.seeker_user)
		response = self.client.get(self.url)
		self.assertFalse(response.context["has_skills"])
		self.assertEqual(response.context["recommendations"], [])

	def test_no_matches_shows_empty_state(self):
		self.client.force_login(self.seeker_user)
		response = self.client.get(self.url)
		self.assertTrue(response.context["has_skills"])
		self.assertEqual(response.context["recommendations"], [])

	def test_nav_link_visible_to_job_seekers(self):
		self.client.force_login(self.seeker_user)
		self.assertContains(self.client.get(reverse("home")), self.url)


class ApplicantPipelineTests(TestCase):
	@classmethod
	def setUpTestData(cls):
		cls.recruiter_user = User.objects.create_user(
		    username="pipeline-recruiter",
		)
		cls.recruiter = RecruiterProfile.objects.create(
		    user=cls.recruiter_user,
		    company_name="Pipeline Co",
		)
		cls.other_recruiter_user = User.objects.create_user(
		    username="other-pipeline-recruiter",
		)
		cls.other_recruiter = RecruiterProfile.objects.create(
		    user=cls.other_recruiter_user,
		    company_name="Other Pipeline Co",
		)
		cls.seeker_user = User.objects.create_user(
		    username="pipeline-seeker",
		    email="pipeline@example.test",
		)
		cls.seeker = JobSeekerProfile.objects.create(
		    user=cls.seeker_user,
		    headline="Python Developer",
		    skills=["Python", "Django"],
		)
		cls.job = JobPosting.objects.create(
		    recruiter=cls.recruiter,
		    title="Pipeline Developer",
		    company_name="Pipeline Co",
		    status=JobPosting.Status.OPEN,
		)
		cls.application = Application.objects.create(
		    job_seeker=cls.seeker,
		    job_posting=cls.job,
		    status=Application.Status.APPLIED,
		)
		cls.url = reverse(
		    "jobs:posting_applications",
		    args=[cls.job.pk],
		)

	def test_recruiter_can_view_all_pipeline_columns(self):
		self.client.force_login(self.recruiter_user)

		response = self.client.get(self.url)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "Incomplete")
		self.assertContains(response, "In progress")
		self.assertContains(response, "Complete")
		self.assertContains(response, self.seeker_user.username)

	def test_category_update_moves_application_to_in_progress(self):
		self.client.force_login(self.recruiter_user)

		response = self.client.post(
		    self.url,
		    {
		        "application_id": self.application.pk,
		        "category": "in_progress",
		    },
		)

		self.assertRedirects(response, self.url)
		self.application.refresh_from_db()
		self.assertEqual(
		    self.application.status,
		    Application.Status.REVIEW,
		)

	def test_category_update_moves_application_to_complete(self):
		self.client.force_login(self.recruiter_user)

		response = self.client.post(
		    self.url,
		    {
		        "application_id": self.application.pk,
		        "category": "complete",
		    },
		)

		self.assertRedirects(response, self.url)
		self.application.refresh_from_db()
		self.assertEqual(
		    self.application.status,
		    Application.Status.CLOSED,
		)

	def test_existing_status_update_still_works(self):
		self.client.force_login(self.recruiter_user)

		response = self.client.post(
		    self.url,
		    {
		        "application_id": self.application.pk,
		        "status": Application.Status.INTERVIEW,
		    },
		)

		self.assertRedirects(response, self.url)
		self.application.refresh_from_db()
		self.assertEqual(
		    self.application.status,
		    Application.Status.INTERVIEW,
		)

	def test_other_recruiter_cannot_view_or_update_pipeline(self):
		self.client.force_login(self.other_recruiter_user)

		get_response = self.client.get(self.url)
		self.assertEqual(get_response.status_code, 404)

		post_response = self.client.post(
		    self.url,
		    {
		        "application_id": self.application.pk,
		        "category": "complete",
		    },
		)
		self.assertEqual(post_response.status_code, 404)

		self.application.refresh_from_db()
		self.assertEqual(
		    self.application.status,
		    Application.Status.APPLIED,
		)
		