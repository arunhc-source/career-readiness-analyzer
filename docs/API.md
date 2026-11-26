# REST API

Base URL `http://127.0.0.1:8000/api/`. All endpoints except register/login need
`Authorization: Bearer <access token>`.

| Method | Endpoint | Description |
|---|---|---|
| POST | `auth/register/` | `{email, password, full_name}` |
| POST | `auth/login/` | `{username: <email>, password}` → `{access, refresh}` |
| POST | `auth/refresh/` | `{refresh}` → `{access}` |
| GET | `auth/me/`, `profile/` | Profile with skills and target job |
| PUT | `profile/` | Partial update: `full_name, branch, graduation_year, target_job` |
| GET | `skills/?q=&category=` | Skill taxonomy |
| POST | `profile/skills/` | `{skill_id, level}` add/update a skill |
| PATCH/DELETE | `profile/skills/<id>/` | Edit / remove a student skill |
| POST | `resume/` | multipart `file` (pdf/docx/txt ≤ 5 MB) → detected skills |
| GET | `jobs/?q=&level=` | Job listings |
| GET | `jobs/recommended/` | Jobs ranked by match % for the current student |
| GET | `jobs/<id>/` | Job detail |
| POST | `jobs/<id>/analyze/` | Create a skill-gap report + learning resources |
| GET | `reports/` | Past reports |
| GET | `resources/?skill=&missing_for_target=1&live=1` | Learning resources (`live=1` uses YouTube API if a key is set) |
| GET/POST | `progress/` | `{resource, status: not_started|in_progress|completed}` |
| GET | `dashboard/` | Aggregated dashboard payload |
| GET | `live-jobs/?q=&location=&scope=all\|remote\|india&sort=match\|recent` | Real-time vacancies scored vs. your skills + `sources` status + job-board links |
| GET | `courses/?q=&live=0\|1` | Free courses for a topic across platforms (+ live YouTube if configured) |
| GET/POST | `coach/` | GET: insight + suggestions. POST `{message, history[]}` → AI coach reply (`source`: `claude` or `rules`) |
