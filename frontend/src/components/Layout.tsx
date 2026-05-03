import { Link, NavLink, Outlet } from "react-router-dom";

import { useAuth } from "../lib/auth";

const navItem = ({ isActive }: { isActive: boolean }) =>
  `px-3 py-2 rounded-md text-sm font-medium ${
    isActive ? "bg-slate-900 text-white" : "text-slate-700 hover:bg-slate-200"
  }`;

export function Layout() {
  const { logout } = useAuth();

  return (
    <div className="min-h-full">
      <header className="border-b bg-white">
        <div className="mx-auto max-w-6xl px-4 py-3 flex items-center justify-between">
          <Link to="/" className="font-semibold text-slate-900">
            HR Multi-Agent
          </Link>
          <nav className="flex gap-2 flex-wrap">
            <NavLink to="/" end className={navItem}>
              Dashboard
            </NavLink>
            <NavLink to="/candidates" className={navItem}>
              Candidates
            </NavLink>
            <NavLink to="/jobs" className={navItem}>
              Jobs
            </NavLink>
            <NavLink to="/matches" className={navItem}>
              Matches
            </NavLink>
            <NavLink to="/documents" className={navItem}>
              Documents
            </NavLink>
            <NavLink to="/chat" className={navItem}>
              AI Chat
            </NavLink>
          </nav>
          <button
            type="button"
            onClick={logout}
            className="text-sm px-3 py-2 rounded-md bg-slate-100 hover:bg-slate-200"
          >
            Logout
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  );
}
