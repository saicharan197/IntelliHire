import React from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  BarChart3,
  Briefcase,
  Calendar,
  FileText,
  LayoutDashboard,
  LogOut,
  ShieldCheck,
  Sparkles,
  UserCheck,
  Users,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  if (!user) return <>{children}</>;

  const navItems: NavItem[] =
    user.role === "admin"
      ? [
          { to: "/admin", label: "Admin Overview", icon: LayoutDashboard },
          { to: "/recruiter/jobs", label: "All Jobs & ATS", icon: Briefcase },
          { to: "/recruiter/interviews", label: "Interviews", icon: Calendar },
          { to: "/analytics", label: "Analytics", icon: BarChart3 },
          { to: "/admin/users", label: "User Management", icon: Users },
        ]
      : user.role === "recruiter"
      ? [
          { to: "/recruiter", label: "Recruiter Dashboard", icon: LayoutDashboard },
          { to: "/recruiter/jobs", label: "Job Postings", icon: Briefcase },
          { to: "/recruiter/interviews", label: "Interviews", icon: Calendar },
          { to: "/analytics", label: "Analytics", icon: BarChart3 },
        ]
      : [
          { to: "/candidate", label: "Candidate Dashboard", icon: LayoutDashboard },
          { to: "/candidate/jobs", label: "Browse Jobs", icon: Briefcase },
          { to: "/candidate/resumes", label: "My Resumes", icon: FileText },
          { to: "/candidate/applications", label: "My Applications", icon: UserCheck },
          { to: "/candidate/profile", label: "My Profile", icon: ShieldCheck },
        ];

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="w-64 shrink-0 border-r bg-white flex flex-col justify-between hidden md:flex">
        <div>
          <div className="h-16 px-5 flex items-center gap-2.5 border-b">
            <div className="h-9 w-9 rounded-lg bg-primary text-primary-foreground flex items-center justify-center shadow-sm">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <div className="font-bold text-base tracking-tight text-slate-900">IntelliHire</div>
              <div className="text-[11px] text-muted-foreground">AI Recruitment Suite</div>
            </div>
          </div>

          <nav className="p-3 space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const active =
                location.pathname === item.to ||
                (item.to !== "/admin" &&
                  item.to !== "/recruiter" &&
                  item.to !== "/candidate" &&
                  location.pathname.startsWith(item.to));
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={cn(
                    "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                    active
                      ? "bg-primary/10 text-primary"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  )}
                >
                  <Icon className="h-4 w-4" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="p-4 border-t space-y-3">
          <div className="rounded-lg bg-slate-50 p-3 border">
            <div className="text-sm font-semibold text-slate-900 truncate">{user.full_name}</div>
            <div className="text-xs text-muted-foreground truncate">{user.email}</div>
            <Badge variant="secondary" className="mt-2 capitalize">
              {user.role}
            </Badge>
          </div>
          <Button variant="outline" size="sm" className="w-full justify-start" onClick={handleLogout}>
            <LogOut className="h-4 w-4 mr-2" />
            Sign Out
          </Button>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 border-b bg-white px-6 flex items-center justify-between md:hidden">
          <div className="flex items-center gap-2 font-bold text-slate-900">
            <Sparkles className="h-5 w-5 text-primary" />
            IntelliHire
          </div>
          <div className="flex items-center gap-2">
            <Badge variant="secondary" className="capitalize">{user.role}</Badge>
            <Button variant="ghost" size="sm" onClick={handleLogout}>
              <LogOut className="h-4 w-4" />
            </Button>
          </div>
        </header>

        <div className="md:hidden border-b bg-white px-4 py-2 flex gap-2 overflow-x-auto">
          {navItems.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              className={cn(
                "px-3 py-1.5 rounded-md text-xs font-medium whitespace-nowrap",
                location.pathname === item.to ? "bg-primary text-white" : "bg-slate-100 text-slate-700"
              )}
            >
              {item.label}
            </Link>
          ))}
        </div>

        <main className="flex-1 p-6 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
