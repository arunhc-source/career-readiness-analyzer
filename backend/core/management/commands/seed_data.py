"""Populate the database with a skill taxonomy, sample jobs and learning resources.

Usage:  python manage.py seed_data [--reset]

NOTE: jobs are SAMPLE entries (fictional companies) so the prototype works offline.
Replace/extend them from the Django admin or plug in a real job-feed API.
"""
from urllib.parse import quote_plus

from django.core.management.base import BaseCommand

from core.models import Job, JobSkill, LearningResource, Skill

# (name, category, aliases)
SKILLS = [
    ("Python", "programming", "python3"),
    ("Java", "programming", ""),
    ("JavaScript", "programming", "js, ecmascript, es6"),
    ("TypeScript", "programming", "ts"),
    ("C", "programming", ""),
    ("C++", "programming", "cpp"),
    ("C#", "programming", "csharp"),
    ("SQL", "database", "structured query language"),
    ("HTML", "web", "html5"),
    ("CSS", "web", "css3"),
    ("React", "web", "react.js, reactjs"),
    ("Angular", "web", "angularjs"),
    ("Node.js", "web", "nodejs, node js"),
    ("Django", "web", "django rest framework, drf"),
    ("Flask", "web", ""),
    ("Spring Boot", "web", "springboot"),
    ("REST API", "web", "rest apis, restful, restful api, restful apis"),
    ("Tailwind CSS", "web", "tailwind"),
    ("PostgreSQL", "database", "postgres"),
    ("MySQL", "database", ""),
    ("MongoDB", "database", "mongo db"),
    ("Git", "tools", ""),
    ("GitHub", "tools", ""),
    ("Docker", "tools", "containerization"),
    ("Linux", "tools", "ubuntu, unix"),
    ("AWS", "tools", "amazon web services"),
    ("CI/CD", "tools", "continuous integration, github actions, jenkins"),
    ("Postman", "tools", ""),
    ("Data Structures", "cs", "data structure, dsa"),
    ("Algorithms", "cs", "algorithm"),
    ("OOP", "cs", "object oriented programming, object-oriented programming, oops"),
    ("DBMS", "cs", "database management system"),
    ("Operating Systems", "cs", "operating system"),
    ("Computer Networks", "cs", "networking"),
    ("Machine Learning", "data", "ml"),
    ("Deep Learning", "data", ""),
    ("NLP", "data", "natural language processing"),
    ("Pandas", "data", ""),
    ("NumPy", "data", ""),
    ("Scikit-learn", "data", "sklearn, scikit learn"),
    ("TensorFlow", "data", ""),
    ("Data Analysis", "data", "data analytics, eda"),
    ("Power BI", "data", "powerbi"),
    ("Excel", "data", "ms excel, microsoft excel"),
    ("Communication", "soft", "communication skills"),
    ("Problem Solving", "soft", "problem-solving, analytical skills"),
    ("Teamwork", "soft", "team work, collaboration"),
]

# title, company, level, description, required, preferred
JOBS = [
    ("Junior Python Developer", "Sample Tech Pvt Ltd", "entry",
     "Build and maintain Python services and scripts.",
     ["Python", "SQL", "Git", "OOP", "Problem Solving"], ["Django", "Docker", "Linux"]),
    ("Frontend Developer (React)", "PixelCraft Studio", "entry",
     "Build responsive UIs with React and consume REST APIs.",
     ["JavaScript", "React", "HTML", "CSS", "Git"], ["TypeScript", "REST API", "Tailwind CSS"]),
    ("Full Stack Developer Trainee", "Nimbus Labs", "entry",
     "Work across React frontends and Django REST backends.",
     ["Python", "Django", "React", "REST API", "PostgreSQL", "Git"], ["Docker", "JavaScript", "CI/CD"]),
    ("Backend Developer (Django)", "ApiForge Software", "junior",
     "Design REST APIs, models and authentication with Django REST Framework.",
     ["Python", "Django", "REST API", "PostgreSQL", "Git"], ["Docker", "AWS", "Linux", "Postman"]),
    ("Data Analyst", "InsightWorks Analytics", "entry",
     "Clean, analyse and visualise business data.",
     ["SQL", "Excel", "Python", "Data Analysis", "Communication"], ["Pandas", "Power BI", "NumPy"]),
    ("Machine Learning Associate", "NeuralNest AI", "entry",
     "Train and evaluate ML models and prepare datasets.",
     ["Python", "Machine Learning", "Pandas", "NumPy", "Scikit-learn"], ["Deep Learning", "TensorFlow", "NLP"]),
    ("Java Developer (Graduate Trainee)", "CoreBridge Systems", "entry",
     "Develop enterprise applications using Java and Spring Boot.",
     ["Java", "OOP", "SQL", "Data Structures", "Spring Boot"], ["MySQL", "REST API", "Git"]),
    ("DevOps Engineer Trainee", "CloudMint Technologies", "entry",
     "Automate builds, deployments and monitoring.",
     ["Linux", "Git", "Docker", "CI/CD", "Computer Networks"], ["AWS", "Python"]),
    ("Software Engineer (Graduate Trainee)", "Sample Tech Pvt Ltd", "entry",
     "General software engineering role with strong CS fundamentals.",
     ["Data Structures", "Algorithms", "OOP", "DBMS", "Problem Solving"], ["Python", "Java", "Operating Systems", "Teamwork"]),
    ("Software Engineering Intern", "Nimbus Labs", "intern",
     "Six-month internship working with a product team.",
     ["Python", "Git", "Problem Solving", "Teamwork"], ["JavaScript", "SQL", "Communication"]),
]

DOCS = {
    "Python": ("Official Python Tutorial", "https://docs.python.org/3/tutorial/"),
    "React": ("React Documentation", "https://react.dev/learn"),
    "Django": ("Django Documentation", "https://docs.djangoproject.com/en/stable/"),
    "PostgreSQL": ("PostgreSQL Tutorial (official docs)", "https://www.postgresql.org/docs/current/tutorial.html"),
    "JavaScript": ("MDN JavaScript Guide", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide"),
    "HTML": ("MDN Learn HTML", "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content"),
    "CSS": ("MDN Learn CSS", "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Styling_basics"),
    "Git": ("Pro Git Book", "https://git-scm.com/book/en/v2"),
    "Docker": ("Docker Get Started", "https://docs.docker.com/get-started/"),
    "TypeScript": ("TypeScript Handbook", "https://www.typescriptlang.org/docs/handbook/intro.html"),
    "Pandas": ("10 Minutes to pandas", "https://pandas.pydata.org/docs/user_guide/10min.html"),
    "NumPy": ("NumPy Quickstart", "https://numpy.org/doc/stable/user/quickstart.html"),
    "Scikit-learn": ("scikit-learn Getting Started", "https://scikit-learn.org/stable/getting_started.html"),
    "Tailwind CSS": ("Tailwind CSS Docs", "https://tailwindcss.com/docs"),
}


def yt(query):
    return f"https://www.youtube.com/results?search_query={quote_plus(query)}"


class Command(BaseCommand):
    help = "Seed skills, sample jobs and learning resources."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing jobs/skills/resources first")

    def handle(self, *args, **opts):
        if opts["reset"]:
            Job.objects.all().delete()
            LearningResource.objects.all().delete()
            Skill.objects.all().delete()

        by_name = {}
        for name, cat, aliases in SKILLS:
            obj, _ = Skill.objects.update_or_create(
                name=name, defaults={"category": cat, "aliases": aliases})
            by_name[name] = obj

        for skill in by_name.values():
            n = skill.name
            LearningResource.objects.get_or_create(
                skill=skill, title=f"{n} – full course for beginners",
                defaults={"url": yt(f"{n} full course for beginners"), "provider": "YouTube"})
            LearningResource.objects.get_or_create(
                skill=skill, title=f"{n} – crash course & interview questions",
                defaults={"url": yt(f"{n} crash course interview questions"), "provider": "YouTube"})
            if n in DOCS:
                title, url = DOCS[n]
                LearningResource.objects.get_or_create(
                    skill=skill, title=title,
                    defaults={"url": url, "provider": "Official docs", "resource_type": "docs"})

        for title, company, level, desc, req, pref in JOBS:
            job, _ = Job.objects.get_or_create(
                title=title, company=company,
                defaults={"level": level, "description": desc, "location": "Bengaluru"})
            for names, imp in ((req, "required"), (pref, "preferred")):
                for n in names:
                    JobSkill.objects.get_or_create(job=job, skill=by_name[n], defaults={"importance": imp})

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {Skill.objects.count()} skills, {Job.objects.count()} jobs, "
            f"{LearningResource.objects.count()} learning resources."))
