import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext.jsx";
import { errorMessage } from "../api";
import { Alert } from "../components/ui.jsx";
import AuthShell from "../components/AuthShell.jsx";

export default function Register() {
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError("");
    try { await register(form.full_name, form.email.trim().toLowerCase(), form.password); navigate("/profile"); }
    catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  };

  return (
    <AuthShell>
    <form className="card auth" onSubmit={submit}>
      <h1>Create your account</h1>
      <p className="muted">Start by adding your skills or uploading a resume.</p>
      <Alert>{error}</Alert>
      <label>Full name<input required value={form.full_name} onChange={set("full_name")} /></label>
      <label>Email<input type="email" required value={form.email} onChange={set("email")} autoComplete="email" /></label>
      <label>Password<input type="password" required minLength={8} value={form.password} onChange={set("password")} autoComplete="new-password" />
        <span className="muted small">At least 8 characters, not too common.</span></label>
      <button className="btn" disabled={busy}>{busy ? "Creating…" : "Register"}</button>
      <p className="muted small">Already registered? <Link to="/login">Login</Link></p>
    </form>
    </AuthShell>
  );
}
