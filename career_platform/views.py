from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from accounts.models import JobSeekerProfile
from applications.models import Application
from jobs.models import JobPosting


def _is_recruiter(request):
    return request.user.is_authenticated and hasattr(request.user, 'recruiter_profile')

def home(request):
    return render(request, 'home.html')

def jobs_page(request):
    if _is_recruiter(request):
        return redirect('home')
    jobs = JobPosting.objects.filter(status=JobPosting.Status.OPEN).order_by('title')
    cart_ids = request.session.get('job_cart', [])

    # Build the set of job IDs this job seeker has already applied to so the listing card shows "Applied" instead of "Apply Now"
    applied_ids = set()
    if request.user.is_authenticated and hasattr(request.user, 'job_seeker_profile'):
        applied_ids = set(
            request.user.job_seeker_profile.applications
            .values_list('job_posting_id', flat=True)
        )
    return render(request, 'jobs.html', {'jobs': jobs, 'cart_ids': cart_ids, 'applied_ids': applied_ids})

def jobs_map_page(request):
    if _is_recruiter(request):
        return redirect('home')
    jobs = JobPosting.objects.filter(
        status=JobPosting.Status.OPEN,
        latitude__isnull=False,
        longitude__isnull=False,
    ).order_by('title')
    map_jobs = [
        {
            'title': job.title,
            'company': job.company_name,
            'latitude': job.latitude,
            'longitude': job.longitude,
            'url': job.get_absolute_url(),
        }
        for job in jobs
    ]
    return render(request, 'jobs_map.html', {'map_jobs': map_jobs})


@require_POST
def add_to_cart(request, job_id):
    if _is_recruiter(request):
        return redirect('home')
    get_object_or_404(JobPosting, pk=job_id)
    cart_ids = request.session.get('job_cart', [])
    if job_id not in cart_ids:
        cart_ids.append(job_id)
        request.session['job_cart'] = cart_ids
    return redirect('jobs_page')

def cart_page(request):
    if _is_recruiter(request):
        return redirect('home')
    cart_ids = request.session.get('job_cart', [])
    jobs_by_id = {
        job.pk: job
        for job in JobPosting.objects.filter(pk__in=cart_ids)
    }
    jobs = [jobs_by_id[job_id] for job_id in cart_ids if job_id in jobs_by_id]
    return render(request, 'cart.html', {'jobs': jobs})

@require_POST
def remove_from_cart(request, job_id):
    if _is_recruiter(request):
        return redirect('home')
    cart_ids = request.session.get('job_cart', [])
    request.session['job_cart'] = [saved_id for saved_id in cart_ids if saved_id != job_id]
    return redirect('cart_page')

def candidates_page(request):
    if not _is_recruiter(request):
        return redirect('home')
    candidates = JobSeekerProfile.objects.filter(
        privacy_level=JobSeekerProfile.PrivacyLevel.PUBLIC
    ).select_related('user').order_by('user__first_name', 'user__last_name')

    skills = request.GET.get('skills', '').strip()
    location = request.GET.get('location', '').strip()
    projects = request.GET.get('projects', '').strip()

    if skills:
        candidates = candidates.filter(skills__icontains=skills)
    if location:
        candidates = candidates.filter(location__icontains=location)
    if projects:
        candidates = candidates.filter(projects__icontains=projects)
    
    return render(request, 'candidates.html', {
        'candidates': candidates,
        'skills_query': skills,
        'location_query': location,
        'projects_query': projects,
        'search_performed': bool(skills or location or projects),
    })

def applications_page(request):
    applications = Application.objects.none()
    if request.user.is_authenticated:
        applications = Application.objects.filter(
            job_seeker__user=request.user
        ).select_related('job_posting').order_by('-created_at')
    return render(request, 'applications.html', {'applications': applications})
