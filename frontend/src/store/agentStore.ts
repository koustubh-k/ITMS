import { create } from "zustand";

import { agentApi } from "@/lib/api";

type AgentRole = "user" | "assistant";

export type AgentMessage = {
  id: string;
  role: AgentRole;
  content: string;
  createdAt: string;
};

type AgentState = {
  messages: AgentMessage[];
  insights: any[];
  onboarding: any[];
  isLoadingContext: boolean;
  isSending: boolean;
  useStreaming: boolean;
  error: string | null;
  loadContext: () => Promise<void>;
  sendMessage: (text: string) => Promise<void>;
  clearHistory: () => Promise<void>;
  setUseStreaming: (enabled: boolean) => void;
  clearError: () => void;
};

function msgId() {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

function normalizeHistory(history: any[]): AgentMessage[] {
  return (history || [])
    .filter((item) => item?.role === "user" || item?.role === "assistant")
    .map((item) => ({
      id: item.chat_id || msgId(),
      role: item.role,
      content: String(item.content || ""),
      createdAt: item.created_at || new Date().toISOString(),
    }));
}

function parseStreamPayload(raw: string): string {
  try {
    const parsed = JSON.parse(raw);
    return String(parsed?.content || "");
  } catch {
    return "";
  }
}

async function streamAgentReply(
  text: string,
  assistantMessageId: string,
  set: (fn: (state: AgentState) => Partial<AgentState>) => void,
): Promise<void> {
  let completed = false;
  const source = agentApi.getStreamChat(text);

  return new Promise<void>((resolve, reject) => {
    source.addEventListener("message", (event: MessageEvent<string>) => {
      const delta = parseStreamPayload(event.data);
      if (!delta) return;
      set((state) => ({
        messages: state.messages.map((message) =>
          message.id === assistantMessageId
            ? { ...message, content: `${message.content}${delta}` }
            : message,
        ),
      }));
    });

    source.addEventListener("done", () => {
      completed = true;
      source.close();
      resolve();
    });

    source.addEventListener("error", () => {
      source.close();
      if (completed) {
        resolve();
        return;
      }
      reject(new Error("Streaming response failed"));
    });
  });
}

export const useAgentStore = create<AgentState>((set, get) => ({
  messages: [],
  insights: [],
  onboarding: [],
  isLoadingContext: false,
  isSending: false,
  useStreaming: false,
  error: null,

  loadContext: async () => {
    if (get().isLoadingContext) {
      return;
    }
    set({ isLoadingContext: true, error: null });
    try {
      const [insightsRes, onboardingRes, historyRes] = await Promise.all([
        agentApi.getInsights(),
        agentApi.getOnboarding(),
        agentApi.getHistory(120),
      ]);
      set({
        insights: insightsRes.data?.insights || [],
        onboarding: onboardingRes.data?.guide || [],
        messages: normalizeHistory(historyRes.data?.messages || []),
        isLoadingContext: false,
      });
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || "Failed to load agent context",
        isLoadingContext: false,
      });
    }
  },

  sendMessage: async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || get().isSending) {
      return;
    }

    const userMessage: AgentMessage = {
      id: msgId(),
      role: "user",
      content: trimmed,
      createdAt: new Date().toISOString(),
    };
    set((state) => ({
      messages: [...state.messages, userMessage],
      isSending: true,
      error: null,
    }));

    const shouldStream = get().useStreaming;
    try {
      if (shouldStream) {
        const assistantMessageId = msgId();
        const placeholder: AgentMessage = {
          id: assistantMessageId,
          role: "assistant",
          content: "",
          createdAt: new Date().toISOString(),
        };
        set((state) => ({ messages: [...state.messages, placeholder] }));
        await streamAgentReply(trimmed, assistantMessageId, set);
      } else {
        const response = await agentApi.chat(trimmed);
        const assistantMessage: AgentMessage = {
          id: msgId(),
          role: "assistant",
          content: response.data?.response || "No response received.",
          createdAt: new Date().toISOString(),
        };
        set((state) => ({ messages: [...state.messages, assistantMessage] }));
      }
      set({ isSending: false });
    } catch (error: any) {
      set({
        error: error?.response?.data?.detail || error?.message || "Failed to get agent response",
        isSending: false,
      });
    }
  },

  clearHistory: async () => {
    try {
      await agentApi.clearHistory();
      set({ messages: [] });
    } catch (error: any) {
      set({ error: error?.response?.data?.detail || "Failed to clear chat history" });
    }
  },

  setUseStreaming: (enabled: boolean) => set({ useStreaming: enabled }),
  clearError: () => set({ error: null }),
}));

