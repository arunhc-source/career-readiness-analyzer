import { STATUS_LABEL } from "./ui.jsx";

const ICON = { video: "▶️", course: "🎓", docs: "📘" };

export default function ResourceCard({ resource, onStatus }) {
  return (
    <div className="resource">
      <div className="resource-main">
        <span className="resource-icon">{ICON[resource.resource_type] || "🔗"}</span>
        <div>
          <a href={resource.url} target="_blank" rel="noreferrer noopener">{resource.title}</a>
          <div className="muted small">{resource.skill_name} · {resource.provider}{resource.is_free ? " · Free" : ""}</div>
        </div>
      </div>
      {onStatus && (
        <select value={resource.status} onChange={(e) => onStatus(resource, e.target.value)}
          className={`status ${resource.status}`} aria-label="Learning status">
          {Object.entries(STATUS_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      )}
    </div>
  );
}
