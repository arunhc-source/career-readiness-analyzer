import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { ExternalLink, GraduationCap, Search, Star, Youtube } from "lucide-react";
import api, { errorMessage } from "../api";
import { Alert } from "../components/ui.jsx";

const TOPICS = ["Python", "Java", "React", "SQL", "Django", "Data Structures", "Machine Learning", "Docker", "Git", "AWS", "Power BI", "Communication"];
const KIND = { video: "Video", course: "Course", docs: "Tutorial" };

export default function Courses() {
  const [params, setParams] = useSearchParams();
  const [q, setQ] = useState(params.get("q") || "");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  const search = async (term) => {
    setError("");
    try { const { data } = await api.get("/courses/", { params: { q: term } }); setData(data); }
    catch (e) { setError(errorMessage(e)); }
  };
  useEffect(() => { search(params.get("q") || ""); setQ(params.get("q") || ""); }, [params]);

  const go = (term) => setParams(term ? { q: term } : {});

  return (
    <>
      <div className="page-head"><div><h1>Free courses, every platform</h1>
        <p className="muted">Pick any skill — jump straight into the free catalogue of {data?.platforms.length || 16} learning platforms.</p></div></div>

      <form className="searchbar" onSubmit={(e) => { e.preventDefault(); go(q.trim()); }}>
        <Search size={18} />
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Any skill or topic, e.g. React, SQL, Machine Learning" aria-label="Topic" />
        <button className="btn">Find courses</button>
      </form>
      <div className="chips topics">{TOPICS.map((t) => <button key={t} className="chip suggest" onClick={() => go(t)}>{t}</button>)}</div>
      <Alert>{error}</Alert>

      {data && (
        <>
          {data.live?.length > 0 && (
            <section className="card"><h3><Youtube size={18} /> Top YouTube picks for “{data.query}”</h3>
              {data.live.map((v) => (
                <a key={v.url} className="resource" href={v.url} target="_blank" rel="noreferrer noopener">
                  <div className="resource-main"><span className="resource-icon">▶️</span>
                    <div><b>{v.title}</b><div className="muted small">{v.provider}</div></div></div><ExternalLink size={15} /></a>))}
            </section>
          )}
          {!data.live_enabled && <Alert kind="info">Tip: add a <code>YOUTUBE_API_KEY</code> in <code>backend/.env</code> to see live top YouTube videos here.</Alert>}

          <h2 className="section-title">Free on every platform — “{data.query}”</h2>
          <div className="platform-grid">
            {data.platforms.map((p) => (
              <a key={p.platform} className="card course-card" href={p.url} target="_blank" rel="noreferrer noopener">
                <div className="row"><span className="badge">{KIND[p.kind]}</span><ExternalLink size={15} /></div>
                <h3>{p.platform}</h3>
                <p className="muted small">{p.note}</p>
              </a>))}
          </div>

          <h2 className="section-title"><Star size={18} /> Hand-picked free programmes</h2>
          <div className="platform-grid">
            {data.featured.map((f) => (
              <a key={f.url} className="card course-card featured" href={f.url} target="_blank" rel="noreferrer noopener">
                <GraduationCap size={20} className="grad-icon" />
                <h3>{f.title}</h3><p className="muted small">{f.platform}</p></a>))}
          </div>
          <p className="muted small">Links open each platform's own free catalogue search. Coursera/edX are free to audit; certificates may cost extra.</p>
        </>
      )}
    </>
  );
}
