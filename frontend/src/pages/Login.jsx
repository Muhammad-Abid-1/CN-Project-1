import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import Field from "../components/Field.jsx";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(form.username, form.password);
      navigate("/students");
    } catch (err) {
      setError(`${err.status || ""} ${err.message}`.trim());
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card narrow" onSubmit={submit}>
      <h1>Log in</h1>
      {location.state?.registered && <div className="alert ok">Account created. Please log in.</div>}
      {error && <div className="alert error">{error}</div>}
      <Field label="Username">
        <input autoComplete="username" value={form.username}
               onChange={(e) => setForm({ ...form, username: e.target.value })} required />
      </Field>
      <Field label="Password">
        <input type="password" autoComplete="current-password" value={form.password}
               onChange={(e) => setForm({ ...form, password: e.target.value })} required />
      </Field>
      <button disabled={busy}>{busy ? "Logging in…" : "Log in"}</button>
      <p className="muted">No account? <Link to="/register">Register</Link></p>
    </form>
  );
}
