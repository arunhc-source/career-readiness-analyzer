import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Building2, Clock, ExternalLink, Globe, MapPin, RefreshCw, Search } from "lucide-react";
import api, { errorMessage } from "../api";
import { Alert } from "../components/ui.jsx";

const SCOPES = [["all", "All"], ["remote", "Remote"], ["india", "India & worldwide-remote"]];

function ago(iso) {
  if (!iso) return "";
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86400000);
  if (days <= 0) return "Today";
  if (days === 1) return "Yesterday";
  return days < 30 ? `${days} days ago` : `${Math.floor(days / 30)} mo ago`;
}

function MatchBadge({ pct }) {
  if (pct == null) return <span className="match none" title="No recognisable skills in this listing">–</span>;
  const tone = pct >= 70 ? "hi" : pct >= 40 ? "mid" : "lo";
  return <span className={`match ${tone}`}>{pct}%<small>match</small></span>;
}

export default function LiveJobs() {
  const [q, setQ] = useState("");
  const [location, setLocation] = useState("");
  const [scope, setScope] = useState("all");
  const [sort, setSort] = useState("match");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async (override = {}) => {
    setLoading(true); setError("");
    try {
      const params = { q, location, scope, sort, ...override };
      const { data } = await api.get("/live-jobs/", { params });
      setData(data);
      if (!q) setQ(data.query);
    } catch (e) { setError(errorMessage(e)); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); /* eslint-disable-next-line */ }, [scope, sort]);

  const failed = data ? Object.entries(data.sources).filter(([, s]) => !s.ok && !/Not configured/.test(s.error || "")) : [];

  return (
    <>
      <div className="page-head">
        <div><h1>Live job vacancies <span className="live-dot" /></h1>
          <p className="muted">Real openings pulled from public job APIs, scored against <b>your</b> skills.</p></div>
        <button className="btn ghost" onClick={() => load()} disabled={loading}><RefreshCw size={15} className={loading ? "spin" : ""} /> Refresh</button>
      </div>

      <form className="searchbar" onSubmit={(e) => { e.preventDefault(); load(); }}>
        <Search size={18} />
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Role or skill, e.g. python developer" aria-label="Search jobs" />
        <input className="loc" value={location} onChange={(e) => setLocation(e.target.value)} placeholder="Location (optional)" aria-label="Location" />
        <button className="btn">Search</button>
      </form>

      <div className="toolbar">
        <div className="seg">{SCOPES.map(([k, l]) => <button key={k} className={scope === k ? "on" : ""} onClick={() => setScope(k)}>{l}</button>)}</div>
        <label className="inline">Sort
          <select value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="match">Best match</option><option value="recent">Most recent</option></select></label>
      </div>

      <Alert>{error}</Alert>
      {data && (
        <div className="sources">
          {Object.entries(data.sources).map(([name, s]) => (
            <span key={name} className={`src ${s.ok ? "ok" : /Not configured/.test(s.error || "") ? "off" : "bad"}`} title={s.error || ""}>
              {name}: {s.ok ? `${s.count} jobs` : /Not configured/.test(s.error || "") ? "add key for India jobs" : "unavailable"}</span>))}
        </div>
      )}
      {failed.length > 0 && <Alert kind="info">Some sources didn't respond ({failed.map(([n]) => n).join(", ")}). Results from the others are shown — try Refresh in a minute.</Alert>}

      {loading && !data && <p className="muted center">Fetching live vacancies…</p>}
      {data && data.total === 0 && !loading && <Alert kind="info">No openings found for "{data.query}". Try a broader keyword or the platform links below.</Alert>}

      <div className="job-list">
        {data?.jobs.map((j) => (
          <article key={j.id} className="card live-job">
            <div className="lj-top">
              <div>
                <h3>{j.title}</h3>
                <div className="meta">
                  <span><Building2 size={14} /> {j.company}</span>
                  <span><MapPin size={14} /> {j.location}</span>
                  {j.posted && <span><Clock size={14} /> {ago(j.posted)}</span>}
                  {j.remote && <span className="tag">Remote</span>}
                  {j.job_type && <span className="tag">{j.job_type}</span>}
                  <span className="tag src-tag">{j.source}</span>
                </div>
              </div>
              <MatchBadge pct={j.match_percentage} />
            </div>
            {j.snippet && <p className="muted small snippet">{j.snippet}</p>}
            {j.skills.length > 0 && (
              <div className="chips">
                {j.matched.map((s) => <span key={s} className="chip good">✓ {s}</span>)}
                {j.missing.map((s) => <Link key={s.id} to={`/courses?q=${encodeURIComponent(s.name)}`} className="chip warn" title="Find free courses">{s.name} ↗</Link>)}
              </div>
            )}
            <a className="btn sm" href={j.url} target="_blank" rel="noreferrer noopener">Apply <ExternalLink size={14} /></a>
          </article>
        ))}
      </div>

      {data && (
        <section className="card">
          <h3><Globe size={18} /> Search "{data.query}" on other platforms</h3>
          <p className="muted small">Opens each job board with your search pre-filled.</p>
          <div className="platforms">
            {data.platform_links.map((p) => (
              <a key={p.name} className="platform" href={p.url} target="_blank" rel="noreferrer noopener">
                {p.name} <ExternalLink size={14} /></a>))}
          </div>
        </section>
      )}
    </>
  );
}
