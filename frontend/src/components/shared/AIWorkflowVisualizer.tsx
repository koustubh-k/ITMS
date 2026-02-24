import { CheckCircle2, Clock3, FileText, GitPullRequest, UserCheck, Users } from "lucide-react";

type Props = {
  data?: {
    resume_parsed_30d?: number;
    pending_lead_approvals?: number;
    pending_intern_approvals?: number;
    accepted_matches_30d?: number;
    active_memberships?: number;
  } | null;
};

export function AIWorkflowVisualizer({ data }: Props) {
  const steps = [
    {
      id: "resume",
      label: "Resume Parsed",
      value: data?.resume_parsed_30d ?? 0,
      icon: FileText,
      hint: "Resume + profile data enters matching engine",
    },
    {
      id: "lead",
      label: "Lead Review Pending",
      value: data?.pending_lead_approvals ?? 0,
      icon: GitPullRequest,
      hint: "Team leads review fit and shortlist",
    },
    {
      id: "intern",
      label: "Intern Approval Pending",
      value: data?.pending_intern_approvals ?? 0,
      icon: Clock3,
      hint: "Intern confirms or rejects team offer",
    },
    {
      id: "accepted",
      label: "Mutual Accepts (30d)",
      value: data?.accepted_matches_30d ?? 0,
      icon: UserCheck,
      hint: "Two-way approval finalizes assignment",
    },
    {
      id: "active",
      label: "Active Memberships",
      value: data?.active_memberships ?? 0,
      icon: Users,
      hint: "Current live team placements",
    },
  ];

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <div className="mb-3 flex items-center gap-2">
        <CheckCircle2 className="h-4 w-4 text-cyan-600" />
        <h3 className="text-sm font-semibold text-slate-900">AI Matching Workflow</h3>
      </div>
      <div className="grid grid-cols-1 gap-2 md:grid-cols-5">
        {steps.map((step, idx) => (
          <div key={step.id} className="relative rounded-lg border border-slate-200 bg-slate-50 p-3">
            <div className="mb-2 flex items-center justify-between">
              <step.icon className="h-4 w-4 text-slate-600" />
              <span className="text-lg font-semibold text-slate-900">{step.value}</span>
            </div>
            <p className="text-xs font-medium text-slate-700">{step.label}</p>
            <p className="mt-1 text-[11px] text-slate-500">{step.hint}</p>
            {idx < steps.length - 1 && (
              <span className="absolute -right-2 top-1/2 hidden h-0.5 w-4 -translate-y-1/2 bg-slate-300 md:block" />
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
