// Small presentational helpers shared by several pages.

export function ProgressBar({ value, label }) {
  const v = Math.max(0, Math.min(100, value || 0));
  return (
    <div className="progress" role="progressbar" aria-valuenow={v} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
      <div className="progress-fill" style={{ width: `${v}%` }} />
    </div>
  );
}

export function ScoreRing({ value, size = 140 }) {
  const v = Math.max(0, Math.min(100, value || 0));
  const r = size / 2 - 12;
  const c = 2 * Math.PI * r;
  const color = v >= 75 ? "var(--green)" : v >= 40 ? "var(--amber)" : "var(--red)";
  return (
    <svg width={size} height={size} role="img" aria-label={`Readiness ${v}%`}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--line)" strokeWidth="12" />
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth="12"
        strokeLinecap="round" strokeDasharray={`${(v / 100) * c} ${c}`}
        transform={`rotate(-90 ${size / 2} ${size / 2})`} />
      <text x="50%" y="50%" textAnchor="middle" dominantBaseline="central" className="ring-text">{Math.round(v)}%</text>
    </svg>
  );
}

export function Chip({ children, tone = "neutral", onRemove }) {
  return (
    <span className={`chip ${tone}`}>
      {children}
      {onRemove && <button className="chip-x" onClick={onRemove} aria-label={`Remove ${children}`}>×</button>}
    </span>
  );
}

export function Alert({ kind = "error", children }) {
  if (!children) return null;
  return <div className={`alert ${kind}`} role={kind === "error" ? "alert" : "status"}>{children}</div>;
}

export const STATUS_LABEL = { not_started: "Not started", in_progress: "In progress", completed: "Completed" };
