from django.contrib import admin

from . import models


class JobSkillInline(admin.TabularInline):
    model = models.JobSkill
    extra = 1


@admin.register(models.Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "location", "level")
    search_fields = ("title", "company")
    inlines = [JobSkillInline]


@admin.register(models.Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "aliases")
    list_filter = ("category",)
    search_fields = ("name", "aliases")


@admin.register(models.LearningResource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "skill", "provider", "resource_type")
    list_filter = ("resource_type", "provider")
    search_fields = ("title",)


admin.site.register(models.StudentProfile)
admin.site.register(models.StudentSkill)
admin.site.register(models.Resume)
admin.site.register(models.SkillGapReport)
admin.site.register(models.ResourceProgress)
