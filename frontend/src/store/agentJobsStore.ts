import { create } from "zustand";

import api from "@/lib/api";

type AgentJobsState = {
  jobs: any[];
  isLoading: boolean;
  runningAction: "batch" | "scan" | null;
  error: string | null;
  loadJobs: () => Promise<void>;
  triggerBatchMatch: () => Promise<void>;
  triggerSkillScan: () => Promise<void>;
};

export const useAgentJobsStore = create<AgentJobsState>((set, get) => ({
  jobs: [],
  isLoading: false,
  runningAction: null,
  error: null,

  loadJobs: async () => {
    set({ isLoading: true, error: null });
    try {
      const response = await api.get("/api/v1/agent-jobs/");
      set({ jobs: response.data, isLoading: false });
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to load agent jobs",
        isLoading: false,
      });
    }
  },

  triggerBatchMatch: async () => {
    set({ runningAction: "batch", error: null });
    try {
      await api.post("/api/v1/agent-jobs/batch-match");
      await get().loadJobs();
      set({ runningAction: null });
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to trigger batch match",
        runningAction: null,
      });
    }
  },

  triggerSkillScan: async () => {
    set({ runningAction: "scan", error: null });
    try {
      await api.post("/api/v1/agent-jobs/skill-scan");
      await get().loadJobs();
      set({ runningAction: null });
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to trigger skill scan",
        runningAction: null,
      });
    }
  },
}));
