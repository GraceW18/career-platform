from django.shortcuts import get_object_or_404, render

from .models import JobPosting

# Create your views here.


def job_detail(request, job_id):
	job = get_object_or_404(JobPosting, id=job_id)
	return render(request, "jobs/job_detail.html", {"job": job})
