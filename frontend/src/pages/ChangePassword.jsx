import { useState } from "react";
import { api } from "../api.js";
import Field from "../components/Field.jsx";

const EMPTY = { current_password: "", new_password: "", confirm: "" };

export default function ChangePassword() {
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setErrors({});
    setMsg(null);
    if (form.new_password !== form.confirm) {
      setErrors({ confirm: "Passwords do not match" });
      return;
    }
    setBusy(true);
    try {
      await api("/auth/password", {
        method: "PUT",
        body: { current_password: form.current_password, new_password: form.new_password },
      });
      setForm(EMPTY);
      setMsg({ ok: true, text: "Password changed." });
    } catch (err) {
      setErrors(err.details || {});
      setMsg({ ok: false, text: err.message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card narrow" onSubmit={submit}>
      <h1>Change password</h1>
      {msg && <div className={`alert ${msg.ok ? "ok" : "error"}`}>{msg.text}</div>}
      <Field label="Current password" error={errors.current_password}>
        <input type="password" autoComplete="current-password" value={form.current_password}
               onChange={set("current_password")} required />
      </Field>
      <Field label="New password" error={errors.new_password}>
        <input type="password" autoComplete="new-password" value={form.new_password}
               onChange={set("new_password")} required minLength={8} />
      </Field>
      <Field label="Confirm new password" error={errors.confirm}>
        <input type="password" autoComplete="new-password" value={form.confirm}
               onChange={set("confirm")} required />
      </Field>
      <button disabled={busy}>{busy ? "Saving…" : "Change password"}</button>
    </form>
  );
}
