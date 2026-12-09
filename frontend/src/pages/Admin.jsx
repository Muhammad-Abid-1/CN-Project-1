import { useEffect, useState } from "react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";

export default function Admin() {
  const { user } = useAuth();
  const [users, setUsers] = useState([]);
  const [msg, setMsg] = useState(null);

  const load = async () => {
    try {
      setUsers(await api("/admin/users"));
    } catch (err) {
      setMsg({ ok: false, text: `${err.status} ${err.message}` });
    }
  };

  useEffect(() => {
    load();
  }, []);

  const setRole = async (u, role) => {
    setMsg(null);
    try {
      await api(`/admin/users/${u.id}`, { method: "PATCH", body: { role } });
      setMsg({ ok: true, text: `${u.username} is now ${role}.` });
      load();
    } catch (err) {
      setMsg({ ok: false, text: err.message });
    }
  };

  return (
    <section className="card">
      <h1>User administration</h1>
      <p className="muted">Admin-only route: GET /api/v1/admin/users, PATCH /api/v1/admin/users/:id</p>
      {msg && <div className={`alert ${msg.ok ? "ok" : "error"}`}>{msg.text}</div>}
      <table>
        <thead>
          <tr><th>#</th><th>Username</th><th>Role</th><th>Records</th><th>Created</th><th></th></tr>
        </thead>
        <tbody>
          {users.map((u) => (
            <tr key={u.id}>
              <td>{u.id}</td>
              <td>{u.username}</td>
              <td><span className={`role ${u.role}`}>{u.role}</span></td>
              <td>{u.records}</td>
              <td>{new Date(u.created_at).toLocaleString()}</td>
              <td>
                {u.id !== user.id &&
                  (u.role === "admin" ? (
                    <button className="secondary small" onClick={() => setRole(u, "user")}>Make user</button>
                  ) : (
                    <button className="small" onClick={() => setRole(u, "admin")}>Make admin</button>
                  ))}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
