import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import api, { errorMessage } from "../api";
import { Alert, Chip, ProgressBar, ScoreRing } from "../components/ui.jsx";
import ResourceCard from "../components/ResourceCard.jsx";

export default function JobDetail() {
  const { id } = useParams();
  const [job, setJob] = useState(null);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setResult(null);
    api.get(`/jobs/${id}/`).then((r) => setJob(r.data)).catch((e) => setError(errorMessage(e)));
  }, [id]);

  const analyze = async () => {
    setBusy(true); setError("");
    try { const { data } = await api.post(`/jobs/${id}/analyze/`); setResult(data); }
    catch (e) { setError(errorMessage(e)); }
    finally { setBusy(false); }
  };

  const setStatus = async (res, status) => {
    await api.post("/progress/", { resource: res.id, status });
    setResult({ ...result, resources: result.resources.map((r) => (r.id === res.id ? { ...r, status } : r)) });
  };

  if (error && !job) return <Alert>{error}</Alert>;
  if (!job) return <p className="muted center">Loading…</p>;
  const rep = result?.report;

  return (
    <>
      <h1>{job.title}</h1>
      <p className="muted">{job.company} · {job.location} · {job.level_display}</p>
      <p>{job.description}</p>
      <Alert>{error}</Alert>

      <section className="card">
        <h3>Skills this role asks for</h3>
        <div className="chips">
          {job.skills.map((s) => (
            <Chip key={s.id} tone={s.importance === "required" ? "neutral" : "soft"}>
              {s.name}{s.importance === "preferred" ? " (preferred)" : ""}</Chip>))}
        </div>
        <button className="btn" onClick={analyze} disabled={busy}>{busy ? "Analysing…" : "Analyse my skill gap"}</button>
      </section>

      {rep && (
        <>
          <section className="grid two">
            <div className="card center">
              <ScoreRing value={rep.match_percentage} />
              <h3>Match score</h3>
              <p className="muted small">Required skills count double; preferred skills count once.</p>
            </div>
            <div className="card">
              <h4 className="green">You have ({rep.matched_skills.length})</h4>
              <div className="chips">{rep.matched_skills.map((s) => <Chip key={s.id} tone="good">{s.name}</Chip>)}</div>
              <h4 className="red">Missing ({rep.missing_skills.length})</h4>
              <div className="chips">{rep.missing_skills.map((s) => (
                <Chip key={s.id} tone={s.importance === "required" ? "bad" : "warn"}>{s.name}</Chip>))}</div>
              <ProgressBar value={rep.match_percentage} label="Match" />
            </div>
          </section>
          <section className="card">
            <h3>Learning resources to close the gap</h3>
            {result.resources.length === 0 && <p className="muted">🎉 No gaps — you meet every listed skill.</p>}
            {result.resources.map((r) => <ResourceCard key={r.id} resource={r} onStatus={setStatus} />)}
          </section>
        </>
      )}
    </>
  );
}
