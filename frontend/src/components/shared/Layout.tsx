import { useEffect, useMemo, useState } from "react";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Bell,
  Bot,
  FileText,
  LayoutDashboard,
  LogOut,
  MessageSquare,
  Menu,
  Settings,
  TrendingUp,
  Users,
  X,
} from "lucide-react";

import { useAuthStore } from "@/store/authStore";
import { notificationsApi } from "@/lib/api";
import { cn } from "@/lib/utils";

type NavItem = {
  path: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  roles: string[];
};

export default function Layout() {
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  const loadNotifications = async () => {
    try {
      const response = await notificationsApi.getUnreadCount();
      setUnreadCount(response.data.unread_count || 0);
    } catch (error) {
      setUnreadCount(0);
    }
  };

  useEffect(() => {
    loadNotifications();
    const interval = setInterval(loadNotifications, 30000);
    const onNotificationsUpdated = () => loadNotifications();
    window.addEventListener("notifications:updated", onNotificationsUpdated);
    return () => {
      clearInterval(interval);
      window.removeEventListener("notifications:updated", onNotificationsUpdated);
    };
  }, []);

  const navItems = useMemo<NavItem[]>(
    () => [
      { path: "/dashboard", label: "Dashboard", icon: LayoutDashboard, roles: ["intern", "team_lead", "admin"] },
      { path: "/agent", label: "AI Assistant", icon: MessageSquare, roles: ["intern", "team_lead", "admin"] },
      { path: "/matching", label: "Matching", icon: Users, roles: ["intern", "team_lead", "admin"] },
      { path: "/notifications", label: "Notifications", icon: Bell, roles: ["intern", "team_lead", "admin"] },
      { path: "/resume", label: "Resume Upload", icon: FileText, roles: ["intern"] },
      { path: "/skills", label: "Skill Progress", icon: TrendingUp, roles: ["intern"] },
      { path: "/agent-jobs", label: "Agent Jobs", icon: Bot, roles: ["admin"] },
      { path: "/settings", label: "Settings", icon: Settings, roles: ["intern", "team_lead", "admin"] },
    ],
    [],
  );

  const allowedNavItems = navItems.filter((item) => item.roles.includes(user?.role || ""));

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 via-white to-slate-100">
      <nav className="fixed top-0 z-50 w-full border-b border-border/80 bg-white/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen((open) => !open)}
              className="rounded-md p-2 text-slate-500 hover:bg-slate-100 lg:hidden"
            >
              {sidebarOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
            <Link to="/dashboard" className="flex items-center gap-2">
              <div className="rounded-md bg-cyan-600 px-2 py-1 text-xs font-semibold tracking-wide text-white">
                ITMS
              </div>
              <span className="hidden text-sm font-medium text-slate-700 sm:inline">
                Intern Management
              </span>
            </Link>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate("/notifications")}
              className="relative rounded-full p-2 text-slate-500 hover:bg-slate-100"
            >
              <Bell size={18} />
              {unreadCount > 0 && (
                <span className="absolute right-0 top-0 inline-flex min-h-5 min-w-5 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-semibold text-white">
                  {unreadCount}
                </span>
              )}
            </button>

            <div className="hidden text-right sm:block">
              <p className="text-sm font-medium text-slate-900">{user?.full_name}</p>
              <p className="text-xs capitalize text-muted-foreground">{user?.role?.replace("_", " ")}</p>
            </div>

            <button
              onClick={handleLogout}
              className="rounded-full p-2 text-slate-500 hover:bg-red-50 hover:text-red-600"
            >
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </nav>

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 w-64 border-r border-border bg-white/90 pt-16 transition-transform duration-300 lg:translate-x-0",
          sidebarOpen ? "translate-x-0" : "-translate-x-full",
        )}
      >
        <nav className="space-y-1 p-4">
          {allowedNavItems.map((item) => {
            const active =
              location.pathname === item.path ||
              location.pathname.startsWith(`${item.path}/`);
            return (
              <Link
                key={item.path}
                to={item.path}
                onClick={() => setSidebarOpen(false)}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors",
                  active
                    ? "bg-cyan-50 text-cyan-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900",
                )}
              >
                <item.icon className="h-4 w-4" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </aside>

      <main className="pt-16 lg:pl-64">
        <div className="mx-auto max-w-7xl p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
