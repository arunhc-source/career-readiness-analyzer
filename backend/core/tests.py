import io

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Job, Skill, StudentSkill
from .services import analysis, nlp

User = get_user_model()


class NLPTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)

    def names(self, text):
        return {s.name for s in nlp.extract_skills(text, Skill.objects.all())}

    def test_basic_extraction_and_aliases(self):
        found = self.names("Built REST APIs using Django REST Framework, Postgres and ReactJS.")
        self.assertTrue({"Django", "REST API", "PostgreSQL", "React"} <= found)

    def test_java_is_not_javascript_and_sql_not_postgresql(self):
        found = self.names("Experienced in JavaScript and PostgreSQL")
        self.assertIn("JavaScript", found)
        self.assertNotIn("Java", found)
        self.assertNotIn("SQL", found)

    def test_special_characters(self):
        found = self.names("Languages: C, C++, C#. Frameworks: Node.js.")
        self.assertTrue({"C", "C++", "C#", "Node.js"} <= found)

    def test_lowercase_c_is_not_a_skill(self):
        self.assertNotIn("C", self.names("a c b and c d"))


class AnalysisTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)

    def test_weighted_gap(self):
        job = Job.objects.get(title="Junior Python Developer")
        py = Skill.objects.get(name="Python")
        gap = analysis.compute_gap({py.id}, job)
        # Python (required, weight 2) out of total 5*2 + 3*1 = 13
        self.assertEqual(gap["match_percentage"], round(100 * 2 / 13, 1))
        self.assertEqual(len(gap["matched"]), 1)
        self.assertEqual(gap["missing"][0]["importance"], "required")

    def test_full_match_is_100(self):
        job = Job.objects.get(title="Junior Python Developer")
        ids = set(job.skills.values_list("id", flat=True))
        self.assertEqual(analysis.compute_gap(ids, job)["match_percentage"], 100.0)


class APIFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)

    def setUp(self):
        self.c = APIClient()
        r = self.c.post("/api/auth/register/", {"email": "asha@example.com",
                        "password": "Str0ng!Pass99", "full_name": "Asha K"}, format="json")
        self.assertEqual(r.status_code, 201)
        r = self.c.post("/api/auth/login/", {"username": "asha@example.com",
                        "password": "Str0ng!Pass99"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.c.credentials(HTTP_AUTHORIZATION="Bearer " + r.data["access"])

    def test_requires_auth(self):
        self.assertEqual(APIClient().get("/api/dashboard/").status_code, 401)

    def test_duplicate_and_weak_password(self):
        r = APIClient().post("/api/auth/register/", {"email": "asha@example.com",
                             "password": "Str0ng!Pass99", "full_name": "x"}, format="json")
        self.assertEqual(r.status_code, 400)
        r = APIClient().post("/api/auth/register/", {"email": "b@example.com",
                             "password": "123", "full_name": "x"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_skill_gap_flow(self):
        py = Skill.objects.get(name="Python")
        r = self.c.post("/api/profile/skills/", {"skill_id": py.id, "level": 4}, format="json")
        self.assertEqual(r.status_code, 201)
        job = Job.objects.get(title="Backend Developer (Django)")
        r = self.c.post(f"/api/jobs/{job.id}/analyze/")
        self.assertEqual(r.status_code, 201)
        self.assertGreater(len(r.data["report"]["missing_skills"]), 0)
        self.assertGreater(len(r.data["resources"]), 0)
        self.assertEqual(self.c.get("/api/reports/").data[0]["job"], job.id)

    def test_resume_upload_extracts_skills(self):
        text = b"Skills: Python, Django, PostgreSQL, Git, Docker. Strong communication skills."
        f = SimpleUploadedFile("resume.txt", text, content_type="text/plain")
        r = self.c.post("/api/resume/", {"file": f}, format="multipart")
        self.assertEqual(r.status_code, 201, r.data)
        names = {s["name"] for s in r.data["detected"]}
        self.assertTrue({"Python", "Django", "PostgreSQL", "Git", "Docker", "Communication"} <= names)
        self.assertEqual(StudentSkill.objects.filter(user__username="asha@example.com",
                                                      source="resume").count(), len(names))

    def test_resume_rejects_bad_type(self):
        f = SimpleUploadedFile("evil.exe", b"MZ", content_type="application/octet-stream")
        self.assertEqual(self.c.post("/api/resume/", {"file": f}, format="multipart").status_code, 400)

    def test_dashboard_and_progress_adds_skill(self):
        job = Job.objects.get(title="Junior Python Developer")
        self.c.put("/api/profile/", {"target_job": job.id}, format="json")
        d = self.c.get("/api/dashboard/").data
        self.assertTrue(d["is_target"])
        self.assertEqual(d["readiness_score"], 0)
        # completing every resource of "Git" should add the Git skill
        git = Skill.objects.get(name="Git")
        for res in git.resources.all():
            r = self.c.post("/api/progress/", {"resource": res.id, "status": "completed"}, format="json")
            self.assertEqual(r.status_code, 200)
        self.assertTrue(StudentSkill.objects.filter(user__username="asha@example.com",
                                                    skill=git, source="learning").exists())
        d2 = self.c.get("/api/dashboard/").data
        self.assertGreater(d2["readiness_score"], 0)
        self.assertGreater(d2["learning_progress"]["completed"], 0)

    def test_recommended_jobs_sorted(self):
        for n in ("Python", "Django", "REST API", "PostgreSQL", "Git"):
            self.c.post("/api/profile/skills/", {"skill_id": Skill.objects.get(name=n).id}, format="json")
        rows = self.c.get("/api/jobs/recommended/").data
        pcts = [r["match_percentage"] for r in rows]
        self.assertEqual(pcts, sorted(pcts, reverse=True))
        self.assertEqual(rows[0]["title"], "Backend Developer (Django)")


# ------------------------------------------------ live jobs / courses / coach ---
from unittest import mock

from django.core.cache import cache

from .services import coach, courses, live_jobs

REMOTIVE = {"jobs": [
    {"id": 1, "url": "https://remotive.com/j/1", "title": "Python Django Developer",
     "company_name": "Acme", "candidate_required_location": "Worldwide", "job_type": "full_time",
     "publication_date": "2026-11-20T10:00:00", "tags": ["python"],
     "description": "<p>We use <b>Python</b>, Django, PostgreSQL and Docker.</p>"},
    {"id": 2, "url": "https://remotive.com/j/2", "title": "Sales Manager", "company_name": "Foo",
     "candidate_required_location": "USA Only", "publication_date": "2026-11-21T10:00:00",
     "description": "Sell things."},
]}
ARBEIT = {"data": [{"slug": "a-1", "title": "Junior React Developer", "company_name": "Berlin GmbH",
                    "location": "Berlin", "remote": False, "url": "https://arbeitnow.com/a1",
                    "created_at": 1763600000, "tags": [], "job_types": ["full time"],
                    "description": "React, JavaScript, HTML, CSS"}]}


def fake_get_json(url, params=None):
    if "remotive" in url:
        return REMOTIVE
    if "arbeitnow" in url:
        return ARBEIT
    raise RuntimeError("source down")          # Muse + Adzuna fail -> must be isolated


class LiveJobsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)

    def setUp(self):
        cache.clear()
        self.c = APIClient()
        self.c.post("/api/auth/register/", {"email": "l@example.com", "password": "Str0ng!Pass99",
                                            "full_name": "Live U"}, format="json")
        tok = self.c.post("/api/auth/login/", {"username": "l@example.com",
                          "password": "Str0ng!Pass99"}, format="json").data["access"]
        self.c.credentials(HTTP_AUTHORIZATION="Bearer " + tok)
        for n in ("Python", "Django"):
            self.c.post("/api/profile/skills/", {"skill_id": Skill.objects.get(name=n).id}, format="json")

    @mock.patch("core.services.live_jobs._get_json", side_effect=fake_get_json)
    def test_live_jobs_scored_and_failures_isolated(self, _):
        r = self.c.get("/api/live-jobs/", {"q": "python"})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["sources"]["Remotive"]["ok"])
        self.assertFalse(r.data["sources"]["The Muse"]["ok"])      # failed but page still works
        top = r.data["jobs"][0]
        self.assertEqual(top["title"], "Python Django Developer")  # best match first
        self.assertEqual(top["match_percentage"], 50)              # Python+Django of 4 detected
        self.assertIn("PostgreSQL", [m["name"] for m in top["missing"]])
        self.assertNotIn("description", top)
        self.assertEqual(len(r.data["platform_links"]), 6)

    @mock.patch("core.services.live_jobs._get_json", side_effect=fake_get_json)
    def test_cache_prevents_repeat_calls(self, m):
        self.c.get("/api/live-jobs/", {"q": "python"})
        calls = m.call_count
        self.c.get("/api/live-jobs/", {"q": "python"})
        self.assertEqual(m.call_count, calls + 1)   # only the failing source (The Muse) retries; successes are cached

    @mock.patch("core.services.live_jobs._get_json", side_effect=fake_get_json)
    def test_scope_filter_and_default_query(self, _):
        r = self.c.get("/api/live-jobs/", {"scope": "india", "q": "developer"})
        locs = {j["location"] for j in r.data["jobs"]}
        self.assertNotIn("Berlin", locs)
        self.assertNotIn("USA Only", locs)
        self.assertEqual(coach.default_query(User.objects.get(username="l@example.com")), "Python developer")

    def test_courses_endpoint(self):
        r = self.c.get("/api/courses/", {"q": "Machine Learning", "live": "0"})
        self.assertEqual(r.status_code, 200)
        names = {p["platform"] for p in r.data["platforms"]}
        self.assertTrue({"YouTube", "Coursera", "edX", "freeCodeCamp", "NPTEL (IITs/IISc)"} <= names)
        self.assertIn("Machine+Learning", r.data["platforms"][0]["url"])
        self.assertEqual(r.data["category"], "data")
        self.assertEqual(courses.find_courses("")["query"], "programming")

    def test_coach_rule_based(self):
        job = Job.objects.get(title="Backend Developer (Django)")
        self.c.put("/api/profile/", {"target_job": job.id}, format="json")
        r = self.c.post("/api/coach/", {"message": "what are my skill gaps?"}, format="json")
        self.assertEqual(r.data["source"], "rules")
        self.assertIn("PostgreSQL", r.data["reply"])
        plan = self.c.post("/api/coach/", {"message": "make a 4 week plan"}, format="json").data["reply"]
        self.assertIn("Week 1", plan)
        self.assertEqual(self.c.post("/api/coach/", {"message": " "}, format="json").status_code, 400)
        self.assertIn("insight", self.c.get("/api/dashboard/").data)

    @mock.patch("core.services.coach.requests.post", side_effect=RuntimeError("no network"))
    def test_coach_falls_back_when_claude_fails(self, _):
        with self.settings(ANTHROPIC_API_KEY="x"):
            r = self.c.post("/api/coach/", {"message": "jobs?"}, format="json")
        self.assertEqual(r.data["source"], "rules")
