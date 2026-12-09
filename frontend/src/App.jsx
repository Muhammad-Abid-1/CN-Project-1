import { Navigate, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { useAuth } from "./auth.jsx";
import HealthBadge from "./components/HealthBadge.jsx";
import Login from "./pages/Login.jsx";
import Register from "./pages/Register.jsx";
import ChangePassword from "./pages/ChangePassword.jsx";
import Students from "./pages/Students.jsx";
import Admin from "./pages/Admin.jsx";

function RequireAuth({ children, role }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="muted">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  if (role && user.role !== role)
    return <div className="alert error">403 – this page needs the {role} role.</div>;
  return children;
}

export default function App() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const onLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="layout">
      <header className="topbar">
        <span className="brand">Student Registry</span>
        <nav>
          {user ? (
            <>
              <NavLink to="/students">Students</NavLink>
              {user.role === "admin" && <NavLink to="/admin">Admin</NavLink>}
              <NavLink to="/password">Change password</NavLink>
              <span className="who">
                {user.username} <span className={`role ${user.role}`}>{user.role}</span>
              </span>
              <button className="link" onClick={onLogout}>Log out</button>
            </>
          ) : (
            <>
              <NavLink to="/login">Log in</NavLink>
              <NavLink to="/register">Register</NavLink>
            </>
          )}
        </nav>
      </header>

      <main className="content">
        <Routes>
          <Route path="/" element={<Navigate to={user ? "/students" : "/login"} replace />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/password" element={<RequireAuth><ChangePassword /></RequireAuth>} />
          <Route path="/students" element={<RequireAuth><Students /></RequireAuth>} />
          <Route path="/admin" element={<RequireAuth role="admin"><Admin /></RequireAuth>} />
          <Route path="*" element={<p>404 – page not found.</p>} />
        </Routes>
      </main>

      <footer className="footer">
        <HealthBadge />
      </footer>
    </div>
  );
}
