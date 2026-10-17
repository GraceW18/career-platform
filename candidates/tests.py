from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from accounts.forms import JobSeekerProfileForm
from accounts.models import JobSeekerProfile, RecruiterProfile
from applications.models import Application
from jobs.models import JobPosting
from .models import CandidateSearchMatch, SavedCandidateSearch
from .search import search_candidates
from .services import save_search


class RecruiterDiscoveryTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner")
        self.recruiter = RecruiterProfile.objects.create(
            user=self.owner, company_name="Owner Co"
        )
        self.other_user = User.objects.create_user(username="other-owner")
        self.other = RecruiterProfile.objects.create(
            user=self.other_user, company_name="Other Co"
        )
        self.profile = self.candidate("existing")
        self.job = JobPosting.objects.create(
            recruiter=self.recruiter, title="Engineer", status="open"
        )
        self.other_job = JobPosting.objects.create(
            recruiter=self.other, title="Other job", status="open"
        )
        self.data = {
            "name": "Atlanta Python",
            "skills": "Python",
            "location": "Atlanta",
            "projects": "API",
        }
        self.client.force_login(self.owner)

    def candidate(self, name, **extra):
        user = User.objects.create_user(username=name, email=f"{name}@example.test")
        return JobSeekerProfile.objects.create(
            user=user,
            **{
                "headline": "Engineer",
                "skills": ["Python", "SQL"],
                "location": "Atlanta",
                "projects": "API service",
                "latitude": 33.77,
                "longitude": -84.39,
                **extra,
            },
        )

    def test_saved_search_reuses_validated_directory_filters(self):
        response = self.client.post(reverse("candidates:save_search"), self.data)
        self.assertRedirects(response, reverse("candidates:saved_searches"))
        search = SavedCandidateSearch.objects.get()
        self.assertEqual(search.recruiter, self.recruiter)
        self.assertIsNotNone(search.matches.get().read_at)
        response = self.client.get(search.get_absolute_url())
        self.assertEqual(
            [item.pk for item in response.context["candidates"]], [self.profile.pk]
        )
        self.assertContains(response, 'value="Python"')
        self.assertContains(
            self.client.get(reverse("candidates:saved_searches")), search.name
        )

    def test_duplicate_case_and_whitespace_does_not_reset_read_state(self):
        search, _ = save_search(self.recruiter, self.data)
        new = self.candidate("new")
        duplicate, created = save_search(
            self.recruiter,
            {
                **self.data,
                "name": "Another name",
                "skills": " python ",
                "location": "ATLANTA",
            },
        )
        self.assertFalse(created)
        self.assertEqual(search.pk, duplicate.pk)
        self.assertIsNone(search.matches.get(candidate=new).read_at)
        self.assertEqual(SavedCandidateSearch.objects.count(), 1)

    def test_new_match_updates_badge_and_notifications_without_duplicates(self):
        search, _ = save_search(self.recruiter, self.data)
        new = self.candidate("new-match")
        new.save()
        self.assertEqual(search.matches.filter(read_at__isnull=True).count(), 1)
        self.assertContains(self.client.get("/"), "1 new matches")
        response = self.client.get(reverse("notifications_page"))
        self.assertContains(response, "new-match")
        self.assertContains(response, search.name)
        self.client.get(reverse("notifications_page"))
        self.assertEqual(search.matches.count(), 2)

    def test_existing_candidate_becoming_match_notifies_once(self):
        search, _ = save_search(self.recruiter, {**self.data, "skills": "Rust"})
        self.profile.skills = ["Rust"]
        self.profile.save()
        self.assertEqual(search.matches.filter(read_at__isnull=True).count(), 1)
        self.client.post(reverse("candidates:mark_read", args=[search.pk]))
        self.profile.headline = "Senior Engineer"
        self.profile.save()
        self.assertFalse(search.matches.filter(read_at__isnull=True).exists())

    def test_private_and_inactive_profiles_never_leak_through_notifications(self):
        search, _ = save_search(self.recruiter, self.data)
        new = self.candidate("private-new")
        new.privacy_level = "private"
        new.save()
        self.assertFalse(search.matches.filter(candidate=new).exists())
        self.assertNotContains(
            self.client.get(reverse("notifications_page")), "private-new"
        )
        new.privacy_level = "public"
        new.save()
        new.user.is_active = False
        new.user.save()
        self.assertFalse(search.matches.filter(candidate=new).exists())
        self.assertNotContains(self.client.get("/candidates/"), "private-new")

    def test_nonmatching_changes_remove_alert_and_reentry_is_new(self):
        search, _ = save_search(self.recruiter, self.data)
        self.profile.location = "Boston"
        self.profile.save()
        self.assertFalse(search.matches.exists())
        self.profile.location = "Atlanta"
        self.profile.save()
        self.assertIsNone(search.matches.get().read_at)

    def test_bulk_updates_require_command_but_private_matches_are_hidden_immediately(self):
        search, _ = save_search(self.recruiter, {**self.data, "skills": "Rust"})
        JobSeekerProfile.objects.filter(pk=self.profile.pk).update(skills=["Rust"])
        call_command("refresh_candidate_searches", verbosity=0)
        self.assertEqual(search.matches.count(), 1)
        JobSeekerProfile.objects.filter(pk=self.profile.pk).update(
            privacy_level="private"
        )
        response = self.client.get(reverse("notifications_page"))
        self.assertEqual(list(response.context["saved_search_matches"]), [])
        response = self.client.get(reverse("candidates:saved_searches"))
        self.assertEqual(list(response.context["match_page"]), [])
        self.assertEqual(response.context["unread_search_matches"], 0)
        self.assertTrue(search.matches.exists())
        call_command("refresh_candidate_searches", verbosity=0)
        self.assertFalse(search.matches.exists())

    def test_page_loads_never_scan_candidates_or_reconcile_even_with_no_matches(self):
        search, _ = save_search(self.recruiter, {**self.data, "skills": "Rust"})
        JobSeekerProfile.objects.filter(pk=self.profile.pk).update(skills=["Rust"])
        with patch("candidates.services.public_candidates") as candidate_scan:
            for route in ("notifications_page", "candidates:saved_searches"):
                for parameters in ({}, {"force": "1"}):
                    response = self.client.get(reverse(route), parameters)
                    self.assertEqual(response.status_code, 200)
                    self.assertFalse(search.matches.exists())
            candidate_scan.assert_not_called()
        call_command("refresh_candidate_searches", verbosity=0)
        self.assertEqual(search.matches.count(), 1)

    def test_owner_only_mutations_and_post_only(self):
        search, _ = save_search(self.recruiter, self.data)
        for route in ["delete_search", "mark_read"]:
            url = reverse(f"candidates:{route}", args=[search.pk])
            self.assertEqual(self.client.get(url).status_code, 405)
            self.client.force_login(self.other_user)
            self.assertEqual(self.client.post(url).status_code, 404)
            self.client.force_login(self.owner)
        self.assertTrue(SavedCandidateSearch.objects.filter(pk=search.pk).exists())
        self.client.force_login(self.other_user)
        self.assertNotContains(
            self.client.get(reverse("candidates:saved_searches")), search.name
        )

    def test_csrf_required_and_delete_cascades(self):
        search, _ = save_search(self.recruiter, self.data)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.owner)
        self.assertEqual(
            csrf_client.post(
                reverse("candidates:delete_search", args=[search.pk])
            ).status_code,
            403,
        )
        self.client.post(reverse("candidates:delete_search", args=[search.pk]))
        self.assertFalse(CandidateSearchMatch.objects.exists())

    def test_invalid_search_and_seeker_cannot_save(self):
        response = self.client.post(
            reverse("candidates:save_search"), {**self.data, "name": " "}
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(SavedCandidateSearch.objects.exists())
        response = self.client.get("/candidates/", {"skills": "a" * 256})
        self.assertEqual(response.context["candidates"], [])
        self.client.force_login(self.profile.user)
        self.assertRedirects(
            self.client.post(reverse("candidates:save_search"), self.data), "/"
        )

    def test_literal_matching_escaping_and_malformed_skills(self):
        self.profile.skills = {"Python": True}
        self.profile.save()
        form, matches = search_candidates(
            {"skills": "pYtH", "projects": "api", "location": "atl"}
        )
        self.assertEqual([item.pk for item in matches], [self.profile.pk])
        form, matches = search_candidates({"skills": "%_"})
        self.assertEqual(matches, [])
        self.client.post(
            reverse("candidates:save_search"),
            {**self.data, "name": "<script>alert(1)</script>"},
        )
        self.assertNotContains(
            self.client.get(reverse("candidates:saved_searches")),
            "<script>alert(1)</script>",
        )

    def test_database_prevents_duplicate_match_rows(self):
        search, _ = save_search(self.recruiter, self.data)
        with self.assertRaises(IntegrityError), transaction.atomic():
            CandidateSearchMatch.objects.create(search=search, candidate=self.profile)

    def test_map_deduplicates_applicants_and_is_scoped_to_owned_jobs(self):
        Application.objects.create(job_seeker=self.profile, job_posting=self.job)
        job2 = JobPosting.objects.create(recruiter=self.recruiter, title="Second role")
        Application.objects.create(job_seeker=self.profile, job_posting=job2)
        outsider = self.candidate("outsider")
        Application.objects.create(job_seeker=outsider, job_posting=self.other_job)
        response = self.client.get(reverse("candidates:applicant_map"))
        self.assertEqual(response.context["mapped_count"], 1)
        self.assertEqual(len(response.context["candidates"]), 1)
        self.assertNotContains(response, "outsider")
        response = self.client.get(
            reverse("candidates:applicant_map"), {"job": self.other_job.pk}
        )
        self.assertTrue(response.context["form"].errors)
        self.assertEqual(response.context["map_candidates"], [])

    def test_map_allows_private_applicants_but_not_unrelated_profiles(self):
        self.profile.privacy_level = "private"
        self.profile.save()
        Application.objects.create(job_seeker=self.profile, job_posting=self.job)
        response = self.client.get(
            reverse("candidates:applicant_map"), {"job": self.job.pk}
        )
        self.assertEqual(response.context["mapped_count"], 1)
        self.client.force_login(self.other_user)
        self.assertEqual(
            self.client.get(reverse("candidates:applicant_map")).context[
                "mapped_count"
            ],
            0,
        )
        self.client.force_login(self.profile.user)
        self.assertRedirects(self.client.get(reverse("candidates:applicant_map")), "/")
        self.client.logout()
        self.assertEqual(
            self.client.get(reverse("candidates:applicant_map")).status_code, 302
        )

    def test_map_handles_missing_invalid_zero_and_rounded_coordinates(self):
        for index, coords in enumerate(
            [
                (None, None),
                (91, 0),
                (0, 181),
                (float("inf"), 0),
                (0, 0),
                (33.77777, -84.39999),
            ]
        ):
            profile = self.candidate(
                f"coords-{index}", latitude=coords[0], longitude=coords[1]
            )
            Application.objects.create(job_seeker=profile, job_posting=self.job)
        response = self.client.get(reverse("candidates:applicant_map"))
        self.assertEqual(response.context["unmapped_count"], 4)
        self.assertEqual(response.context["mapped_count"], 2)
        points = response.context["map_candidates"]
        self.assertEqual(
            (points[-1]["latitude"], points[-1]["longitude"]), (33.78, -84.4)
        )
        self.assertEqual(points[0]["latitude"], 0)

    def test_profile_form_accepts_optional_locations_and_rejects_bad_pairs(self):
        base = {
            "headline": "Engineer",
            "email": "person@example.test",
            "privacy_level": "public",
            "skills": "Python",
            "location": "Atlanta",
        }
        for extra in [
            {"latitude": 1},
            {"longitude": 1},
            {"latitude": "nan", "longitude": 0},
            {"latitude": 91, "longitude": 0},
        ]:
            with self.subTest(extra=extra):
                self.assertFalse(
                    JobSeekerProfileForm(
                        {**base, **extra}, instance=self.profile
                    ).is_valid()
                )
        form = JobSeekerProfileForm(
            {**base, "latitude": "33.77777", "longitude": "-84.39999"},
            instance=self.profile,
        )
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.profile.refresh_from_db()
        self.assertEqual(
            (self.profile.latitude, self.profile.longitude), (33.78, -84.4)
        )
        form = JobSeekerProfileForm(base, instance=self.profile)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.assertIsNone(self.profile.latitude)
