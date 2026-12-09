import { useEffect, useState } from "react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import Field from "../components/Field.jsx";

const EMPTY = { full_name: "", roll_number: "", department: "", phone: "" };

export default function Students() {
  const { user } = useAuth();
  const isAdmin = user.role === "admin";
  const [departments, setDepartments] = useState([]);
  const [records, setRecords] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [editingId, setEditingId] = useState(null);
  const [errors, setErrors] = useState({});
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    try {
      setRecords(await api("/students"));
    } catch (err) {
      setMsg({ ok: false, text: err.message });
    }
  };

  useEffect(() => {
    api("/students/departments").then(setDepartments).catch(() => {});
    load();
  }, []);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const reset = () => {
    setForm(EMPTY);
    setEditingId(null);
    setErrors({});
  };

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErrors({});
    setMsg(null);
    try {
      if (editingId) {
        await api(`/students/${editingId}`, { method: "PUT", body: form });
        setMsg({ ok: true, text: "Record updated." });
      } else {
        await api("/students", { method: "POST", body: form });
        setMsg({ ok: true, text: "Student registered." });
      }
      reset();
      load();
    } catch (err) {
      setErrors(err.details || {});
      setMsg({ ok: false, text: err.message });
    } finally {
      setBusy(false);
    }
  };

  const edit = (r) => {
    setEditingId(r.id);
    setForm({ full_name: r.full_name, roll_number: r.roll_number, department: r.department, phone: r.phone });
    setErrors({});
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const remove = async (r) => {
    if (!window.confirm(`Delete record of ${r.full_name}?`)) return;
    try {
      await api(`/students/${r.id}`, { method: "DELETE" });
      setMsg({ ok: true, text: "Record deleted." });
      load();
    } catch (err) {
      setMsg({ ok: false, text: `${err.status} ${err.message}` });
    }
  };

  return (
    <>
      <form className="card" onSubmit={submit}>
        <h1>{editingId ? `Edit record #${editingId}` : "Student registration"}</h1>
        {msg && <div className={`alert ${msg.ok ? "ok" : "error"}`}>{msg.text}</div>}
        <div className="grid">
          <Field label="Full name" error={errors.full_name}>
            <input value={form.full_name} onChange={set("full_name")} required maxLength={100} />
          </Field>
          <Field label="Roll number" error={errors.roll_number}>
            <input value={form.roll_number} onChange={set("roll_number")} required maxLength={20} />
          </Field>
          <Field label="Department" error={errors.department}>
            <select value={form.department} onChange={set("department")} required>
              <option value="">Select…</option>
              {departments.map((d) => <option key={d}>{d}</option>)}
            </select>
          </Field>
          <Field label="Phone (encrypted at rest)" error={errors.phone}>
            <input value={form.phone} onChange={set("phone")} required placeholder="+92 300 1234567" />
          </Field>
        </div>
        <div className="actions">
          <button disabled={busy}>{editingId ? "Save changes" : "Register student"}</button>
          {editingId && <button type="button" className="secondary" onClick={reset}>Cancel</button>}
        </div>
      </form>

      <section className="card">
        <h2>{isAdmin ? "All records" : "My records"} ({records.length})</h2>
        {records.length === 0 ? (
          <p className="muted">No records yet.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>#</th><th>Name</th><th>Roll no.</th><th>Department</th><th>Phone</th>
                {isAdmin && <th>Owner</th>}
                <th></th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id}>
                  <td>{r.id}</td>
                  <td>{r.full_name}</td>
                  <td>{r.roll_number}</td>
                  <td>{r.department}</td>
                  <td>{r.phone}</td>
                  {isAdmin && <td>{r.owner}</td>}
                  <td className="row-actions">
                    <button className="secondary small" onClick={() => edit(r)}>Edit</button>
                    {isAdmin && <button className="danger small" onClick={() => remove(r)}>Delete</button>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </>
  );
}
