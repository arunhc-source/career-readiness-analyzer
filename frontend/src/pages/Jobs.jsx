import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../api";
import { Alert, ProgressBar } from "../components/ui.jsx";

export default function Jobs() {
  const [jobs, setJobs] = useState(null);
  const [q, setQ] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/jobs/recommended/").then((r) => setJobs(r.data)).catch((e) => setError(errorMessage(e)));
  }, []);

  const shown = (jobs || []).filter((j) =>
    `${j.title} ${j.company} ${j.skills.map((s) => s.name).join(" ")}`.toLowerCase().includes(q.toLowerCase()));

  return (
    <>
      <h1>Job opportunities</h1>
      <p className="muted">Ranked by how well your current skills match each role. Listings are sample data for the prototype.</p>
      <Alert>{error}</Alert>
      <input className="search" placeholder="Filter by title, company or skill…" value={q} onChange={(e) => setQ(e.target.value)} />
      {!jobs && !error && <p className="muted center">Loading…</p>}
      <div className="grid two">
        {shown.map((j) => (
          <Link to={`/jobs/${j.id}`} key={j.id} className="card job">
            <div className="row"><h3>{j.title}</h3><span className="badge">{j.level_display}</span></div>
            <p className="muted small">{j.company} · {j.location}</p>
            <ProgressBar value={j.match_percentage} label={`${j.title} match`} />
            <p className="small"><b>{j.match_percentage}%</b> match · {j.missing_count} skill gap{j.missing_count === 1 ? "" : "s"}</p>
          </Link>
        ))}
      </div>
    </>
  );
}
