import { useEffect, useRef, useState } from "react";
import api, { errorMessage } from "../api";
import { useAuth } from "../AuthContext.jsx";
import { Alert, Chip } from "../components/ui.jsx";

const SOURCE = { manual: "manual", resume: "from resume", learning: "learned" };

export default function Profile() {
  const { reload } = useAuth();
  const [profile, setProfile] = useState(null);
  const [allSkills, setAllSkills] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [query, setQuery] = useState("");
  const [level, setLevel] = useState(3);
  const [msg, setMsg] = useState({ kind: "info", text: "" });
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef();

  const load = async () => {
    const [p, s, j] = await Promise.all([api.get("/profile/"), api.get("/skills/"), api.get("/jobs/")]);
    setProfile(p.data); setAllSkills(s.data); setJobs(j.data);
  };
  useEffect(() => { load().catch((e) => setMsg({ kind: "error", text: errorMessage(e) })); }, []);

  if (!profile) return <p className="muted center">Loading…</p>;

  const owned = new Set(profile.skills.map((s) => s.skill.id));
  const suggestions = query.trim()
    ? allSkills.filter((s) => !owned.has(s.id) && s.name.toLowerCase().includes(query.toLowerCase())).slice(0, 8) : [];

  const addSkill = async (skill) => {
    await api.post("/profile/skills/", { skill_id: skill.id, level });
    setQuery(""); await load(); reload();
  };
  const removeSkill = async (id) => { await api.delete(`/profile/skills/${id}/`); await load(); };
  const saveProfile = async (patch) => {
    try {
      await api.put("/profile/", patch); await load();
      setMsg({ kind: "success", text: "Profile saved." });
    } catch (e) { setMsg({ kind: "error", text: errorMessage(e) }); }
  };

  const upload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const fd = new FormData(); fd.append("file", file);
    setUploading(true); setMsg({ kind: "info", text: "" });
    try {
      const { data } = await api.post("/resume/", fd);
      setMsg({ kind: "success",
        text: `Detected ${data.detected.length} skills (${data.newly_added.length} new): ${data.detected.map((s) => s.name).join(", ") || "none"}.` });
      await load();
    } catch (err) { setMsg({ kind: "error", text: errorMessage(err) }); }
    finally { setUploading(false); fileRef.current.value = ""; }
  };

  return (
    <>
      <h1>My skills & profile</h1>
      <Alert kind={msg.kind}>{msg.text}</Alert>

      <section className="grid two">
        <div className="card">
          <h3>Upload resume</h3>
          <p className="muted small">PDF, DOCX or TXT · max 5 MB. Skills are extracted automatically.</p>
          <input ref={fileRef} type="file" accept=".pdf,.docx,.txt" onChange={upload} disabled={uploading} />
          {uploading && <p className="muted small">Analysing resume…</p>}
        </div>
        <div className="card">
          <h3>Target role</h3>
          <label>Job you are aiming for
            <select value={profile.target_job || ""} onChange={(e) => saveProfile({ target_job: e.target.value || null })}>
              <option value="">— choose a role —</option>
              {jobs.map((j) => <option key={j.id} value={j.id}>{j.title} · {j.company}</option>)}
            </select>
          </label>
          <label>Graduation year
            <input type="number" min="2020" max="2040" defaultValue={profile.graduation_year || ""}
              onBlur={(e) => e.target.value && saveProfile({ graduation_year: Number(e.target.value) })} />
          </label>
        </div>
      </section>

      <section className="card">
        <h3>Add a skill</h3>
        <div className="row gap">
          <input placeholder="Search skills (e.g. Python, Docker)…" value={query} onChange={(e) => setQuery(e.target.value)} />
          <select value={level} onChange={(e) => setLevel(Number(e.target.value))} aria-label="Proficiency level">
            {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>Level {n}</option>)}
          </select>
        </div>
        <div className="chips">
          {suggestions.map((s) => <button key={s.id} className="chip suggest" onClick={() => addSkill(s)}>+ {s.name}</button>)}
          {query.trim() && !suggestions.length && <span className="muted small">No matching skills.</span>}
        </div>

        <h3>Your skills ({profile.skills.length})</h3>
        <div className="chips">
          {profile.skills.map((s) => (
            <Chip key={s.id} tone="good" onRemove={() => removeSkill(s.id)}>
              {s.skill.name} <small className="muted">L{s.level} · {SOURCE[s.source]}</small>
            </Chip>
          ))}
          {!profile.skills.length && <span className="muted small">No skills yet — upload a resume or search above.</span>}
        </div>
      </section>
    </>
  );
}
