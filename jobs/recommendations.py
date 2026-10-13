from dataclasses import dataclass
from .models import JobPosting
from accounts.models import JobSeekerProfile
from applications.models import Application

MAX_RECOMMENDATIONS = 10 # don't recommend > 10 because don't want to overwhelm the user

@dataclass
class RecommendedJob:
    """
    A posting + skills it shares with the jobseeker

    Design decision: return a wrapper instead of setting attributes on the modell instance.
    The template needs 'matched_skills' show why a job was recommended
    """
    job: JobPosting
    matched_skills: list

def _matched_skills(required_skills, seeker_skills_folded):
    """
    Returns the posting's required skills that the seeker has
    """
    if not isinstance(required_skills, list):
        return []
    matched, seen =[], set()
    for skill in required_skills:
        if not isinstance(skill, str):
            continue
        skill_folded = skill.strip().casefold()
        if skill_folded and skill_folded in seeker_skills_folded and skill_folded not in seen:
            seen.add(skill_folded)
            matched.append(skill.strip())
    return matched

def recommend_jobs(profile, limit=MAX_RECOMMENDATIONS):
    """
    open postings sharing at least one skill with 'profile', best match first
    """
    seeker_skills ={skill.casefold() for skill in profile.skill_list}
    if not seeker_skills:
        return []
    applied_ids = profile.applications.values_list("job_posting_id", flat=True)
    postings =(
        JobPosting.objects.filter(status=JobPosting.Status.OPEN)
        .exclude(pk__in=applied_ids)
        .order_by("-created_at", "-pk")
    )
    recommendations =[]
    for job in postings:
        matched = _matched_skills(job.required_skills, seeker_skills)
        if matched:
            recommendations.append(RecommendedJob(job=job, matched_skills=matched))
    recommendations.sort(key=lambda rec: -len(rec.matched_skills))
    return recommendations[:limit]

MAX_CANDIDATES_PER_POSTING = 5

@dataclass
class RecommendedCandidate:
    profile: JobSeekerProfile
    matched_skills: list

@dataclass
class PostingRecommendations:
    """
    Candidates recommended for one posting
    """
    posting: JobPosting
    candidates: list

def recommend_candidates(recruiter, per_posting=MAX_CANDIDATES_PER_POSTING):
    """
    For each of the recruiter's open postings that lists required skills, return
    public candidates sharing at least one skill, best match (most matched skills) first
    """

    postings = list(
        JobPosting.objects.filter(recruiter=recruiter, status=JobPosting.Status.OPEN)
        .order_by("-created_at", "-pk")
    )
    if not postings:
        return []

    profiles = [
        (profile, {skill.casefold() for skill in profile.skill_list })
        for profile in JobSeekerProfile.objects.filter(
            privacy_level=JobSeekerProfile.PrivacyLevel.PUBLIC,
            user__is_active=True,
        )
        .select_related("user")
        .order_by("user__username")
    ]
    applied = set(
        Application.objects.filter(job_posting__in=postings).values_list(
            "job_posting_id", "job_seeker_id"
        )
    )
    results = []
    for posting in postings:
        if not isinstance(posting.required_skills, list) or not any(
            isinstance(s, str) and s.strip() for s in posting.required_skills
        ):
            continue
        candidates = []
        for profile, skills in profiles:
            if (posting.pk, profile.pk) in applied or not skills:
                continue
            matched = _matched_skills(posting.required_skills, skills)
            if matched:
                candidates.append(
                    RecommendedCandidate(profile=profile, matched_skills=matched)
                )
            candidates.sort(key=lambda rec: -len(rec.matched_skills))
            results.append(
                PostingRecommendations(posting=posting, candidates=candidates[:per_posting])
            )
        return results

