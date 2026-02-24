import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { useAuthStore } from "./store/authStore";
import { useEffect } from "react";
import Layout from "./components/shared/Layout";
import DashboardPage from "./pages/DashboardPage";
import MatchingPage from "./pages/MatchingPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import ResumeUploadPage from "./pages/ResumeUploadPage";
import SkillProgressPage from "./pages/SkillProgressPage";
import AgentJobsPage from "./pages/AgentJobsPage";
import NotificationsPage from "./pages/NotificationsPage";
import AgentPage from "./pages/AgentPage";
import SettingsPage from "./pages/SettingsPage";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuthStore();

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}

function RoleRoute({
  roles,
  children,
}: {
  roles: string[];
  children: React.ReactNode;
}) {
  const { user } = useAuthStore();
  if (!user || !roles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />;
  }
  return <>{children}</>;
}

function App() {
  const { fetchUser, isLoading } = useAuthStore();

  useEffect(() => {
    const path = window.location.pathname;
    if (path === "/login" || path === "/register") {
      useAuthStore.setState({ isLoading: false });
      return;
    }
    fetchUser();
  }, [fetchUser]);

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <BrowserRouter
      future={{
        v7_startTransition: true,
        v7_relativeSplatPath: true,
      }}
    >
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        <Route
          path="/"
          element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard" element={<DashboardPage />} />
          <Route
            path="matching"
            element={
              <RoleRoute roles={["intern", "team_lead", "admin"]}>
                <MatchingPage />
              </RoleRoute>
            }
          />
          <Route
            path="resume"
            element={
              <RoleRoute roles={["intern"]}>
                <ResumeUploadPage />
              </RoleRoute>
            }
          />
          <Route
            path="skills"
            element={
              <RoleRoute roles={["intern"]}>
                <SkillProgressPage />
              </RoleRoute>
            }
          />
          <Route
            path="agent-jobs"
            element={
              <RoleRoute roles={["admin"]}>
                <AgentJobsPage />
              </RoleRoute>
            }
          />
          <Route
            path="notifications"
            element={
              <RoleRoute roles={["intern", "team_lead", "admin"]}>
                <NotificationsPage />
              </RoleRoute>
            }
          />
          <Route
            path="agent"
            element={
              <RoleRoute roles={["intern", "team_lead", "admin"]}>
                <AgentPage />
              </RoleRoute>
            }
          />
          <Route
            path="settings"
            element={
              <RoleRoute roles={["intern", "team_lead", "admin"]}>
                <SettingsPage />
              </RoleRoute>
            }
          />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
