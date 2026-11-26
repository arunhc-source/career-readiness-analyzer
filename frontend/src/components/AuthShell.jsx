import { Sparkles, Radio, GraduationCap, Bot } from "lucide-react";
import { useTheme } from "./Layout.jsx";

export default function AuthShell({ children }) {
  useTheme(); // applies the saved theme on the login screen too
  return (
    <div className="auth-wrap">
      <section className="auth-hero">
        <span className="logo-mark big"><Sparkles size={26} /></span>
        <h1>Know your gap.<br /><span className="grad">Close it. Get hired.</span></h1>
        <p>AI-powered career readiness for final-year students — analyse your resume, see live job vacancies scored against your skills, and learn for free.</p>
        <ul>
          <li><Bot size={18} /> AI career coach &amp; personalised plan</li>
          <li><Radio size={18} /> Real-time job vacancies, match-scored</li>
          <li><GraduationCap size={18} /> Free courses from every major platform</li>
        </ul>
      </section>
      <section className="auth-side">{children}</section>
    </div>
  );
}
