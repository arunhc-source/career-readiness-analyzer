import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext.jsx";
import { errorMessage } from "../api";
import { Alert } from "../components/ui.jsx";
import AuthShell from "../components/AuthShell.jsx";

export default function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError("");
    try { await login(email, password); navigate("/"); }
    catch (err) { setError(errorMessage(err, "Invalid email or password.")); }
    finally { setBusy(false); }
  };

  return (
    <AuthShell>
    <form className="card auth" onSubmit={submit}>
      <h1>Welcome back</h1>
      <p className="muted">Log in to see your career readiness.</p>
      <Alert>{error}</Alert>
      <label>Email<input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" /></label>
      <label>Password<input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" /></label>
      <button className="btn" disabled={busy}>{busy ? "Signing in…" : "Login"}</button>
      <p className="muted small">New here? <Link to="/register">Create an account</Link></p>
    </form>
    </AuthShell>
  );
}
