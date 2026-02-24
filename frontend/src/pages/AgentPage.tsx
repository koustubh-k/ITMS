import { useEffect, useMemo, useState } from "react";
import { Bot, Lightbulb, Send, Sparkles, Trash2 } from "lucide-react";

import { GlowCard } from "@/components/aceternity/GlowCard";
import { AgentMemoryPanel } from "@/components/shared/AgentMemoryPanel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useAgentStore } from "@/store/agentStore";
import { useAuthStore } from "@/store/authStore";

function formatTime(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "";
  }
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export default function AgentPage() {
  const [input, setInput] = useState("");
  const { user } = useAuthStore();
  const {
    messages,
    insights,
    onboarding,
    isLoadingContext,
    isSending,
    useStreaming,
    error,
    loadContext,
    sendMessage,
    clearHistory,
    setUseStreaming,
  } = useAgentStore();

  useEffect(() => {
    loadContext();
  }, [loadContext]);

  const hasMessages = messages.length > 0;
  const insightsPreview = useMemo(() => insights.slice(0, 3), [insights]);

  const onSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const message = input.trim();
    if (!message) return;
    setInput("");
    await sendMessage(message);
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-cyan-100 bg-gradient-to-r from-cyan-50 via-white to-emerald-50 p-6">
        <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight text-slate-900">
          <Bot className="h-6 w-6 text-cyan-600" />
          Agent Workspace
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          {user?.role === "admin"
            ? "Operations copilot focused on platform health, bottlenecks, and team utilization."
            : user?.role === "team_lead"
              ? "Team lead copilot focused on candidate fit, approvals, and skill-gap closure."
              : "Personal mentor focused on your profile quality, matching readiness, and growth."}
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <GlowCard>
            <div className="mb-3 flex items-start justify-between gap-3">
              <h2 className="flex items-center gap-2 font-semibold">
                <Sparkles className="h-4 w-4 text-cyan-600" />
                AI Chat
              </h2>
              <div className="flex items-center gap-2">
                <label className="flex items-center gap-2 text-xs text-slate-600">
                  <input
                    type="checkbox"
                    checked={useStreaming}
                    onChange={(event) => setUseStreaming(event.target.checked)}
                    className="h-4 w-4 rounded border-slate-300"
                  />
                  Stream
                </label>
                <Button size="sm" variant="outline" onClick={clearHistory}>
                  <Trash2 className="mr-1 h-4 w-4" />
                  Clear
                </Button>
              </div>
            </div>

            <div className="mb-4 max-h-[26rem] space-y-3 overflow-y-auto pr-1">
              {!hasMessages && (
                <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 p-4 text-sm text-slate-600">
                  Start with a clear prompt, for example: "Show my best team matches and why."
                </div>
              )}
              {messages.map((message) => (
                <div
                  key={message.id}
                  className={`rounded-lg p-3 ${
                    message.role === "assistant"
                      ? "border border-cyan-100 bg-cyan-50/60"
                      : "border border-slate-200 bg-white"
                  }`}
                >
                  <div className="mb-1 flex items-center justify-between text-xs">
                    <span className="font-medium capitalize text-slate-700">{message.role}</span>
                    <span className="text-slate-500">{formatTime(message.createdAt)}</span>
                  </div>
                  <p className="whitespace-pre-wrap text-sm text-slate-800">{message.content}</p>
                </div>
              ))}
              {isSending && (
                <div className="rounded-lg border border-cyan-100 bg-cyan-50/50 p-3 text-sm text-slate-600">
                  AI is thinking...
                </div>
              )}
            </div>

            <form onSubmit={onSubmit} className="space-y-2">
              <textarea
                value={input}
                onChange={(event) => setInput(event.target.value)}
                placeholder="Type your question..."
                rows={3}
                className="w-full resize-none rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm outline-none transition-colors focus:border-cyan-300"
              />
              <div className="flex justify-end">
                <Button type="submit" disabled={isSending || !input.trim()}>
                  <Send className="mr-1 h-4 w-4" />
                  Send
                </Button>
              </div>
            </form>
          </GlowCard>
        </div>

        <div className="space-y-4">
          <GlowCard glowColor="emerald">
            <h2 className="mb-3 flex items-center gap-2 font-semibold">
              <Lightbulb className="h-4 w-4 text-emerald-600" />
              Insights
            </h2>
            {isLoadingContext ? (
              <div className="space-y-2">
                <Skeleton className="h-10" />
                <Skeleton className="h-10" />
                <Skeleton className="h-10" />
              </div>
            ) : insightsPreview.length === 0 ? (
              <p className="text-sm text-slate-500">No proactive insights right now.</p>
            ) : (
              <div className="space-y-2">
                {insightsPreview.map((insight: any, idx: number) => (
                  <div key={`${insight.type}-${idx}`} className="rounded-lg border border-slate-200 bg-slate-50 p-2">
                    <div className="mb-1 flex items-center gap-2">
                      <Badge variant="outline">{insight.type || "info"}</Badge>
                      <Badge variant={insight.priority === "high" ? "destructive" : "secondary"}>
                        {insight.priority || "low"}
                      </Badge>
                    </div>
                    <p className="text-xs text-slate-700">{insight.message}</p>
                  </div>
                ))}
              </div>
            )}
          </GlowCard>

          <GlowCard glowColor="amber">
            <h2 className="mb-3 text-sm font-semibold text-slate-900">Onboarding Guide</h2>
            {isLoadingContext ? (
              <div className="space-y-2">
                <Skeleton className="h-9" />
                <Skeleton className="h-9" />
                <Skeleton className="h-9" />
              </div>
            ) : onboarding.length === 0 ? (
              <p className="text-sm text-slate-500">No onboarding steps available.</p>
            ) : (
              <div className="space-y-2">
                {onboarding.map((step: any) => (
                  <div key={step.step} className="rounded-lg border border-slate-200 bg-slate-50 p-2">
                    <p className="text-xs font-semibold text-slate-800">
                      Step {step.step}: {step.title}
                    </p>
                    <p className="text-xs text-slate-600">{step.description}</p>
                  </div>
                ))}
              </div>
            )}
          </GlowCard>

          <AgentMemoryPanel />
        </div>
      </div>
    </div>
  );
}
