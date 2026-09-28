from itertools import combinations

from django.test import TestCase
from django.urls import reverse

from .models import JobPosting
from .search import JobSearchForm


class JobSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.match = JobPosting.objects.create(
            title="Python Engineer",
            location="Atlanta, GA",
            company_name="Search fixture",
            required_skills=["Python", "React"],
            salary_min=90000,
            salary_max=120000,
            is_remote=True,
            visa_sponsorship=True,
            status="open",
            latitude=33.77,
            longitude=-84.39,
        )
        cls.other = JobPosting.objects.create(
            title="Designer",
            location="Boston, MA",
            required_skills=["Figma"],
            salary_min=50000,
            salary_max=70000,
            status="open",
            latitude=42.36,
            longitude=-71.06,
        )
        JobPosting.objects.create(
            title="Closed", status="closed", latitude=33.77, longitude=-84.39
        )
        JobPosting.objects.create(title="Draft", status="draft")

    def test_all_combinations_and_map_list_parity(self):
        filters = dict(
            title="engineer",
            skills="python, REACT",
            location="ATLANTA",
            salary_min="95000",
            salary_max="115000",
            work_mode="remote",
            sponsorship="yes",
        )
        for size in range(1, len(filters) + 1):
            for keys in combinations(filters, size):
                params = {key: filters[key] for key in keys}
                expected = (
                    {self.match.pk, self.other.pk}
                    if keys == ("salary_max",)
                    else {self.match.pk}
                )
                with self.subTest(keys=keys):
                    for route in ("jobs_page", "jobs_map_page"):
                        response = self.client.get(reverse(route), params)
                        self.assertEqual(response.status_code, 200)
                        self.assertEqual(
                            {j.pk for j in response.context["jobs"]}, expected
                        )

    def test_salary_boundaries_and_skill_exactness(self):
        cases = [
            ({"salary_min": "120000"}, 1),
            ({"salary_min": "120000.01"}, 0),
            ({"salary_max": "90000"}, 2),
            ({"skills": "Python, Python"}, 1),
            ({"skills": "Py"}, 0),
            ({"skills": "Python, Java"}, 0),
            ({"sponsorship": "no"}, 1),
            ({"work_mode": "on_site"}, 1),
        ]
        for params, count in cases:
            with self.subTest(params=params):
                self.assertEqual(
                    len(self.client.get(reverse("jobs_page"), params).context["jobs"]),
                    count,
                )

    def test_invalid_filters_do_not_silently_show_all_results(self):
        for params in [
            {"salary_min": "-1"},
            {"salary_min": "oops"},
            {"salary_min": "20", "salary_max": "10"},
            {"work_mode": "hybrid"},
            {"sponsorship": "maybe"},
        ]:
            response = self.client.get(reverse("jobs_page"), params)
            self.assertTrue(response.context["search_form"].errors)
            self.assertEqual(response.context["jobs"], [])

    def test_empty_state_reset_and_saved_query(self):
        response = self.client.get(reverse("jobs_page"), {"title": "not-found"})
        self.assertContains(response, "No jobs match your filters")
        self.assertContains(response, "Reset search filters")
        self.assertEqual(len(self.client.get(reverse("jobs_page")).context["jobs"]), 2)
        self.assertContains(
            self.client.get(reverse("jobs_map_page"), {"title": "Engineer"}),
            "title=Engineer",
        )

    def test_map_excludes_invalid_coordinates_but_reports_unmapped_roles(self):
        for lat, lon in [(None, None), (91, 10), (10, 181)]:
            JobPosting.objects.create(
                title="Unmapped", status="open", latitude=lat, longitude=lon
            )
        response = self.client.get(reverse("jobs_map_page"))
        self.assertEqual(response.context["unmapped_count"], 3)
        self.assertEqual(
            {j["id"] for j in response.context["map_jobs"]},
            {self.match.pk, self.other.pk},
        )
        self.assertContains(response, "Preferred radius")

    def test_model_form_accepts_location(self):
        from .forms import JobPostingEditForm

        from .forms import JobPostingCreateForm

        self.assertIn("location", JobPostingCreateForm().fields)
        self.assertNotIn("status", JobPostingCreateForm().fields)
        self.assertIn("location", JobPostingEditForm().fields)
        self.assertIn("status", JobPostingEditForm().fields)
        self.assertFalse(JobSearchForm({"salary_min": "1.001"}).is_valid())

    def test_edit_form_preserves_skill_names(self):
        from .forms import JobPostingEditForm

        form = JobPostingEditForm(instance=self.match)
        self.assertEqual(form["required_skills"].value(), "Python, React")

    def test_cart_keeps_search_and_rejects_closed_jobs(self):
        response = self.client.post(
            reverse("add_to_cart", args=[self.match.pk]),
            {"search_query": "title=Python&work_mode=remote&next=https://example.com"},
        )
        self.assertEqual(response.url, "/jobs/?title=Python&work_mode=remote")
        self.assertIn(self.match.pk, self.client.session["job_cart"])
        self.match.status = "closed"
        self.match.save()
        self.assertEqual(
            self.client.post(reverse("add_to_cart", args=[self.match.pk])).status_code,
            404,
        )

    def test_unknown_and_partial_salary_bounds(self):
        self.match.salary_min = None
        self.match.salary_max = None
        self.match.save()
        self.assertEqual(
            len(self.client.get("/jobs/", {"salary_min": "0"}).context["jobs"]), 1
        )
        self.match.salary_max = 120000
        self.match.save()
        self.assertEqual(
            len(self.client.get("/jobs/", {"salary_min": "95000"}).context["jobs"]), 1
        )
        self.assertEqual(
            len(
                self.client.get(
                    "/jobs/", {"salary_min": "95000", "salary_max": "115000"}
                ).context["jobs"]
            ),
            0,
        )

    def test_malformed_legacy_skills_do_not_crash_search_or_edit(self):
        from .forms import JobPostingEditForm

        for skills in [{"Python": True}, ["Python", 1, None]]:
            self.match.required_skills = skills
            self.match.save()
            response = self.client.get("/jobs/", {"skills": "Python"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                len(response.context["jobs"]), int(isinstance(skills, list))
            )
            self.assertIsNotNone(JobPostingEditForm(instance=self.match))

    def test_empty_map_and_untrusted_text(self):
        response = self.client.get("/jobs/map/", {"title": "nothing"})
        self.assertContains(response, "No mapped jobs match these search filters")
        self.match.title = "<script>alert(1)</script>"
        self.match.save()
        response = self.client.get("/jobs/map/")
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;")

    def test_recruiters_keep_existing_access_restrictions(self):
        from django.contrib.auth.models import User
        from accounts.models import RecruiterProfile

        user = User.objects.create_user(username="review-recruiter")
        RecruiterProfile.objects.create(user=user)
        self.client.force_login(user)
        for route in ("jobs_page", "jobs_map_page"):
            self.assertRedirects(self.client.get(reverse(route)), reverse("home"))

    def test_search_preserves_applied_and_saved_states(self):
        from django.contrib.auth.models import User
        from accounts.models import JobSeekerProfile
        from applications.models import Application

        user = User.objects.create_user(username="review-seeker")
        profile = JobSeekerProfile.objects.create(user=user)
        Application.objects.create(job_seeker=profile, job_posting=self.match)
        self.client.force_login(user)
        session = self.client.session
        session["job_cart"] = [self.match.pk]
        session.save()
        response = self.client.get("/jobs/", {"title": "Python"})
        self.assertContains(response, "Applied")
        self.assertContains(response, "In cart")
        self.assertNotContains(response, "Add to cart")
