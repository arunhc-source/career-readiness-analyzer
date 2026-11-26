import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { Bot, Briefcase, Compass, GraduationCap, LayoutDashboard, LogOut, Menu, Moon, Radio, Sparkles, Sun, Target, X } from "lucide-react";
import { useAuth } from "../AuthContext.jsx";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/coach", label: "AI Coach", icon: Bot, badge: "AI" },
  { to: "/live-jobs", label: "Live Jobs", icon: Radio, badge: "LIVE" },
  { to: "/courses", label: "Free Courses", icon: GraduationCap },
  { to: "/jobs", label: "Roles & Gap", icon: Briefcase },
  { to: "/learning", label: "My Learning", icon: Compass },
  { to: "/profile", label: "My Skills", icon: Target },
];

export function useTheme() {
  const [theme, setTheme] = useState(() => localStorage.getItem("theme") || "dark");
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("theme", theme);
  }, [theme]);
  return [theme, () => setTheme(theme === "dark" ? "light" : "dark")];
}

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const [theme, toggleTheme] = useTheme();
  useEffect(() => setOpen(false), [pathname]);

  return (
    <div className="shell">
      <aside className={`sidebar ${open ? "open" : ""}`}>
        <div className="logo"><span className="logo-mark"><Sparkles size={18} /></span>
          <div><b>CareerAI</b><small>Skill Gap Analyzer</small></div></div>
        <nav>
          {NAV.map(({ to, label, icon: Icon, end, badge }) => (
            <NavLink key={to} to={to} end={end} className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}>
              <Icon size={18} /> <span>{label}</span>
              {badge && <em className={`nav-badge ${badge === "LIVE" ? "live" : ""}`}>{badge}</em>}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-foot">
          <div className="user-pill">
            <span className="avatar">{(user?.full_name || "?")[0].toUpperCase()}</span>
            <div><b>{user?.full_name || "Student"}</b><small>{user?.email}</small></div>
          </div>
          <div className="foot-actions">
            <button className="icon-btn" onClick={toggleTheme} aria-label="Toggle theme" title="Toggle theme">
              {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}</button>
            <button className="icon-btn" onClick={() => { logout(); navigate("/login"); }} aria-label="Log out" title="Log out">
              <LogOut size={16} /></button>
          </div>
        </div>
      </aside>
      {open && <div className="scrim" onClick={() => setOpen(false)} />}
      <div className="main">
        <header className="topbar">
          <button className="icon-btn" onClick={() => setOpen(!open)} aria-label="Menu">{open ? <X size={18} /> : <Menu size={18} />}</button>
          <b>CareerAI</b>
        </header>
        <main className="container"><Outlet /></main>
        <footer className="footer">RNS Institute of Technology · Dept. of CSE · Mini Project 2026-27</footer>
      </div>
    </div>
  );
}
