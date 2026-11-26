"""Skill-gap analysis (pseudocode steps 5-6: compare with job requirements, find gaps)."""
from ..models import Job, JobSkill, LearningResource, ResourceProgress, StudentSkill

WEIGHTS = {"required": 2, "preferred": 1}


def user_skill_ids(user) -> set:
    return set(StudentSkill.objects.filter(user=user).values_list("skill_id", flat=True))


def compute_gap(skill_ids: set, job: Job) -> dict:
    """Weighted match: required skills count double, preferred skills count once."""
    matched, missing = [], []
    total = got = 0
    for js in job.job_skills.select_related("skill"):
        weight = WEIGHTS.get(js.importance, 1)
        item = {"id": js.skill_id, "name": js.skill.name,
                "category": js.skill.category, "importance": js.importance}
        total += weight
        if js.skill_id in skill_ids:
            got += weight
            matched.append(item)
        else:
            missing.append(item)
    pct = round(100 * got / total, 1) if total else 0.0
    missing.sort(key=lambda s: (s["importance"] != "required", s["name"]))
    return {"job_id": job.id, "match_percentage": pct, "matched": matched, "missing": missing}


def rank_jobs(user, limit=None):
    ids = user_skill_ids(user)
    rows = []
    for job in Job.objects.prefetch_related("job_skills__skill"):
        gap = compute_gap(ids, job)
        rows.append({"job": job, **gap})
    rows.sort(key=lambda r: r["match_percentage"], reverse=True)
    return rows[:limit] if limit else rows


def learning_progress(user, skill_ids=None) -> dict:
    """Share of learning resources (optionally for given skills) the student completed."""
    resources = LearningResource.objects.all()
    if skill_ids is not None:
        resources = resources.filter(skill_id__in=skill_ids)
    total = resources.count()
    done = ResourceProgress.objects.filter(
        user=user, status="completed", resource__in=resources).count()
    pct = round(100 * done / total, 1) if total else 0.0
    return {"completed": done, "total": total, "percentage": pct}


def mark_skill_if_course_done(user, resource: LearningResource) -> bool:
    """When every resource of a skill is completed the skill is added to the profile."""
    siblings = LearningResource.objects.filter(skill=resource.skill)
    done = ResourceProgress.objects.filter(
        user=user, status="completed", resource__in=siblings).count()
    if siblings.count() and done == siblings.count():
        _, created = StudentSkill.objects.get_or_create(
            user=user, skill=resource.skill, defaults={"level": 2, "source": "learning"})
        return created
    return False
