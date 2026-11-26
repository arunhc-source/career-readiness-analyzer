# System Architecture & Algorithm

Source: Phase-1 presentation, slide 6 (`architecture-and-flowchart.png`).

![Architecture](architecture-and-flowchart.png)

## Layers
| Layer | Technology | Responsibility | Code |
|---|---|---|---|
| Student (web app) | Browser | Upload resume / enter skills, view results | – |
| Frontend | React.js (Vite) | UI, dashboard, API calls, JWT handling | `frontend/src` |
| Backend | Django REST Framework | Business logic, skill matching, recommendation engine, API endpoints | `backend/core` |
| Database | PostgreSQL | Users, skills, jobs, learning resources | `backend/core/models.py` |
| External resources | YouTube, educational platforms, open resources | Free learning content | `services/youtube.py`, seed data |

## Algorithm / pseudocode → implementation
| # | Step (from slide) | Where implemented |
|---|---|---|
| 1 | Start the system | `manage.py runserver` + `npm run dev` |
| 2 | Authenticate the student (login) | `/api/auth/*` (JWT via SimpleJWT), `AuthContext.jsx` |
| 3 | Collect student skills or resume details | `/api/profile/skills/`, `/api/resume/`, `Profile.jsx` |
| 4 | Extract skills using NLP | `services/resume_parser.py` + `services/nlp.py` |
| 5 | Compare extracted skills with job requirements | `services/analysis.compute_gap()` |
| 6 | Identify missing skills (skill gap analysis) | `compute_gap()` → `missing` list, `SkillGapReport` |
| 7 | Fetch relevant learning resources | `AnalyzeJobView`, `ResourceListView`, optional YouTube API |
| 8 | Save results to the database | `SkillGapReport`, `ResourceProgress`, `StudentSkill` |
| 9 | Display gaps, resources and progress on dashboard | `DashboardView`, `Dashboard.jsx` |
| 10 | Stop | – |

## Scoring
`match % = 100 × Σ weight(matched skills) / Σ weight(all job skills)`
with weight 2 for *required* and 1 for *preferred* skills. The dashboard "career
readiness" score is the match % for the student's target role (or the best-matching
role if none is selected).

## NLP approach (Phase 1)
Boundary-aware phrase matching of the skill taxonomy (names + aliases) over the
normalised resume text. Handles `C++`, `C#`, `Node.js`, avoids false hits such as
*Java* inside *JavaScript* or *SQL* inside *PostgreSQL*. Deterministic and explainable;
upgrade path: spaCy / transformer NER (see FUTURE_ENHANCEMENTS.md).

## Learning loop
Completing **all** resources of a skill adds that skill to the student's profile
(`source = learning`, level 2), which immediately raises the readiness score.
