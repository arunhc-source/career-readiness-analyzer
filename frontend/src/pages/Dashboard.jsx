import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../api";
import { Bot, GraduationCap, Radio, Upload } from "lucide-react";
import { Alert, Chip, ProgressBar, ScoreRing } from "../components/ui.jsx";
import Markdown from "../components/Markdown.jsx";
import ResourceCard from "../components/ResourceCard.jsx";

export default function Dashboard() {
  const [d, setD] = useState(null);
  const [error, setError] = useState("");

  const load = () => api.get("/dashboard/").then((r) => setD(r.data)).catch((e) => setError(errorMessage(e)));
  useEffect(() => { load(); }, []);

  const setStatus = async (res, status) => {
    await api.post("/progress/", { resource: res.id, status });
    load();
  };

  if (error) return <Alert>{error}</Alert>;
  if (!d) return <p className="muted center">Loading dashboard…</p>;

  return (
    <>
      <section className="hero">
        <div>
          <h1>Hello, {d.name?.split(" ")[0] || "there"} 👋</h1>
          <div className="insight"><Bot size={18} /><Markdown text={d.insight} /></div>
          <div className="quick">
            <Link className="btn" to="/coach"><Bot size={16} /> Ask AI coach</Link>
            <Link className="btn ghost" to="/live-jobs"><Radio size={16} /> Live jobs</Link>
            <Link className="btn ghost" to="/courses"><GraduationCap size={16} /> Free courses</Link>
            <Link className="btn ghost" to="/profile"><Upload size={16} /> Upload resume</Link>
          </div>
        </div>
      </section>

      {d.skills_count === 0 && (
        <Alert kind="info">You haven't added any skills yet. <Link to="/profile">Upload your resume or add skills</Link> to get your first analysis.</Alert>
      )}

      <section className="grid stats">
        <div className="card center">
          <ScoreRing value={d.readiness_score} />
          <h3>Career readiness</h3>
          <p className="muted small">
            {d.focus_job ? <>for <b>{d.focus_job.title}</b>{!d.is_target && " (best match)"}</> : "No jobs available"}
          </p>
          {!d.is_target && <Link className="small" to="/profile">Set a target role</Link>}
        </div>
        <div className="card">
          <h3>Your progress</h3>
          <div className="kpis">
            <div><b>{d.skills_count}</b><span>skills</span></div>
            <div><b>{d.reports_count}</b><span>analyses</span></div>
            <div><b>{d.learning_progress.completed}/{d.learning_progress.total}</b><span>resources done</span></div>
          </div>
          <p className="small muted">Learning completion</p>
          <ProgressBar value={d.learning_progress.percentage} label="Learning completion" />
        </div>
      </section>

      <section className="grid two">
        <div className="card">
          <h3>Skill gap</h3>
          <h4 className="green">Skills you have ({d.matched.length})</h4>
          <div className="chips">{d.matched.map((s) => <Chip key={s.id} tone="good">{s.name}</Chip>)}
            {!d.matched.length && <span className="muted small">None matched yet.</span>}</div>
          <h4 className="red">Missing skills ({d.missing.length})</h4>
          <div className="chips">{d.missing.map((s) => (
            <Chip key={s.id} tone={s.importance === "required" ? "bad" : "warn"}>
              {s.name}{s.importance === "preferred" ? " (nice to have)" : ""}</Chip>))}
            {!d.missing.length && d.focus_job && <span className="muted small">No gaps — great job! 🎉</span>}</div>
        </div>
        <div className="card">
          <h3>Top job matches</h3>
          <ul className="list">
            {d.top_jobs.map((j) => (
              <li key={j.id}>
                <Link to={`/jobs/${j.id}`}>{j.title}</Link>
                <span className="muted small"> {j.company}</span>
                <ProgressBar value={j.match_percentage} label={`${j.title} match`} />
                <span className="small">{j.match_percentage}% match</span>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="card">
        <div className="row"><h3>Recommended learning</h3><Link to="/learning">See all →</Link></div>
        {d.recommended_resources.length === 0 && <p className="muted">Nothing to recommend yet.</p>}
        {d.recommended_resources.map((r) => <ResourceCard key={r.id} resource={r} onStatus={setStatus} />)}
      </section>
    </>
  );
}
