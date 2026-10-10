from dataclasses import dataclass
from .models import JobPosting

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
