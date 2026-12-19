import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { apiErrorMessage } from "../utils/apiErrors";

export default function Register() {
  const { register, user } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/" replace />;
  async function submit(event) {
    event.preventDefault(); setError(""); setBusy(true);
    try { await register(fullName, email, password); navigate("/", { replace: true }); }
    catch (err) { setError(apiErrorMessage(err, "Unable to create account. Check the details and try again.")); }
    finally { setBusy(false); }
  }
  return <main className="auth-page"><form className="auth-card" onSubmit={submit}>
    <p className="eyebrow">TASKFLOW WORKSPACE</p><h1>Create your account</h1><p className="auth-subtitle">Set up your workspace profile to get started.</p>
    <label>Full name<input autoComplete="name" required maxLength={160} value={fullName} onChange={e=>setFullName(e.target.value)} /></label>
    <label>Email address<input type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)} /></label>
    <label>Password<input type="password" autoComplete="new-password" minLength={10} maxLength={128} required value={password} onChange={e=>setPassword(e.target.value)} /><small>Use at least 10 characters.</small></label>
    {error && <p className="form-error" role="alert">{error}</p>}
    <button className="primary-button" disabled={busy}>{busy ? "Creating account…" : "Create account"}</button>
    <p className="auth-switch">Already registered? <Link to="/login">Sign in</Link></p>
  </form></main>;
}
