import { useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  BarChart3,
  CheckCircle2,
  Clock3,
  Lightbulb,
  RefreshCw,
  Sparkles,
  TrendingUp,
  Users,
  Users2,
} from "lucide-react";

import { GlowCard } from "@/components/aceternity/GlowCard";
import { AgentMemoryPanel } from "@/components/shared/AgentMemoryPanel";
import { AIWorkflowVisualizer } from "@/components/shared/AIWorkflowVisualizer";
import { SkillQuestionnairePanel } from "@/components/shared/SkillQuestionnairePanel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuthStore } from "@/store/authStore";
import { useDashboardStore } from "@/store/dashboardStore";

function formatRelative(date: string | Date | undefined) {
  if (!date) return "-";
  const ts = new Date(date).getTime();
  if (Number.isNaN(ts)) return "-";
  const diffMins = Math.floor((Date.now() - ts) / 60000);
  if (diffMins < 1) return "just now";
  if (diffMins < 60) return `${diffMins} min ago`;
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours} hr ago`;
  const diffDays = Math.floor(diffHours / 24);
  return `${diffDays} day${diffDays > 1 ? "s" : ""} ago`;
}

function MetricBars({
  title,
  rows,
  colorClass = "bg-cyan-500",
}: {
  title: string;
  rows: { label: string; value: number }[];
  colorClass?: string;
}) {
  const max = Math.max(...rows.map((row) => row.value), 1);
  return (
    <GlowCard>
      <h3 className="mb-3 text-sm font-semibold text-slate-900">{title}</h3>
      <div className="space-y-2">
        {rows.map((row) => (
          <div key={row.label}>
            <div className="mb-1 flex items-center justify-between text-xs text-slate-600">
              <span>{row.label}</span>
              <span className="font-semibold text-slate-800">{row.value}</span>
            </div>
            <div className="h-2 rounded-full bg-slate-100">
              <div
                className={`h-2 rounded-full ${colorClass}`}
                style={{ width: `${Math.max((row.value / max) * 100, 4)}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </GlowCard>
  );
}

export default function DashboardPage() {
  const { user } = useAuthStore();
  const {
    stats,
    adminOverview,
    adminInterns,
    adminTeams,
    recentJobs,
    leadProposals,
    insights,
    workflow,
    internProfile,
    isLoading,
    error,
    fetchDashboard,
  } = useDashboardStore();
  const [expandedJobId, setExpandedJobId] = useState<string | null>(null);

  useEffect(() => {
    if (!user?.role) return;
    fetchDashboard(user.role);
  }, [fetchDashboard, user?.role]);

  const isIntern = user?.role === "intern";
  const isLead = user?.role === "team_lead";
  const isAdmin = user?.role === "admin";

  const adminSummary = adminOverview?.summary || {};
  const internStatusRows = useMemo(() => {
    const status = adminInterns?.status_breakdown || {};
    return [
      { label: "Available", value: Number(status.available || 0) },
      { label: "Assigned", value: Number(status.assigned || 0) },
      { label: "Onboarding", value: Number(status.onboarding || 0) },
      { label: "Inactive", value: Number(status.inactive || 0) },
    ];
  }, [adminInterns]);
  const topSkillRows = useMemo(
    () => (adminInterns?.top_skills || []).slice(0, 6).map((row: any) => ({ label: row.skill, value: row.count })),
    [adminInterns],
  );
  const teamUtilRows = useMemo(
    () =>
      (adminTeams?.teams || [])
        .slice(0, 8)
        .map((team: any) => ({ label: team.name, value: Number(team.utilization || 0) })),
    [adminTeams],
  );

  return (
    <div className="space-y-6">
      <div className="relative overflow-hidden rounded-2xl border border-cyan-100 bg-gradient-to-r from-cyan-50 via-white to-emerald-50 p-6">
        <div className="absolute -right-12 -top-12 h-32 w-32 rounded-full bg-cyan-200/30 blur-2xl" />
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Welcome back, {user?.full_name}</h1>
        <p className="mt-1 text-sm text-slate-600">
          {isAdmin
            ? "Operations control panel for analytics, jobs, and platform health."
            : isLead
              ? "Lead workspace for approvals, capacity, and candidate quality."
              : "Track your profile readiness, skill growth, and team opportunities."}
        </p>
        <div className="mt-4">
          <Button variant="outline" size="sm" onClick={() => fetchDashboard(user?.role, true)}>
            <RefreshCw className="mr-1 h-4 w-4" />
            Refresh
          </Button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {isLoading && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
        </div>
      )}

      {!isLoading && isIntern && (
        <>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <GlowCard glowColor="teal">
              <p className="text-sm text-muted-foreground">Profile Status</p>
              <div className="mt-3 flex items-end justify-between">
                <p className="text-2xl font-semibold capitalize">{internProfile?.profile_status || "draft"}</p>
                <Users className="h-5 w-5 text-cyan-600" />
              </div>
            </GlowCard>
            <GlowCard glowColor="emerald">
              <p className="text-sm text-muted-foreground">Skills Listed</p>
              <div className="mt-3 flex items-end justify-between">
                <p className="text-3xl font-semibold">{internProfile?.skills?.length || 0}</p>
                <TrendingUp className="h-5 w-5 text-emerald-600" />
              </div>
            </GlowCard>
            <GlowCard glowColor="amber">
              <p className="text-sm text-muted-foreground">Current Status</p>
              <div className="mt-3 flex items-end justify-between">
                <p className="text-2xl font-semibold capitalize">{internProfile?.status || "available"}</p>
                <AlertCircle className="h-5 w-5 text-amber-600" />
              </div>
            </GlowCard>
          </div>
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="space-y-4 lg:col-span-2">
              <GlowCard>
                <div className="mb-4 flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-cyan-600" />
                  <h2 className="font-semibold">AI Insights</h2>
                </div>
                {insights.length > 0 ? (
                  <div className="space-y-3">
                    {insights.map((insight, index) => (
                      <div key={`${insight.type}-${index}`} className="rounded-lg border border-cyan-100 bg-cyan-50/60 p-3">
                        <div className="flex items-start gap-2">
                          <Lightbulb className="mt-0.5 h-4 w-4 text-slate-500" />
                          <div>
                            <div className="flex items-center gap-2">
                              <p className="text-sm font-semibold capitalize">{insight.type}</p>
                              <Badge variant={insight.priority === "high" ? "destructive" : "secondary"}>
                                {insight.priority}
                              </Badge>
                            </div>
                            <p className="mt-1 text-sm text-slate-600">{insight.message}</p>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="py-8 text-sm text-muted-foreground">No insights available yet.</p>
                )}
              </GlowCard>
            </div>
            <div className="space-y-4">
              <SkillQuestionnairePanel />
              <AgentMemoryPanel />
            </div>
          </div>
        </>
      )}

      {!isLoading && isLead && (
        <>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
            <GlowCard glowColor="teal">
              <p className="text-sm text-muted-foreground">My Interns</p>
              <div className="mt-3 flex items-end justify-between">
                <p className="text-3xl font-semibold">{stats?.summary?.total_interns || 0}</p>
                <Users className="h-5 w-5 text-cyan-600" />
              </div>
            </GlowCard>
            <GlowCard glowColor="teal">
              <p className="text-sm text-muted-foreground">My Teams</p>
              <div className="mt-3 flex items-end justify-between">
                <p className="text-3xl font-semibold">{stats?.summary?.total_teams || 0}</p>
                <Users2 className="h-5 w-5 text-cyan-600" />
              </div>
            </GlowCard>
            <GlowCard glowColor="amber">
              <p className="text-sm text-muted-foreground">Pending Lead Approval</p>
              <div className="mt-3 flex items-end justify-between">
                <p className="text-3xl font-semibold">{stats?.summary?.pending_lead_approvals || 0}</p>
                <Clock3 className="h-5 w-5 text-amber-600" />
              </div>
            </GlowCard>
            <GlowCard glowColor="emerald">
              <p className="text-sm text-muted-foreground">Pending Intern Approval</p>
              <div className="mt-3 flex items-end justify-between">
                <p className="text-3xl font-semibold">{stats?.summary?.pending_intern_approvals || 0}</p>
                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
              </div>
            </GlowCard>
          </div>

          <AIWorkflowVisualizer data={workflow} />

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="space-y-4 lg:col-span-2">
              <GlowCard glowColor="emerald">
                <h2 className="mb-4 font-semibold">My Team Capacity</h2>
                <div className="space-y-4">
                  {(stats?.team_stats || []).map((team: any) => (
                    <div key={team.team_id}>
                      <div className="mb-1 flex items-center justify-between text-sm">
                        <span className="font-medium text-slate-800">{team.team_name}</span>
                        <span className="text-muted-foreground">
                          {team.current}/{team.max}
                        </span>
                      </div>
                      <Progress value={Math.min(team.utilization, 100)} className="h-2" />
                    </div>
                  ))}
                  {(stats?.team_stats || []).length === 0 && (
                    <p className="text-sm text-muted-foreground">No teams assigned yet.</p>
                  )}
                </div>
              </GlowCard>

              <GlowCard>
                <h2 className="mb-3 font-semibold">Pending Proposals</h2>
                {(leadProposals || []).filter((proposal: any) => proposal.status?.includes("pending")).length === 0 ? (
                  <p className="text-sm text-muted-foreground">No pending proposals.</p>
                ) : (
                  <div className="space-y-2">
                    {(leadProposals || [])
                      .filter((proposal: any) => proposal.status?.includes("pending"))
                      .slice(0, 8)
                      .map((proposal: any) => (
                        <div key={proposal.proposal_id} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                          <div className="flex items-center justify-between gap-3">
                            <div>
                              <p className="text-sm font-medium text-slate-900">{proposal.intern_name || "Intern"}</p>
                              <p className="text-xs text-slate-500">
                                Score {proposal.match_score ?? 0} | {proposal.match_reason || "Match rationale unavailable"}
                              </p>
                            </div>
                            <Badge variant="outline">{proposal.status}</Badge>
                          </div>
                        </div>
                      ))}
                  </div>
                )}
              </GlowCard>
            </div>

            <div className="space-y-4">
              <GlowCard>
                <div className="mb-3 flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-cyan-600" />
                  <h2 className="font-semibold">Lead Insights</h2>
                </div>
                {insights.length > 0 ? (
                  <div className="space-y-2">
                    {insights.map((insight, idx) => (
                      <div key={`${insight.type}-${idx}`} className="rounded-lg border border-cyan-100 bg-cyan-50/60 p-2 text-sm">
                        <p className="font-semibold capitalize text-slate-800">{insight.type}</p>
                        <p className="text-slate-600">{insight.message}</p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">No insights available.</p>
                )}
              </GlowCard>
              <AgentMemoryPanel />
            </div>
          </div>
        </>
      )}

      {!isLoading && isAdmin && (
        <>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
            <GlowCard glowColor="teal">
              <p className="text-sm text-muted-foreground">Total Interns</p>
              <div className="mt-3 flex items-end justify-between">
                <p className="text-3xl font-semibold">{adminSummary.total_interns || 0}</p>
                <Users className="h-5 w-5 text-cyan-600" />
              </div>
            </GlowCard>
            <GlowCard glowColor="teal">
              <p className="text-sm text-muted-foreground">Total Teams</p>
              <div className="mt-3 flex items-end justify-between">
                <p className="text-3xl font-semibold">{adminSummary.total_teams || 0}</p>
                <Users2 className="h-5 w-5 text-cyan-600" />
              </div>
            </GlowCard>
            <GlowCard glowColor="amber">
              <p className="text-sm text-muted-foreground">Pending Approvals</p>
              <div className="mt-3 flex items-end justify-between">
                <p className="text-3xl font-semibold">
                  {(adminSummary.pending_lead_approvals || 0) + (adminSummary.pending_intern_approvals || 0)}
                </p>
                <Clock3 className="h-5 w-5 text-amber-600" />
              </div>
            </GlowCard>
            <GlowCard glowColor="emerald">
              <p className="text-sm text-muted-foreground">Assignment Rate</p>
              <div className="mt-3 flex items-end justify-between">
                <p className="text-3xl font-semibold">{adminSummary.assignment_rate || 0}%</p>
                <TrendingUp className="h-5 w-5 text-emerald-600" />
              </div>
            </GlowCard>
          </div>

          <AIWorkflowVisualizer data={workflow} />

          <div className="grid gap-4 lg:grid-cols-3">
            <MetricBars title="Intern Status Breakdown" rows={internStatusRows} colorClass="bg-cyan-500" />
            <MetricBars title="Top Skills (Supply)" rows={topSkillRows} colorClass="bg-emerald-500" />
            <MetricBars title="Team Utilization (%)" rows={teamUtilRows} colorClass="bg-amber-500" />
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="space-y-4 lg:col-span-2">
              <GlowCard>
                <div className="mb-3 flex items-center gap-2">
                  <BarChart3 className="h-4 w-4 text-cyan-600" />
                  <h2 className="font-semibold">Recent Job Activity</h2>
                </div>
                {(recentJobs || []).length === 0 ? (
                  <p className="text-sm text-muted-foreground">No recent jobs available.</p>
                ) : (
                  <div className="space-y-2">
                    {(recentJobs || []).slice(0, 8).map((job: any) => {
                      const isExpanded = expandedJobId === job.job_id;
                      return (
                        <div key={job.job_id} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                          <button
                            onClick={() => setExpandedJobId(isExpanded ? null : job.job_id)}
                            className="flex w-full items-center justify-between gap-3 text-left"
                          >
                            <div>
                              <p className="text-sm font-semibold capitalize text-slate-900">
                                {String(job.type || "").replace("_", " ")}
                              </p>
                              <p className="text-xs text-slate-500">
                                {job.triggered_by === "scheduler" ? "scheduler" : "manual"} • {formatRelative(job.created_at)}
                              </p>
                            </div>
                            <Badge
                              variant={
                                job.status === "completed"
                                  ? "success"
                                  : job.status === "failed"
                                    ? "destructive"
                                    : "secondary"
                              }
                            >
                              {job.status}
                            </Badge>
                          </button>
                          {isExpanded && (
                            <div className="mt-3 space-y-2 border-t border-slate-200 pt-3 text-xs text-slate-700">
                              <p>
                                Created: {job.created_at ? new Date(job.created_at).toLocaleString() : "-"}
                              </p>
                              <p>
                                Completed: {job.completed_at ? new Date(job.completed_at).toLocaleString() : "-"}
                              </p>
                              <div className="rounded-md bg-white p-2 font-mono text-[11px]">
                                {JSON.stringify(job.result || {}, null, 2)}
                              </div>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </GlowCard>
            </div>
            <div className="space-y-4">
              <GlowCard>
                <div className="mb-3 flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-cyan-600" />
                  <h2 className="font-semibold">Admin Insights</h2>
                </div>
                {insights.length > 0 ? (
                  <div className="space-y-2">
                    {insights.map((insight, idx) => (
                      <div key={`${insight.type}-${idx}`} className="rounded-lg border border-cyan-100 bg-cyan-50/60 p-2 text-sm">
                        <p className="font-semibold capitalize text-slate-800">{insight.type}</p>
                        <p className="text-slate-600">{insight.message}</p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">No insights available.</p>
                )}
              </GlowCard>
              <AgentMemoryPanel />
            </div>
          </div>
        </>
      )}
    </div>
  );
}

