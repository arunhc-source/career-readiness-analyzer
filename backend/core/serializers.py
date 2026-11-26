from django.contrib.auth import get_user_model, password_validation
from rest_framework import serializers

from .models import (Job, JobSkill, LearningResource, Resume, ResourceProgress,
                     Skill, SkillGapReport, StudentProfile, StudentSkill)

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    full_name = serializers.CharField(max_length=120)

    def validate_email(self, value):
        value = value.lower()
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    def create(self, data):
        user = User.objects.create_user(username=data["email"], email=data["email"],
                                        password=data["password"])
        StudentProfile.objects.create(user=user, full_name=data["full_name"])
        return user


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name", "category"]


class StudentSkillSerializer(serializers.ModelSerializer):
    skill = SkillSerializer(read_only=True)
    skill_id = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(), source="skill", write_only=True)

    class Meta:
        model = StudentSkill
        fields = ["id", "skill", "skill_id", "level", "source"]

    def validate_level(self, value):
        if not 1 <= value <= 5:
            raise serializers.ValidationError("Level must be between 1 and 5.")
        return value


class JobSkillSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="skill_id")
    name = serializers.CharField(source="skill.name")
    category = serializers.CharField(source="skill.category")

    class Meta:
        model = JobSkill
        fields = ["id", "name", "category", "importance"]


class JobSerializer(serializers.ModelSerializer):
    skills = JobSkillSerializer(source="job_skills", many=True, read_only=True)
    level_display = serializers.CharField(source="get_level_display", read_only=True)

    class Meta:
        model = Job
        fields = ["id", "title", "company", "location", "level", "level_display",
                  "description", "apply_url", "skills"]


class ProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    skills = serializers.SerializerMethodField()
    target_job_detail = JobSerializer(source="target_job", read_only=True)

    class Meta:
        model = StudentProfile
        fields = ["email", "full_name", "branch", "graduation_year",
                  "target_job", "target_job_detail", "skills"]

    def get_skills(self, obj):
        qs = StudentSkill.objects.filter(user=obj.user).select_related("skill")
        return StudentSkillSerializer(qs, many=True).data


class ResourceSerializer(serializers.ModelSerializer):
    skill_name = serializers.CharField(source="skill.name", read_only=True)
    status = serializers.SerializerMethodField()

    class Meta:
        model = LearningResource
        fields = ["id", "skill", "skill_name", "title", "url", "provider",
                  "resource_type", "is_free", "status"]

    def get_status(self, obj):
        statuses = self.context.get("statuses", {})
        return statuses.get(obj.id, "not_started")


class ResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = ["id", "file", "uploaded_at"]


class ReportSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job.title", read_only=True)
    company = serializers.CharField(source="job.company", read_only=True)

    class Meta:
        model = SkillGapReport
        fields = ["id", "job", "job_title", "company", "match_percentage",
                  "matched_skills", "missing_skills", "created_at"]


class ProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResourceProgress
        fields = ["resource", "status", "updated_at"]
