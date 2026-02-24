import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const API_PREFIX = "/api/v1";

const api = axios.create({
  baseURL: API_URL,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

let refreshPromise: Promise<unknown> | null = null;

// Request interceptor
api.interceptors.request.use(
  (config) => {
    return config;
  },
  (error) => {
    return Promise.reject(error);
  },
);

// Response interceptor
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config as (typeof error.config & {
      _retry?: boolean;
    }) | null;
    if (!originalRequest) {
      return Promise.reject(error);
    }

    const requestUrl = originalRequest?.url || "";
    const isRefreshRequest = requestUrl.includes(`${API_PREFIX}/auth/refresh`);
    const isAuthRequest =
      requestUrl.includes(`${API_PREFIX}/auth/login`) ||
      requestUrl.includes(`${API_PREFIX}/auth/register`) ||
      requestUrl.includes(`${API_PREFIX}/auth/logout`);

    if (
      error.response?.status === 401 &&
      !originalRequest?._retry &&
      !isRefreshRequest &&
      !isAuthRequest
    ) {
      originalRequest._retry = true;

      try {
        if (!refreshPromise) {
          refreshPromise = api
            .post(`${API_PREFIX}/auth/refresh`)
            .finally(() => {
              refreshPromise = null;
            });
        }
        await refreshPromise;
        return api(originalRequest);
      } catch (refreshError) {
        const path = window.location.pathname;
        const onAuthPage = path === "/login" || path === "/register";
        if (!onAuthPage) {
          window.location.assign("/login");
        }
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  },
);

export default api;

// Auth API
export const authApi = {
  login: (email: string, password: string) =>
    api.post(
      `${API_PREFIX}/auth/login`,
      new URLSearchParams({ username: email, password }),
      {
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
      },
    ),
  register: (data: {
    email: string;
    password: string;
    full_name: string;
    role: string;
  }) => api.post(`${API_PREFIX}/auth/register`, data),
  logout: () => api.post(`${API_PREFIX}/auth/logout`),
  me: () => api.get(`${API_PREFIX}/auth/me`),
  updateMe: (data: { full_name?: string; avatar_url?: string }) =>
    api.put(`${API_PREFIX}/auth/me`, data),
  listUsers: (params?: { role?: string; limit?: number }) =>
    api.get(`${API_PREFIX}/auth/users`, { params }),
};

// Interns API
export const internsApi = {
  list: (params?: { status_filter?: string; skill?: string }) =>
    api.get(`${API_PREFIX}/interns/`, { params }),
  getMe: () => api.get(`${API_PREFIX}/interns/me`),
  updateMe: (data: any) => api.put(`${API_PREFIX}/interns/me`, data),
  getById: (id: string) => api.get(`${API_PREFIX}/interns/${id}`),
  generateQuestionnaire: (skill: string) =>
    api.post(`${API_PREFIX}/interns/questionnaire/generate`, { skill }),
  submitQuestionnaire: (payload: { questionnaire_id: string; answers: { question: string; answer: string }[] }) =>
    api.post(`${API_PREFIX}/interns/questionnaire/submit`, payload),
};

// Teams API
export const teamsApi = {
  list: (params?: { skill?: string }) =>
    api.get(`${API_PREFIX}/teams/`, { params }),
  listMine: (params?: { skill?: string }) =>
    api.get(`${API_PREFIX}/teams/my`, { params }),
  getById: (id: string) => api.get(`${API_PREFIX}/teams/${id}`),
  getInternTeams: (internId: string) => api.get(`${API_PREFIX}/teams/intern/${internId}/teams`),
  create: (data: any) => api.post(`${API_PREFIX}/teams/`, data),
  update: (id: string, data: any) => api.put(`${API_PREFIX}/teams/${id}`, data),
  delete: (id: string) => api.delete(`${API_PREFIX}/teams/${id}`),
  addMember: (teamId: string, internId: string) =>
    api.post(`${API_PREFIX}/teams/${teamId}/members/${internId}`),
  removeMember: (teamId: string, internId: string) =>
    api.delete(`${API_PREFIX}/teams/${teamId}/members/${internId}`),
};

// Matching API
export const matchingApi = {
  getTeamMatches: (teamId: string, limit?: number) =>
    api.get(`${API_PREFIX}/matching/team/${teamId}`, { params: { limit } }),
  approveMatch: (teamId: string, internId: string) =>
    api.post(
      `${API_PREFIX}/matching/team/${teamId}/intern/${internId}/approve`,
    ),
  rejectByLead: (proposalId: string) =>
    api.post(`${API_PREFIX}/matching/proposals/${proposalId}/lead-reject`),
  autoApproveTop: (teamId: string, limit = 5) =>
    api.post(`${API_PREFIX}/matching/team/${teamId}/auto-approve`, null, {
      params: { limit },
    }),
  listProposals: () => api.get(`${API_PREFIX}/matching/proposals`),
  getMyProposals: () => api.get(`${API_PREFIX}/matching/me/proposals`),
  getMyTeamSuggestions: (limit = 6) =>
    api.get(`${API_PREFIX}/matching/me/team-suggestions`, { params: { limit } }),
  approveByIntern: (proposalId: string) =>
    api.post(`${API_PREFIX}/matching/proposals/${proposalId}/intern-approve`),
  rejectByIntern: (proposalId: string) =>
    api.post(`${API_PREFIX}/matching/proposals/${proposalId}/intern-reject`),
  requestTeam: (teamId: string) => api.post(`${API_PREFIX}/matching/team/${teamId}/request`),
  recalculateScores: () => api.post(`${API_PREFIX}/matching/recalculate-scores`),
  getInternMatches: (internId: string, limit?: number) =>
    api.get(`${API_PREFIX}/matching/intern/${internId}/teams`, {
      params: { limit },
    }),
};

// Agent API
export const agentApi = {
  chat: (message: string, context?: any) =>
    api.post(`${API_PREFIX}/agent/chat`, { message, context }),
  getStreamChat: (message: string) => {
    const params = new URLSearchParams({ message });
    return new EventSource(
      `${API_URL}${API_PREFIX}/agent/chat/stream?${params}`,
      {
        withCredentials: true,
      },
    );
  },
  getInsights: () => api.get(`${API_PREFIX}/agent/insights`),
  getOnboarding: () => api.get(`${API_PREFIX}/agent/onboarding`),
  getHistory: (limit = 100) => api.get(`${API_PREFIX}/agent/history`, { params: { limit } }),
  clearHistory: () => api.delete(`${API_PREFIX}/agent/history`),
};

// Analytics API
export const analyticsApi = {
  getDashboard: () => api.get(`${API_PREFIX}/analytics/dashboard`),
  getOverview: () => api.get(`${API_PREFIX}/analytics/overview`),
  getInterns: () => api.get(`${API_PREFIX}/analytics/interns`),
  getTeams: () => api.get(`${API_PREFIX}/analytics/teams`),
  getWorkflow: () => api.get(`${API_PREFIX}/analytics/workflow`),
  getSkills: () => api.get(`${API_PREFIX}/analytics/skills`),
  getTrends: (days?: number) =>
    api.get(`${API_PREFIX}/analytics/trends`, { params: { days } }),
};

// Notifications API
export const notificationsApi = {
  list: () => api.get(`${API_PREFIX}/notifications/`),
  markRead: (id: string) => api.put(`${API_PREFIX}/notifications/${id}/read`),
  markAllRead: () => api.post(`${API_PREFIX}/notifications/read-all`),
  clearAll: () => api.delete(`${API_PREFIX}/notifications/`),
  dismiss: (id: string) => api.delete(`${API_PREFIX}/notifications/${id}`),
  getUnreadCount: () => api.get(`${API_PREFIX}/notifications/unread-count`),
};

// Resume API
export const resumeApi = {
  upload: (formData: FormData) =>
    api.post(`${API_PREFIX}/resume/upload`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
  history: () => api.get(`${API_PREFIX}/resume/history`),
};

// Skills API
export const skillsApi = {
  progression: () => api.get(`${API_PREFIX}/skills/progression`),
  progressionByIntern: (internId: string) =>
    api.get(`${API_PREFIX}/skills/progression/${internId}`),
  update: (skills: { name: string; level?: string; proficiency?: string }[]) =>
    api.post(`${API_PREFIX}/skills/update`, { skills }),
  confirmInferred: (payload: { skills: any[]; notification_id?: string }) =>
    api.post(`${API_PREFIX}/skills/confirm-inferred`, payload),
};

// Agent Jobs API
export const agentJobsApi = {
  list: () => api.get(`${API_PREFIX}/agent-jobs/`),
  getById: (jobId: string) => api.get(`${API_PREFIX}/agent-jobs/${jobId}`),
  triggerBatchMatch: () => api.post(`${API_PREFIX}/agent-jobs/batch-match`),
  triggerSkillScan: () => api.post(`${API_PREFIX}/agent-jobs/skill-scan`),
};

// Exports API
export const exportsApi = {
  availableTypes: () => api.get(`${API_PREFIX}/exports/available-types`),
  downloadCsv: (type: string) =>
    api.get(`${API_PREFIX}/exports/csv`, {
      params: { type },
      responseType: "blob",
    }),
};
