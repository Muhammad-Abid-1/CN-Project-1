import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import Field from "../components/Field.jsx";

export default function Register() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ username: "", password: "", confirm: "" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setErrors({});
    setError(null);
    if (form.password !== form.confirm) {
      setErrors({ confirm: "Passwords do not match" });
      return;
    }
    setBusy(true);
    try {
      await api("/auth/register", {
        method: "POST",
        body: { username: form.username, password: form.password },
      });
      navigate("/login", { state: { registered: true } });
    } catch (err) {
      setErrors(err.details || {});
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card narrow" onSubmit={submit}>
      <h1>Create account</h1>
      {error && <div className="alert error">{error}</div>}
      <Field label="Username" error={errors.username}>
        <input autoComplete="username" value={form.username} onChange={set("username")} required />
      </Field>
      <Field label="Password (8+ characters, letters and digits)" error={errors.password}>
        <input type="password" autoComplete="new-password" value={form.password}
               onChange={set("password")} required minLength={8} />
      </Field>
      <Field label="Confirm password" error={errors.confirm}>
        <input type="password" autoComplete="new-password" value={form.confirm}
               onChange={set("confirm")} required />
      </Field>
      <button disabled={busy}>{busy ? "Creating…" : "Register"}</button>
      <p className="muted">Already registered? <Link to="/login">Log in</Link></p>
    </form>
  );
}
