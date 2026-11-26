from django.conf import settings
from django.db import models


class Skill(models.Model):
    CATEGORIES = [
        ("programming", "Programming Language"),
        ("web", "Web Development"),
        ("database", "Database"),
        ("tools", "Tools & DevOps"),
        ("cs", "CS Fundamentals"),
        ("data", "Data & AI"),
        ("soft", "Soft Skill"),
    ]
    name = models.CharField(max_length=80, unique=True)
    category = models.CharField(max_length=20, choices=CATEGORIES, default="programming")
    aliases = models.CharField(
        max_length=300, blank=True,
        help_text="Comma-separated alternative spellings used by the resume parser.",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def terms(self):
        """All strings that identify this skill in free text."""
        extra = [a.strip() for a in self.aliases.split(",") if a.strip()]
        return [self.name, *extra]


class Job(models.Model):
    LEVELS = [("intern", "Internship"), ("entry", "Entry Level"), ("junior", "Junior")]
    title = models.CharField(max_length=140)
    company = models.CharField(max_length=140)
    location = models.CharField(max_length=100, default="Bengaluru")
    level = models.CharField(max_length=10, choices=LEVELS, default="entry")
    description = models.TextField(blank=True)
    apply_url = models.URLField(blank=True)
    skills = models.ManyToManyField(Skill, through="JobSkill", related_name="jobs")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} @ {self.company}"


class JobSkill(models.Model):
    IMPORTANCE = [("required", "Required"), ("preferred", "Preferred")]
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="job_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    importance = models.CharField(max_length=10, choices=IMPORTANCE, default="required")

    class Meta:
        unique_together = ("job", "skill")


class LearningResource(models.Model):
    TYPES = [("video", "Video"), ("course", "Course"), ("docs", "Documentation")]
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="resources")
    title = models.CharField(max_length=200)
    url = models.URLField(max_length=500)
    provider = models.CharField(max_length=80, default="YouTube")
    resource_type = models.CharField(max_length=10, choices=TYPES, default="video")
    is_free = models.BooleanField(default=True)

    class Meta:
        ordering = ["skill__name", "id"]

    def __str__(self):
        return self.title


class StudentProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    full_name = models.CharField(max_length=120, blank=True)
    branch = models.CharField(max_length=80, blank=True, default="Computer Science & Engineering")
    graduation_year = models.PositiveIntegerField(null=True, blank=True)
    target_job = models.ForeignKey(Job, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return self.full_name or self.user.username


class StudentSkill(models.Model):
    SOURCES = [("manual", "Entered manually"), ("resume", "Extracted from resume"), ("learning", "Completed learning")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    level = models.PositiveSmallIntegerField(default=3, help_text="1 (beginner) to 5 (expert)")
    source = models.CharField(max_length=10, choices=SOURCES, default="manual")
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "skill")
        ordering = ["skill__name"]


class Resume(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resumes")
    file = models.FileField(upload_to="resumes/")
    extracted_text = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]


class SkillGapReport(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="reports")
    match_percentage = models.FloatField()
    matched_skills = models.JSONField(default=list)
    missing_skills = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class ResourceProgress(models.Model):
    STATUS = [("not_started", "Not started"), ("in_progress", "In progress"), ("completed", "Completed")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="progress")
    resource = models.ForeignKey(LearningResource, on_delete=models.CASCADE, related_name="progress")
    status = models.CharField(max_length=12, choices=STATUS, default="not_started")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "resource")
