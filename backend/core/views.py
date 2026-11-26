import os

from django.conf import settings
from django.db.models import Q
from rest_framework import generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (Job, LearningResource, Resume, ResourceProgress, Skill,
                     SkillGapReport, StudentProfile, StudentSkill)
from .serializers import (JobSerializer, ProfileSerializer, ProgressSerializer,
                          RegisterSerializer, ReportSerializer, ResourceSerializer,
                          SkillSerializer, StudentSkillSerializer)
from .services import analysis, coach, courses, live_jobs, nlp, resume_parser, youtube


def get_profile(user):
    profile, _ = StudentProfile.objects.get_or_create(user=user, defaults={"full_name": user.username})
    return profile


# ---------------------------------------------------------------- auth -------
class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = ser.save()
        return Response({"id": user.id, "email": user.email}, status=status.HTTP_201_CREATED)


class MeView(APIView):
    def get(self, request):
        return Response(ProfileSerializer(get_profile(request.user)).data)


# ------------------------------------------------------------- profile -------
class ProfileView(APIView):
    def get(self, request):
        return Response(ProfileSerializer(get_profile(request.user)).data)

    def put(self, request):
        ser = ProfileSerializer(get_profile(request.user), data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)


class SkillListView(generics.ListAPIView):
    serializer_class = SkillSerializer

    def get_queryset(self):
        qs = Skill.objects.all()
        q = self.request.query_params.get("q")
        cat = self.request.query_params.get("category")
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(aliases__icontains=q))
        if cat:
            qs = qs.filter(category=cat)
        return qs


class StudentSkillCreateView(generics.CreateAPIView):
    serializer_class = StudentSkillSerializer

    def create(self, request, *args, **kwargs):
        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        obj, created = StudentSkill.objects.update_or_create(
            user=request.user, skill=ser.validated_data["skill"],
            defaults={"level": ser.validated_data.get("level", 3), "source": "manual"})
        return Response(StudentSkillSerializer(obj).data,
                        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class StudentSkillDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = StudentSkillSerializer

    def get_queryset(self):
        return StudentSkill.objects.filter(user=self.request.user)


# -------------------------------------------------------------- resume -------
class ResumeUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        latest = Resume.objects.filter(user=request.user).first()
        return Response({"file": latest.file.name if latest else None,
                         "uploaded_at": latest.uploaded_at if latest else None})

    def post(self, request):
        upload = request.FILES.get("file")
        if not upload:
            return Response({"detail": "No file uploaded (field name: 'file')."}, status=400)
        ext = os.path.splitext(upload.name)[1].lower()
        if ext not in resume_parser.ALLOWED_EXTENSIONS:
            return Response({"detail": "Unsupported file type. Upload PDF, DOCX or TXT."}, status=400)
        if upload.size > settings.MAX_RESUME_SIZE_MB * 1024 * 1024:
            return Response({"detail": f"File exceeds {settings.MAX_RESUME_SIZE_MB} MB."}, status=400)

        resume = Resume.objects.create(user=request.user, file=upload)
        try:
            text = resume_parser.extract_text(resume.file.path)
        except resume_parser.ResumeParseError as exc:
            resume.delete()
            return Response({"detail": str(exc)}, status=400)
        resume.extracted_text = text
        resume.save(update_fields=["extracted_text"])

        detected = nlp.extract_skills(text, Skill.objects.all())
        added = []
        for skill in detected:
            _, created = StudentSkill.objects.get_or_create(
                user=request.user, skill=skill, defaults={"level": 3, "source": "resume"})
            if created:
                added.append(skill)
        return Response({
            "detected": SkillSerializer(detected, many=True).data,
            "newly_added": SkillSerializer(added, many=True).data,
            "characters_read": len(text),
        }, status=status.HTTP_201_CREATED)


# ----------------------------------------------------------------- jobs ------
class JobListView(generics.ListAPIView):
    serializer_class = JobSerializer

    def get_queryset(self):
        qs = Job.objects.prefetch_related("job_skills__skill")
        q = self.request.query_params.get("q")
        level = self.request.query_params.get("level")
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(company__icontains=q) |
                           Q(skills__name__icontains=q)).distinct()
        if level:
            qs = qs.filter(level=level)
        return qs


class JobDetailView(generics.RetrieveAPIView):
    serializer_class = JobSerializer
    queryset = Job.objects.prefetch_related("job_skills__skill")


class RecommendedJobsView(APIView):
    def get(self, request):
        rows = analysis.rank_jobs(request.user, limit=int(request.query_params.get("limit", 20)))
        return Response([{**JobSerializer(r["job"]).data,
                          "match_percentage": r["match_percentage"],
                          "missing_count": len(r["missing"])} for r in rows])


class AnalyzeJobView(APIView):
    """Compare the student's skills with a job and store a SkillGapReport."""

    def post(self, request, pk):
        try:
            job = Job.objects.prefetch_related("job_skills__skill").get(pk=pk)
        except Job.DoesNotExist:
            return Response({"detail": "Job not found."}, status=404)
        gap = analysis.compute_gap(analysis.user_skill_ids(request.user), job)
        report = SkillGapReport.objects.create(
            user=request.user, job=job, match_percentage=gap["match_percentage"],
            matched_skills=gap["matched"], missing_skills=gap["missing"])

        missing_ids = [m["id"] for m in gap["missing"]]
        resources = LearningResource.objects.filter(skill_id__in=missing_ids).select_related("skill")
        statuses = dict(ResourceProgress.objects.filter(
            user=request.user, resource__in=resources).values_list("resource_id", "status"))
        return Response({
            "report": ReportSerializer(report).data,
            "job": JobSerializer(job).data,
            "resources": ResourceSerializer(resources, many=True, context={"statuses": statuses}).data,
        }, status=status.HTTP_201_CREATED)


class ReportListView(generics.ListAPIView):
    serializer_class = ReportSerializer

    def get_queryset(self):
        return SkillGapReport.objects.filter(user=self.request.user).select_related("job")[:50]


# ------------------------------------------------------------ resources ------
class ResourceListView(APIView):
    def get(self, request):
        qs = LearningResource.objects.select_related("skill")
        skill = request.query_params.get("skill")
        if skill:
            qs = qs.filter(skill_id=skill)
        if request.query_params.get("missing_for_target") == "1":
            target = get_profile(request.user).target_job
            if target:
                gap = analysis.compute_gap(analysis.user_skill_ids(request.user), target)
                qs = qs.filter(skill_id__in=[m["id"] for m in gap["missing"]])
        statuses = dict(ResourceProgress.objects.filter(user=request.user)
                        .values_list("resource_id", "status"))
        data = ResourceSerializer(qs, many=True, context={"statuses": statuses}).data
        live = []
        if request.query_params.get("live") == "1" and skill:
            name = Skill.objects.filter(pk=skill).values_list("name", flat=True).first()
            if name:
                live = youtube.search_videos(f"{name} tutorial for beginners")
        return Response({"results": data, "live": live,
                         "live_enabled": bool(settings.YOUTUBE_API_KEY)})


class ProgressView(APIView):
    def get(self, request):
        qs = ResourceProgress.objects.filter(user=request.user)
        return Response(ProgressSerializer(qs, many=True).data)

    def post(self, request):
        ser = ProgressSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        resource = ser.validated_data["resource"]
        obj, _ = ResourceProgress.objects.update_or_create(
            user=request.user, resource=resource,
            defaults={"status": ser.validated_data["status"]})
        skill_added = (obj.status == "completed"
                       and analysis.mark_skill_if_course_done(request.user, resource))
        return Response({**ProgressSerializer(obj).data,
                         "skill_added": resource.skill.name if skill_added else None})


# ------------------------------------------------------------ dashboard ------
class DashboardView(APIView):
    """Pseudocode step 9: skill gaps + recommended resources + progress on one screen."""

    def get(self, request):
        profile = get_profile(request.user)
        ids = analysis.user_skill_ids(request.user)
        ranked = analysis.rank_jobs(request.user)

        target = profile.target_job
        focus_gap = analysis.compute_gap(ids, target) if target else (ranked[0] if ranked else None)
        focus_job = target or (ranked[0]["job"] if ranked else None)

        missing_ids = [m["id"] for m in focus_gap["missing"]] if focus_gap else []
        resources = LearningResource.objects.filter(skill_id__in=missing_ids).select_related("skill")
        statuses = dict(ResourceProgress.objects.filter(user=request.user)
                        .values_list("resource_id", "status"))

        return Response({
            "name": profile.full_name,
            "skills_count": len(ids),
            "readiness_score": focus_gap["match_percentage"] if focus_gap else 0,
            "focus_job": JobSerializer(focus_job).data if focus_job else None,
            "is_target": bool(target),
            "matched": focus_gap["matched"] if focus_gap else [],
            "missing": focus_gap["missing"] if focus_gap else [],
            "top_jobs": [{**JobSerializer(r["job"]).data,
                          "match_percentage": r["match_percentage"]} for r in ranked[:5]],
            "recommended_resources": ResourceSerializer(
                resources[:8], many=True, context={"statuses": statuses}).data,
            "learning_progress": analysis.learning_progress(request.user),
            "reports_count": SkillGapReport.objects.filter(user=request.user).count(),
            "insight": coach.insight(coach.build_context(request.user)),
        })


# ------------------------------------------------- live jobs / courses / coach --
class LiveJobsView(APIView):
    """Real-time vacancies from public APIs, scored against the student's skills."""

    def get(self, request):
        q = request.query_params.get("q", "").strip() or coach.default_query(request.user)
        location = request.query_params.get("location", "").strip()
        scope = request.query_params.get("scope", "all")
        sort = request.query_params.get("sort", "match")
        found = live_jobs.search(q, location)
        jobs = live_jobs.enrich(found["jobs"], list(Skill.objects.all()),
                                analysis.user_skill_ids(request.user))
        jobs = live_jobs.sort_jobs(live_jobs.apply_scope(jobs, scope), sort)
        return Response({
            "query": q, "scope": scope, "total": len(jobs), "jobs": jobs[:60],
            "sources": found["sources"],
            "platform_links": live_jobs.platform_links(q, location or "Bengaluru"),
        })


class CourseSearchView(APIView):
    """Free courses for any topic across many platforms (+ live YouTube if configured)."""

    def get(self, request):
        q = request.query_params.get("q", "").strip()
        data = courses.find_courses(q)
        data["live"] = youtube.search_videos(f"{data['query']} tutorial for beginners") \
            if request.query_params.get("live", "1") == "1" else []
        data["live_enabled"] = bool(settings.YOUTUBE_API_KEY)
        return Response(data)


class CoachView(APIView):
    def post(self, request):
        message = str(request.data.get("message", "")).strip()
        if not message:
            return Response({"detail": "Message is required."}, status=400)
        return Response(coach.reply(request.user, message, request.data.get("history")))

    def get(self, request):
        ctx = coach.build_context(request.user)
        return Response({"insight": coach.insight(ctx), "suggestions": coach.SUGGESTIONS,
                         "name": ctx["name"]})
