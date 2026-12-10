import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { LoadingState } from "@/components/ui/api-feedback";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { AdminDashboard } from "@/pages/admin/AdminDashboard";
import { UserManagementPage } from "@/pages/admin/UserManagementPage";
import { AnalyticsPage } from "@/pages/analytics/AnalyticsPage";
import { LoginPage } from "@/pages/auth/LoginPage";
import { RegisterPage } from "@/pages/auth/RegisterPage";
import { BrowseJobsPage } from "@/pages/candidate/BrowseJobsPage";
import { CandidateDashboard } from "@/pages/candidate/CandidateDashboard";
import { CandidateProfilePage } from "@/pages/candidate/CandidateProfilePage";
import { MyApplicationsPage } from "@/pages/candidate/MyApplicationsPage";
import { MyResumesPage } from "@/pages/candidate/MyResumesPage";
import { JobCandidatesPage } from "@/pages/recruiter/JobCandidatesPage";
import { ManageJobsPage } from "@/pages/recruiter/ManageJobsPage";
import { RecruiterDashboard } from "@/pages/recruiter/RecruiterDashboard";
import { RecruiterInterviewsPage } from "@/pages/recruiter/RecruiterInterviewsPage";

function RoleHomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <div className="min-h-screen flex items-center justify-center"><LoadingState label="Loading your workspace..." /></div>;
  if (!user) return <Navigate to="/login" replace />;
  if (user.role === "admin") return <Navigate to="/admin" replace />;
  if (user.role === "recruiter") return <Navigate to="/recruiter" replace />;
  return <Navigate to="/candidate" replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/" element={<RoleHomeRedirect />} />

          <Route
            path="/admin"
            element={
              <ProtectedRoute allowedRoles={["admin"]}>
                <AppShell><AdminDashboard /></AppShell>
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/users"
            element={
              <ProtectedRoute allowedRoles={["admin"]}>
                <AppShell><UserManagementPage /></AppShell>
              </ProtectedRoute>
            }
          />

          <Route
            path="/recruiter"
            element={
              <ProtectedRoute allowedRoles={["recruiter", "admin"]}>
                <AppShell><RecruiterDashboard /></AppShell>
              </ProtectedRoute>
            }
          />
          <Route
            path="/recruiter/jobs"
            element={
              <ProtectedRoute allowedRoles={["recruiter", "admin"]}>
                <AppShell><ManageJobsPage /></AppShell>
              </ProtectedRoute>
            }
          />
          <Route
            path="/recruiter/jobs/:jobId/candidates"
            element={
              <ProtectedRoute allowedRoles={["recruiter", "admin"]}>
                <AppShell><JobCandidatesPage /></AppShell>
              </ProtectedRoute>
            }
          />
          <Route
            path="/recruiter/interviews"
            element={
              <ProtectedRoute allowedRoles={["recruiter", "admin"]}>
                <AppShell><RecruiterInterviewsPage /></AppShell>
              </ProtectedRoute>
            }
          />

          <Route
            path="/analytics"
            element={
              <ProtectedRoute allowedRoles={["recruiter", "admin"]}>
                <AppShell><AnalyticsPage /></AppShell>
              </ProtectedRoute>
            }
          />

          <Route
            path="/candidate"
            element={
              <ProtectedRoute allowedRoles={["candidate"]}>
                <AppShell><CandidateDashboard /></AppShell>
              </ProtectedRoute>
            }
          />
          <Route
            path="/candidate/jobs"
            element={
              <ProtectedRoute allowedRoles={["candidate"]}>
                <AppShell><BrowseJobsPage /></AppShell>
              </ProtectedRoute>
            }
          />
          <Route
            path="/candidate/resumes"
            element={
              <ProtectedRoute allowedRoles={["candidate"]}>
                <AppShell><MyResumesPage /></AppShell>
              </ProtectedRoute>
            }
          />
          <Route
            path="/candidate/applications"
            element={
              <ProtectedRoute allowedRoles={["candidate"]}>
                <AppShell><MyApplicationsPage /></AppShell>
              </ProtectedRoute>
            }
          />
          <Route
            path="/candidate/profile"
            element={
              <ProtectedRoute allowedRoles={["candidate"]}>
                <AppShell><CandidateProfilePage /></AppShell>
              </ProtectedRoute>
            }
          />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
