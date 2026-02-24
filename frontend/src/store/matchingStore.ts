import { create } from "zustand";

import { internsApi, matchingApi, teamsApi } from "@/lib/api";

type MatchingState = {
  role: string | null;
  teams: any[];
  interns: any[];
  matchesByTeam: Record<string, any[]>;
  selectedTeam: string | null;
  myProposals: any[];
  myTeamSuggestions: any[];
  isLoading: boolean;
  isMatching: boolean;
  error: string | null;
  loadInitial: (role?: string) => Promise<void>;
  selectTeam: (teamId: string) => Promise<void>;
  approveMatch: (teamId: string, internId: string) => Promise<void>;
  rejectProposalByLead: (teamId: string, proposalId: string) => Promise<void>;
  autoApproveTop: (teamId: string, limit?: number) => Promise<void>;
  refreshInternView: () => Promise<void>;
  approveProposalByIntern: (proposalId: string) => Promise<void>;
  rejectProposalByIntern: (proposalId: string) => Promise<void>;
  requestTeamMatch: (teamId: string) => Promise<void>;
  clearError: () => void;
};

export const useMatchingStore = create<MatchingState>((set, get) => ({
  role: null,
  teams: [],
  interns: [],
  matchesByTeam: {},
  selectedTeam: null,
  myProposals: [],
  myTeamSuggestions: [],
  isLoading: false,
  isMatching: false,
  error: null,

  loadInitial: async (role?: string) => {
    set({ isLoading: true, error: null });
    try {
      if (role === "intern") {
        const [proposalsData, suggestionsData] = await Promise.all([
          matchingApi.getMyProposals(),
          matchingApi.getMyTeamSuggestions(8),
        ]);
        set({
          role: "intern",
          myProposals: proposalsData.data || [],
          myTeamSuggestions: suggestionsData.data || [],
          isLoading: false,
        });
        return;
      }

      const teamsRequest = role === "team_lead" ? teamsApi.listMine() : teamsApi.list();
      const [teamsData, internsData] = await Promise.all([teamsRequest, internsApi.list()]);
      set({
        role: role || null,
        teams: teamsData.data || [],
        interns: internsData.data || [],
        isLoading: false,
      });
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to load matching data",
        isLoading: false,
      });
    }
  },

  selectTeam: async (teamId: string) => {
    set({ selectedTeam: teamId, isMatching: true, error: null });
    try {
      const response = await matchingApi.getTeamMatches(teamId, 8);
      set((state) => ({
        matchesByTeam: { ...state.matchesByTeam, [teamId]: response.data || [] },
        isMatching: false,
      }));
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to fetch matches",
        isMatching: false,
      });
    }
  },

  approveMatch: async (teamId: string, internId: string) => {
    set({ isMatching: true, error: null });
    try {
      const role = get().role;
      const teamsRequest = role === "team_lead" ? teamsApi.listMine() : teamsApi.list();
      await matchingApi.approveMatch(teamId, internId);
      const [matches, teamsData, internsData] = await Promise.all([
        matchingApi.getTeamMatches(teamId, 8),
        teamsRequest,
        internsApi.list(),
      ]);
      set((state) => ({
        matchesByTeam: { ...state.matchesByTeam, [teamId]: matches.data || [] },
        teams: teamsData.data || [],
        interns: internsData.data || [],
        isMatching: false,
      }));
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to approve match",
        isMatching: false,
      });
    }
  },

  rejectProposalByLead: async (teamId: string, proposalId: string) => {
    set({ isMatching: true, error: null });
    try {
      await matchingApi.rejectByLead(proposalId);
      const response = await matchingApi.getTeamMatches(teamId, 8);
      set((state) => ({
        matchesByTeam: { ...state.matchesByTeam, [teamId]: response.data || [] },
        isMatching: false,
      }));
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to reject proposal",
        isMatching: false,
      });
    }
  },

  autoApproveTop: async (teamId: string, limit = 5) => {
    set({ isMatching: true, error: null });
    try {
      await matchingApi.autoApproveTop(teamId, limit);
      const response = await matchingApi.getTeamMatches(teamId, 8);
      set((state) => ({
        matchesByTeam: { ...state.matchesByTeam, [teamId]: response.data || [] },
        isMatching: false,
      }));
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to auto-approve matches",
        isMatching: false,
      });
    }
  },

  refreshInternView: async () => {
    set({ isMatching: true, error: null });
    try {
      const [proposalsData, suggestionsData] = await Promise.all([
        matchingApi.getMyProposals(),
        matchingApi.getMyTeamSuggestions(8),
      ]);
      set({
        myProposals: proposalsData.data || [],
        myTeamSuggestions: suggestionsData.data || [],
        isMatching: false,
      });
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to refresh matching view",
        isMatching: false,
      });
    }
  },

  approveProposalByIntern: async (proposalId: string) => {
    set({ isMatching: true, error: null });
    try {
      await matchingApi.approveByIntern(proposalId);
      await get().refreshInternView();
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to approve proposal",
        isMatching: false,
      });
    }
  },

  rejectProposalByIntern: async (proposalId: string) => {
    set({ isMatching: true, error: null });
    try {
      await matchingApi.rejectByIntern(proposalId);
      await get().refreshInternView();
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to reject proposal",
        isMatching: false,
      });
    }
  },

  requestTeamMatch: async (teamId: string) => {
    set({ isMatching: true, error: null });
    try {
      await matchingApi.requestTeam(teamId);
      await get().refreshInternView();
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to send team request",
        isMatching: false,
      });
    }
  },

  clearError: () => set({ error: null }),
}));
