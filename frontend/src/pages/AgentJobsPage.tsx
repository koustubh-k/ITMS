import { useEffect, useMemo, useState } from "react";
import { Bot, ChevronDown, ChevronUp, Clock3, Play, RefreshCw, Search, Zap } from "lucide-react";

import { agentJobsApi, analyticsApi } from "@/lib/api";
import { GlowCard } from "@/components/aceternity/GlowCard";
import { AIWorkflowVisualizer } from "@/components/shared/AIWorkflowVisualizer";
import { BatchJobStatus } from "@/components/shared/BatchJobStatus";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useAgentJobsStore } from "@/store/agentJobsStore";

function formatRelative(date: string | Date) {
  const timestamp = new Date(date).getTime();
  if (Number.isNaN(timestamp)) return "-";
  const diffMs = Date.now() - timestamp;
  const diffMins = Math.floor(diffMs / 60000);
  if (diffMins < 1) return "just now";
  if (diffMins < 60) return `${diffMins} min ago`;
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours} hr ago`;
  const diffDays = Math.floor(diffHours / 24);
  return `${diffDays} day${diffDays > 1 ? "s" : ""} ago`;
}

function describeJobResult(job: any): string {
  if (!job?.result) return "Job started. Waiting for result.";
  if (job.type === "batch_match") {
    return `Processed ${job.result.processed ?? 0}, matched ${job.result.matched ?? 0}, unmatched ${job.result.no_match ?? job.result.noMatch ?? 0}, errors ${job.result.errors ?? 0}.`;
  }
  if (job.type === "skill_scan") {
    return `Scanned ${job.result.teams_scanned ?? job.result.teamsScanned ?? 0} teams, gaps in ${job.result.teams_with_gaps ?? job.result.teamsWithGaps ?? 0}.`;
  }
  if (job.result.message) return String(job.result.message);
  if (job.result.error) return `Failed: ${job.result.error}`;
  return "Completed.";
}

function JobCountBars({ jobs }: { jobs: any[] }) {
  const counts = useMemo(() => {
    const output = { completed: 0, running: 0, failed: 0 };
    for (const job of jobs) {
      if (job.status === "completed") output.completed += 1;
      else if (job.status === "running") output.running += 1;
      else if (job.status === "failed") output.failed += 1;
    }
    return output;
  }, [jobs]);
  const max = Math.max(counts.completed, counts.running, counts.failed, 1);
  const rows = [
    { label: "Completed", value: counts.completed, color: "bg-emerald-500" },
    { label: "Running", value: counts.running, color: "bg-cyan-500" },
    { label: "Failed", value: counts.failed, color: "bg-red-500" },
  ];

  return (
    <GlowCard>
      <h3 className="mb-3 text-sm font-semibold text-slate-900">Recent Job Status Mix</h3>
      <div className="space-y-2">
        {rows.map((row) => (
          <div key={row.label}>
            <div className="mb-1 flex items-center justify-between text-xs text-slate-600">
              <span>{row.label}</span>
              <span className="font-semibold text-slate-900">{row.value}</span>
            </div>
            <div className="h-2 rounded-full bg-slate-100">
              <div
                className={`h-2 rounded-full ${row.color}`}
                style={{ width: `${Math.max((row.value / max) * 100, 4)}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </GlowCard>
  );
}

export default function AgentJobsPage() {
  const { jobs, isLoading, runningAction, error, loadJobs, triggerBatchMatch, triggerSkillScan } =
    useAgentJobsStore();
  const [workflow, setWorkflow] = useState<any>(null);
  const [expandedJobId, setExpandedJobId] = useState<string | null>(null);
  const [jobDetails, setJobDetails] = useState<Record<string, any>>({});
  const [loadingJobId, setLoadingJobId] = useState<string | null>(null);

  const onToggleDetails = async (jobId: string) => {
    const willExpand = expandedJobId !== jobId;
    setExpandedJobId(willExpand ? jobId : null);
    if (!willExpand || jobDetails[jobId]) return;
    try {
      setLoadingJobId(jobId);
      const response = await agentJobsApi.getById(jobId);
      setJobDetails((state) => ({ ...state, [jobId]: response.data }));
    } finally {
      setLoadingJobId(null);
    }
  };

  useEffect(() => {
    loadJobs();
    analyticsApi
      .getWorkflow()
      .then((response) => setWorkflow(response.data))
      .catch(() => setWorkflow(null));
    const timer = setInterval(() => loadJobs(), 5000);
    return () => clearInterval(timer);
  }, [loadJobs]);

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between rounded-2xl border border-cyan-100 bg-gradient-to-r from-cyan-50 via-white to-emerald-50 p-6">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight text-slate-900">
            <Bot className="h-6 w-6 text-cyan-600" />
            Agent Control Center
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Trigger autonomous jobs and inspect exact execution details for each run.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={() => loadJobs()}>
          <RefreshCw className="mr-1 h-4 w-4" />
          Refresh
        </Button>
      </div>

      <AIWorkflowVisualizer data={workflow} />
      <JobCountBars jobs={jobs || []} />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <GlowCard glowColor="teal">
          <div className="mb-3 flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-cyan-100">
              <Zap size={18} className="text-cyan-700" />
            </div>
            <div>
              <h3 className="font-semibold text-slate-900">Batch AI Matching</h3>
              <p className="text-xs text-muted-foreground">
                Finds unplaced verified interns and creates ranked match proposals.
              </p>
            </div>
          </div>
          <Button onClick={triggerBatchMatch} disabled={runningAction === "batch"} className="w-full">
            <Play size={16} className="mr-2" />
            {runningAction === "batch" ? "Starting..." : "Run Batch Match"}
          </Button>
        </GlowCard>

        <GlowCard glowColor="amber">
          <div className="mb-3 flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-amber-100">
              <Search size={18} className="text-amber-700" />
            </div>
            <div>
              <h3 className="font-semibold text-slate-900">Skill Gap Scan</h3>
              <p className="text-xs text-muted-foreground">
                Detects missing required skills by team and alerts team leads.
              </p>
            </div>
          </div>
          <Button
            onClick={triggerSkillScan}
            disabled={runningAction === "scan"}
            className="w-full bg-amber-500 hover:bg-amber-600"
          >
            <Play size={16} className="mr-2" />
            {runningAction === "scan" ? "Starting..." : "Run Skill Scan"}
          </Button>
        </GlowCard>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
      )}

      <GlowCard>
        <p className="mb-2 flex items-center gap-2 text-sm font-semibold text-slate-900">
          <Clock3 className="h-4 w-4 text-cyan-600" />
          Scheduled Jobs
        </p>
        <div className="space-y-1 text-xs text-slate-600">
          <p>Monday 8:00 AM - Batch match unplaced interns</p>
          <p>Wednesday 9:00 AM - Team skill gap scan</p>
          <p>Sunday 2:00 AM - Skill growth inference</p>
          <p>Daily 7:00 AM - Platform alert scan</p>
          <p>Friday 5:00 PM - Weekly digest for admins</p>
        </div>
      </GlowCard>

      <div>
        <h2 className="mb-3 text-lg font-semibold text-slate-900">Recent Job Activity</h2>
        <div className="space-y-3">
          {isLoading ? (
            <>
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
            </>
          ) : jobs.length === 0 ? (
            <p className="rounded-xl border border-border bg-card p-6 text-sm text-muted-foreground">
              No jobs yet. Trigger a job above.
            </p>
          ) : (
            jobs.map((job: any) => {
              const expanded = expandedJobId === job.job_id;
              const detail = jobDetails[job.job_id];
              return (
                <div key={job.job_id} className="rounded-xl border border-border bg-card p-4">
                  <button
                    onClick={() => onToggleDetails(job.job_id)}
                    className="flex w-full items-center justify-between gap-4 text-left"
                  >
                    <div className="flex items-center gap-3">
                      <BatchJobStatus status={job.status} />
                      <p className="text-sm font-medium capitalize">{String(job.type || "").replace("_", " ")}</p>
                      <Badge variant="outline">{job.triggered_by === "scheduler" ? "scheduler" : "manual"}</Badge>
                    </div>
                    <div className="flex items-center gap-2 text-xs text-muted-foreground">
                      <span>{job.created_at ? formatRelative(job.created_at) : "-"}</span>
                      {expanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                    </div>
                  </button>

                  <div className="mt-2 rounded-lg bg-muted p-2 text-xs text-slate-700">{describeJobResult(job)}</div>

                  {expanded && (
                    <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                      {loadingJobId === job.job_id ? (
                        <div className="space-y-2">
                          <Skeleton className="h-4" />
                          <Skeleton className="h-20" />
                        </div>
                      ) : (
                        <>
                          <p>
                            Created:{" "}
                            {detail?.created_at ? new Date(detail.created_at).toLocaleString() : new Date(job.created_at).toLocaleString()}
                          </p>
                          <p>
                            Completed:{" "}
                            {detail?.completed_at
                              ? new Date(detail.completed_at).toLocaleString()
                              : job.completed_at
                                ? new Date(job.completed_at).toLocaleString()
                                : "-"}
                          </p>
                          <div className="mt-2 rounded bg-white p-2 font-mono text-[11px]">
                            {JSON.stringify(detail?.result || job.result || {}, null, 2)}
                          </div>
                        </>
                      )}
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}

