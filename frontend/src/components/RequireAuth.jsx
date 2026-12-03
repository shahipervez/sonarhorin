import { Link, Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../auth";

/** role: undefined = any signed-in user · "employer" · "admin". The server checks the same rules on every API call. */
export default function RequireAuth({ children, role }) {
  const { user, ready } = useAuth();
  const loc = useLocation();
  if (!ready) return <div className="page"><div className="wrap"><p className="muted">Loading…</p></div></div>;
  if (!user) return <Navigate to={`/login?next=${encodeURIComponent(loc.pathname)}${role === "employer" ? "&as=employer" : ""}`} replace />;
  if (role === "admin" && user.role !== "admin") return <Forbidden what="the admin dashboard" />;
  if (role === "employer" && !["employer", "admin"].includes(user.role)) return <Forbidden what="the employer panel" employer />;
  return children;
}

function Forbidden({ what, employer }) {
  return (
    <div className="page"><div className="wrap narrow" style={{ padding: "80px 0" }}>
      <h1 className="h2">No access</h1>
      <p className="muted">Your account can't open {what}.</p>
      {employer && <p><Link className="btn btn-ink" to="/register?as=employer">Create an employer account →</Link></p>}
      <p><Link className="link" to="/">← Back home</Link></p>
    </div></div>
  );
}
