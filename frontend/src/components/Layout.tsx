import {
  AlertOctagon,
  ArrowLeft,
  Bell,
  FileText,
  LayoutDashboard,
  LifeBuoy,
  LogOut,
  Package,
  RefreshCw,
  Settings,
  Shield,
  Wrench,
} from "lucide-react";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../features/auth/AuthContext";
import { useEventStream } from "../hooks/useEventStream";
import { BrandLogo } from "./BrandLogo";

const navGroups = [
  {
    label: "Workspace",
    items: [
      { to: "/dashboard", label: "Overview", icon: LayoutDashboard },
      { to: "/purchases", label: "Purchases", icon: Package },
      { to: "/documents", label: "Documents", icon: FileText },
    ],
  },
  {
    label: "Protection",
    items: [
      { to: "/warranties", label: "Warranties & Returns", icon: Shield },
      { to: "/refunds", label: "Refunds", icon: RefreshCw },
      { to: "/maintenance", label: "Maintenance", icon: Wrench },
      { to: "/recalls", label: "Recalls", icon: AlertOctagon },
    ],
  },
  {
    label: "Account",
    items: [
      { to: "/support", label: "Support", icon: LifeBuoy },
      { to: "/notifications", label: "Notifications", icon: Bell },
      { to: "/settings", label: "Settings", icon: Settings },
    ],
  },
];

export function Layout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const liveNotice = useEventStream(Boolean(user));

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-[#FAF9F6]">
      <aside className="w-full md:w-64 bg-white border-b md:border-b-0 md:border-r border-stone-200/80 flex flex-col shrink-0">
        <div className="px-5 py-5 border-b border-stone-100 flex items-center justify-between">
          <Link to="/dashboard">
            <BrandLogo />
          </Link>
        </div>

        <nav className="flex-1 p-3.5 space-y-5 overflow-x-auto flex md:block gap-4 md:gap-0">
          {navGroups.map((group) => (
            <div key={group.label} className="flex md:block items-center gap-1">
              <p className="hidden md:block px-3 mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                {group.label}
              </p>
              <div className="flex md:block space-y-0 md:space-y-0.5 gap-1 md:gap-0">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active =
                    location.pathname === item.to ||
                    (item.to === "/purchases" && location.pathname.startsWith("/purchases/"));
                  return (
                    <Link
                      key={item.to}
                      to={item.to}
                      className={`flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium whitespace-nowrap transition-colors ${
                        active
                          ? "bg-slate-900 text-white shadow-sm"
                          : "text-slate-600 hover:bg-stone-100 hover:text-slate-900"
                      }`}
                    >
                      <Icon className={`h-4 w-4 shrink-0 ${active ? "text-emerald-400" : ""}`} />
                      {item.label}
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="hidden md:block p-4 border-t border-stone-100">
          <div className="mb-3 px-2">
            <p className="text-sm font-medium text-slate-900 truncate">{user?.display_name}</p>
            <p className="text-xs text-slate-500 truncate">{user?.email}</p>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-2 px-3 py-2 text-sm font-medium text-slate-600 hover:text-red-600 hover:bg-red-50/70 rounded-lg transition-colors"
          >
            <LogOut className="h-4 w-4" />
            Sign out
          </button>
        </div>
      </aside>

      <main className="flex-1 p-6 md:p-10 max-w-6xl w-full mx-auto">
        {location.pathname !== "/dashboard" &&
          !location.pathname.startsWith("/purchases/") && (
            <div className="mb-4">
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-900 transition-colors"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Back to overview
              </Link>
            </div>
          )}
        <Outlet />
      </main>

      {liveNotice && (
        <div className="fixed bottom-5 right-5 z-50 px-4 py-2.5 rounded-xl bg-slate-900 text-white text-xs font-medium shadow-lg border border-slate-700">
          {liveNotice}
        </div>
      )}
    </div>
  );
}
