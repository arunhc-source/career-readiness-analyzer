"""Free-course discovery across many learning platforms.

Most platforms do not offer an open catalogue API, so for every topic we build verified
*search deep-links* into each platform's free catalogue (plus a hand-picked list of
well-known free programmes). Live YouTube results are added when YOUTUBE_API_KEY is set.
"""
import re
from urllib.parse import quote_plus

# name, kind, free-note, URL template ({q} = url-encoded topic)
PLATFORMS = [
    ("YouTube", "video", "Free video courses", "https://www.youtube.com/results?search_query={q}+full+course"),
    ("freeCodeCamp", "course", "Free, project-based", "https://www.freecodecamp.org/news/search/?query={q}"),
    ("Coursera", "course", "Free to audit", "https://www.coursera.org/search?query={q}"),
    ("edX", "course", "Free to audit", "https://www.edx.org/search?q={q}"),
    ("Udemy (free)", "course", "Free courses filter on", "https://www.udemy.com/courses/search/?price=price-free&q={q}"),
    ("MIT OpenCourseWare", "course", "Free university lectures", "https://ocw.mit.edu/search/?q={q}"),
    ("Khan Academy", "course", "Free", "https://www.khanacademy.org/search?page_search_query={q}"),
    ("Microsoft Learn", "docs", "Free, hands-on modules", "https://learn.microsoft.com/en-us/search/?terms={q}"),
    ("Class Central", "course", "Directory of free courses", "https://www.classcentral.com/search?q={q}"),
    ("Alison", "course", "Free certificates", "https://alison.com/courses?query={q}"),
    ("NPTEL (IITs/IISc)", "course", "Free lectures · India", "https://www.google.com/search?q={q}+site%3Anptel.ac.in"),
    ("SWAYAM", "course", "Free govt. platform · India", "https://www.google.com/search?q={q}+site%3Aswayam.gov.in"),
    ("Great Learning Academy", "course", "Free courses · India", "https://www.google.com/search?q={q}+site%3Amygreatlearning.com%2Facademy"),
    ("Simplilearn SkillUp", "course", "Free courses", "https://www.google.com/search?q={q}+site%3Askillup.simplilearn.com"),
    ("GeeksforGeeks", "docs", "Free tutorials & practice", "https://www.google.com/search?q={q}+site%3Ageeksforgeeks.org"),
    ("W3Schools", "docs", "Free tutorials", "https://www.google.com/search?q={q}+site%3Aw3schools.com"),
]

FEATURED = [
    ("CS50x – Introduction to Computer Science", "Harvard", "https://cs50.harvard.edu/x/", "cs"),
    ("freeCodeCamp full curriculum", "freeCodeCamp", "https://www.freecodecamp.org/learn", "web"),
    ("Full Stack Open", "University of Helsinki", "https://fullstackopen.com/en/", "web"),
    ("The Odin Project – web development paths", "The Odin Project", "https://www.theodinproject.com/paths", "web"),
    ("Intro to CS & Programming in Python (6.0001)", "MIT OpenCourseWare",
     "https://ocw.mit.edu/courses/6-0001-introduction-to-computer-science-and-programming-in-python-fall-2016/", "programming"),
    ("Kaggle Learn – Python, Pandas, ML, SQL", "Kaggle", "https://www.kaggle.com/learn", "data"),
    ("NPTEL course catalogue", "NPTEL", "https://nptel.ac.in/courses", "cs"),
    ("SWAYAM – free courses by Indian universities", "SWAYAM", "https://swayam.gov.in/", "cs"),
    ("Microsoft Learn training paths", "Microsoft", "https://learn.microsoft.com/en-us/training/", "tools"),
    ("roadmap.sh – developer roadmaps", "roadmap.sh", "https://roadmap.sh/", "tools"),
]

CATEGORY_HINT = {
    "data": ("data", "machine", "pandas", "numpy", "sql", "analysis", "ml", "nlp", "power bi", "excel", "tensorflow", "learn"),
    "web": ("react", "html", "css", "javascript", "django", "node", "web", "api", "flask", "angular", "tailwind"),
    "tools": ("git", "docker", "linux", "aws", "ci/cd", "devops", "postman"),
    "cs": ("algorithm", "data structure", "dbms", "operating", "network", "oop"),
}


def _category(query):
    q = query.lower()
    for cat, words in CATEGORY_HINT.items():
        if any(w in q for w in words):
            return cat
    return "programming"


def find_courses(query, platform_names=None):
    query = re.sub(r"\s+", " ", query or "").strip() or "programming"
    q = quote_plus(query)
    chosen = [p for p in PLATFORMS if not platform_names or p[0] in platform_names]
    platforms = [{"platform": n, "kind": k, "note": note, "title": f"{query} on {n}",
                  "url": tpl.format(q=q)} for n, k, note, tpl in chosen]
    cat = _category(query)
    featured = [{"title": t, "platform": p, "url": u, "category": c}
                for t, p, u, c in FEATURED if c in (cat, "cs", "programming") or c == cat]
    # keep the most relevant featured courses first
    featured.sort(key=lambda f: f["category"] != cat)
    return {"query": query, "category": cat, "platforms": platforms, "featured": featured[:6]}
