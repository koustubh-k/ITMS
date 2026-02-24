import { create } from "zustand";

import { agentApi, agentJobsApi, analyticsApi, internsApi, matchingApi } from "@/lib/api";

type DashboardState = {
  stats: any | null;
  adminOverview: any | null;
  adminInterns: any | null;
  adminTeams: any | null;
  recentJobs: any[];
  leadProposals: any[];
  insights: any[];
  workflow: any | null;
  internProfile: any | null;
  isLoading: boolean;
  error: string | null;
  lastLoadedAt: number | null;
  fetchDashboard: (role?: string, force?: boolean) => Promise<void>;
};

const CACHE_TTL_MS = 45_000;

export const useDashboardStore = create<DashboardState>((set, get) => ({
  stats: null,
  adminOverview: null,
  adminInterns: null,
  adminTeams: null,
  recentJobs: [],
  leadProposals: [],
  insights: [],
  workflow: null,
  internProfile: null,
  isLoading: false,
  error: null,
  lastLoadedAt: null,

  fetchDashboard: async (role, force = false) => {
    const { lastLoadedAt, isLoading } = get();
    if (isLoading) return;
    if (!force && lastLoadedAt && Date.now() - lastLoadedAt < CACHE_TTL_MS) return;

    set({ isLoading: true, error: null });
    try {
      if (role === "intern") {
        const [insightsData, profileData] = await Promise.all([agentApi.getInsights(), internsApi.getMe()]);
        set({
          stats: null,
          adminOverview: null,
          adminInterns: null,
          adminTeams: null,
          recentJobs: [],
          leadProposals: [],
          workflow: null,
          internProfile: profileData.data,
          insights: insightsData.data?.insights || [],
          lastLoadedAt: Date.now(),
          isLoading: false,
        });
        return;
      }

      if (role === "team_lead") {
        const [dashboardData, workflowData, insightsData, proposalsData] = await Promise.all([
          analyticsApi.getDashboard(),
          analyticsApi.getWorkflow(),
          agentApi.getInsights(),
          matchingApi.listProposals(),
        ]);
        set({
          stats: dashboardData.data,
          adminOverview: null,
          adminInterns: null,
          adminTeams: null,
          recentJobs: [],
          leadProposals: proposalsData.data || [],
          workflow: workflowData.data,
          internProfile: null,
          insights: insightsData.data?.insights || [],
          lastLoadedAt: Date.now(),
          isLoading: false,
        });
        return;
      }

      const [overviewData, internData, teamData, workflowData, insightsData, jobsData] = await Promise.all([
        analyticsApi.getOverview(),
        analyticsApi.getInterns(),
        analyticsApi.getTeams(),
        analyticsApi.getWorkflow(),
        agentApi.getInsights(),
        agentJobsApi.list(),
      ]);
      set({
        stats: null,
        adminOverview: overviewData.data,
        adminInterns: internData.data,
        adminTeams: teamData.data,
        recentJobs: jobsData.data || [],
        leadProposals: [],
        workflow: workflowData.data,
        internProfile: null,
        insights: insightsData.data?.insights || [],
        lastLoadedAt: Date.now(),
        isLoading: false,
      });
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to load dashboard",
        isLoading: false,
      });
    }
  },
}));

