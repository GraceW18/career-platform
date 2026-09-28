from django.test import TestCase
from jobs.forms import JobPostingCreateForm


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
