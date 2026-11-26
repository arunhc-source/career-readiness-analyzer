import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../api";
import { Alert, ProgressBar } from "../components/ui.jsx";
import ResourceCard from "../components/ResourceCard.jsx";

export default function Learning() {
  const [resources, setResources] = useState(null);
  const [onlyGaps, setOnlyGaps] = useState(true);
  const [msg, setMsg] = useState({ kind: "info", text: "" });

  const load = () =>
    api.get("/resources/", { params: onlyGaps ? { missing_for_target: 1 } : {} })
      .then((r) => setResources(r.data.results))
      .catch((e) => setMsg({ kind: "error", text: errorMessage(e) }));
  useEffect(() => { load(); }, [onlyGaps]);

  const setStatus = async (res, status) => {
    const { data } = await api.post("/progress/", { resource: res.id, status });
    if (data.skill_added) setMsg({ kind: "success", text: `🎉 You completed all resources for ${data.skill_added} — it was added to your skills!` });
    load();
  };

  const done = resources ? resources.filter((r) => r.status === "completed").length : 0;
  const pct = resources?.length ? Math.round((100 * done) / resources.length) : 0;

  return (
    <>
      <h1>Learning resources</h1>
      <p className="muted">Complete every resource for a skill and it is added to your profile automatically. Need more? <Link to="/courses">Browse free courses on every platform →</Link></p>
      <Alert kind={msg.kind}>{msg.text}</Alert>
      <label className="check">
        <input type="checkbox" checked={onlyGaps} onChange={(e) => setOnlyGaps(e.target.checked)} />
        Only show resources for my target role's missing skills
      </label>
      {resources && (
        <div className="card">
          <p className="small">{done} of {resources.length} completed</p>
          <ProgressBar value={pct} label="Completion" />
        </div>
      )}
      {!resources && <p className="muted center">Loading…</p>}
      {resources?.length === 0 && <Alert kind="info">Nothing to show. Choose a target role in <b>My Skills</b>, or untick the filter.</Alert>}
      <div className="card">{resources?.map((r) => <ResourceCard key={r.id} resource={r} onStatus={setStatus} />)}</div>
    </>
  );
}
