import { useEffect } from "react";
import { CheckCircle2, Clock3, Search, Sparkles, ThumbsDown, UserPlus, Users } from "lucide-react";

import { GlowCard } from "@/components/aceternity/GlowCard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuthStore } from "@/store/authStore";
import { useMatchingStore } from "@/store/matchingStore";

const statusLabel: Record<string, string> = {
  pending_lead: "Needs Lead Review",
  pending_intern: "Waiting Intern Approval",
  accepted: "Accepted",
  lead_rejected: "Lead Rejected",
  intern_rejected: "Intern Rejected",
};

export default function MatchingPage() {
  const { user } = useAuthStore();
  const {
    teams,
    interns,
    selectedTeam,
    matchesByTeam,
    myProposals,
    myTeamSuggestions,
    isLoading,
    isMatching,
    error,
    loadInitial,
    selectTeam,
    approveMatch,
    rejectProposalByLead,
    autoApproveTop,
    approveProposalByIntern,
    rejectProposalByIntern,
    requestTeamMatch,
  } = useMatchingStore();

  useEffect(() => {
    if (!user?.role) return;
    loadInitial(user?.role);
  }, [loadInitial, user?.role]);

  if (user?.role === "intern") {
    return (
      <div className="space-y-6">
        <div className="rounded-2xl border border-cyan-100 bg-gradient-to-r from-cyan-50 via-white to-emerald-50 p-6">
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Team Matching</h1>
          <p className="mt-1 text-sm text-slate-600">
            Review AI-suggested teams and approve/reject team offers. Final assignment happens only on mutual approval.
          </p>
        </div>

        <GlowCard>
          <h2 className="mb-3 flex items-center gap-2 font-semibold">
            <Clock3 className="h-4 w-4 text-cyan-600" />
            Pending Team Offers
          </h2>
          <div className="space-y-3">
            {myProposals.filter((proposal) => proposal.status === "pending_intern").length === 0 ? (
              <p className="text-sm text-muted-foreground">No team offers waiting for your approval.</p>
            ) : (
              myProposals
                .filter((proposal) => proposal.status === "pending_intern")
                .map((proposal) => (
                  <div key={proposal.proposal_id} className="rounded-lg border border-slate-200 p-3">
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <p className="font-medium text-slate-900">{proposal.team_name}</p>
                        <p className="text-xs text-slate-500">
                          Match Score: <strong>{proposal.match_score}</strong> | {proposal.match_reason}
                        </p>
                      </div>
                      <Badge variant="outline">{statusLabel[proposal.status] || proposal.status}</Badge>
                    </div>
                    <div className="mt-3 flex gap-2">
                      <Button size="sm" onClick={() => approveProposalByIntern(proposal.proposal_id)}>
                        <CheckCircle2 className="mr-1 h-4 w-4" />
                        Accept
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => rejectProposalByIntern(proposal.proposal_id)}
                      >
                        <ThumbsDown className="mr-1 h-4 w-4" />
                        Reject
                      </Button>
                    </div>
                  </div>
                ))
            )}
          </div>
        </GlowCard>

        <GlowCard glowColor="emerald">
          <h2 className="mb-3 flex items-center gap-2 font-semibold">
            <Sparkles className="h-4 w-4 text-emerald-600" />
            Suggested Teams For You
          </h2>
          <div className="space-y-3">
            {myTeamSuggestions.length === 0 ? (
              <p className="text-sm text-muted-foreground">No team suggestions available right now.</p>
            ) : (
              myTeamSuggestions.map((team: any) => (
                <div key={team.team_id} className="rounded-lg border border-slate-200 p-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-medium text-slate-900">{team.team_name}</p>
                      <p className="text-xs text-slate-500">
                        Score: <strong>{team.match_score}</strong> | {team.match_reason}
                      </p>
                      <div className="mt-2 flex flex-wrap gap-1">
                        {(team.required_skills || []).slice(0, 4).map((skill: any, idx: number) => (
                          <Badge key={`${team.team_id}-${idx}`} variant="secondary">
                            {skill.name}
                          </Badge>
                        ))}
                      </div>
                    </div>
                    <div className="text-right">
                      {team.proposal_status ? (
                        <Badge variant="outline">{statusLabel[team.proposal_status] || team.proposal_status}</Badge>
                      ) : (
                        <Button size="sm" onClick={() => requestTeamMatch(team.team_id)}>
                          Request Team
                        </Button>
                      )}
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </GlowCard>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}
      </div>
    );
  }

  const selectedMatches = selectedTeam ? matchesByTeam[selectedTeam] || [] : [];

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-cyan-100 bg-gradient-to-r from-cyan-50 via-white to-emerald-50 p-6">
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">AI Matching</h1>
        <p className="mt-1 text-sm text-slate-600">
          Team leads can only view and approve their own teams. Final assignment is done after intern acceptance.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <GlowCard className="h-fit">
          <h2 className="mb-4 flex items-center gap-2 font-semibold">
            <Users className="h-4 w-4 text-cyan-600" />
            Teams
          </h2>
          <div className="space-y-2">
            {isLoading ? (
              <>
                <Skeleton className="h-20" />
                <Skeleton className="h-20" />
                <Skeleton className="h-20" />
              </>
            ) : (
              <>
                {teams.map((team) => (
                  <button
                    key={team.id}
                    onClick={() => selectTeam(team.id)}
                    className={`w-full rounded-lg border p-3 text-left transition-colors ${
                      selectedTeam === team.id
                        ? "border-cyan-300 bg-cyan-50"
                        : "border-border hover:border-cyan-200"
                    }`}
                  >
                    <p className="font-medium text-slate-900">{team.name}</p>
                    <p className="mt-1 text-xs text-muted-foreground">
                      Capacity {team.current_capacity}/{team.max_capacity}
                    </p>
                    <div className="mt-2 flex flex-wrap gap-1">
                      {(team.required_skills || []).slice(0, 3).map((skill: any, index: number) => (
                        <Badge key={`${team.id}-${index}`} variant="outline">
                          {skill.name}
                        </Badge>
                      ))}
                    </div>
                  </button>
                ))}
                {teams.length === 0 && (
                  <p className="py-6 text-center text-sm text-muted-foreground">No teams available.</p>
                )}
              </>
            )}
          </div>
        </GlowCard>

        <GlowCard className="lg:col-span-2" glowColor="teal">
          <div className="mb-4 flex items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 font-semibold">
              <Sparkles className="h-4 w-4 text-cyan-600" />
              Match Proposals
            </h2>
            {selectedTeam && (
              <Button size="sm" variant="outline" onClick={() => autoApproveTop(selectedTeam, 5)} disabled={isMatching}>
                Auto-Approve Top 5
              </Button>
            )}
          </div>

          {!selectedTeam ? (
            <div className="py-12 text-center text-muted-foreground">
              <Search className="mx-auto mb-3 h-8 w-8 opacity-60" />
              Select a team to see match proposals.
            </div>
          ) : isMatching ? (
            <div className="flex items-center justify-center py-12 text-muted-foreground">
              <div className="h-5 w-5 animate-spin rounded-full border-2 border-cyan-600 border-t-transparent" />
              <span className="ml-2 text-sm">Refreshing proposals...</span>
            </div>
          ) : selectedMatches.length > 0 ? (
            <div className="space-y-3">
              {selectedMatches.map((match: any) => (
                <div key={match.proposal_id || match.intern_id} className="rounded-lg border border-border p-4">
                  <div className="flex items-start justify-between gap-4">
                    <div className="min-w-0">
                      <p className="font-medium text-slate-900">{match.intern_name}</p>
                      <p className="text-xs text-muted-foreground">{match.intern_email}</p>
                      <p className="mt-1 text-xs text-slate-500">
                        Score: <strong>{match.match_score ?? match.score ?? 0}</strong> |{" "}
                        {match.match_reason || match.reason}
                      </p>
                      <div className="mt-2 flex flex-wrap gap-1">
                        {(match.skills || []).map((skill: any, index: number) => (
                          <Badge key={`${match.intern_id}-${index}`} variant="secondary">
                            {skill.name}
                          </Badge>
                        ))}
                      </div>
                    </div>

                    <div className="flex flex-col items-end gap-2">
                      <Badge variant="outline">{statusLabel[match.status] || "Suggested"}</Badge>
                      {(match.status === "pending_lead" ||
                        match.status === "pending_intern" ||
                        !match.status) && (
                        <div className="flex gap-2">
                          <Button
                            size="sm"
                            onClick={() => approveMatch(selectedTeam, match.intern_id)}
                            disabled={isMatching}
                          >
                            <UserPlus className="mr-1 h-4 w-4" />
                            Approve
                          </Button>
                          {match.proposal_id && (
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => rejectProposalByLead(selectedTeam, match.proposal_id)}
                              disabled={isMatching}
                            >
                              Reject
                            </Button>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="py-12 text-center text-sm text-muted-foreground">
              No recommendations found for this team.
            </p>
          )}
        </GlowCard>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <GlowCard glowColor="emerald">
        <h2 className="mb-4 font-semibold">Available Interns</h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          {(() => {
            const scoreByIntern: Record<string, number> = {};
            (selectedMatches || []).forEach((match: any) => {
              if (match?.intern_id) {
                scoreByIntern[match.intern_id] = Number(match.match_score ?? match.score ?? 0);
              }
            });
            return interns
              .filter((intern) => intern.status === "available")
              .map((intern) => (
                <div key={intern.id} className="rounded-lg border border-border p-3">
                  <p className="text-sm font-medium text-slate-900">
                    {intern.full_name || `Intern ${String(intern.id).slice(0, 8)}`}
                  </p>
                  {intern.email && <p className="text-xs text-slate-500">{intern.email}</p>}
                  {scoreByIntern[intern.id] !== undefined && (
                    <p className="mt-1 text-xs text-cyan-700">
                      Match Score (selected team): <strong>{scoreByIntern[intern.id]}</strong>
                    </p>
                  )}
                  <div className="mt-2 flex flex-wrap gap-1">
                    {(intern.skills || []).length > 0 ? (
                      intern.skills.map((skill: any, index: number) => (
                        <Badge key={`${intern.id}-${index}`} variant="outline">
                          {skill.name}
                        </Badge>
                      ))
                    ) : (
                      <span className="text-xs text-muted-foreground">No skills listed</span>
                    )}
                  </div>
                </div>
              ));
          })()}
        </div>
        {interns.filter((intern) => intern.status === "available").length === 0 && (
          <p className="pt-4 text-center text-sm text-muted-foreground">No available interns right now.</p>
        )}
      </GlowCard>
    </div>
  );
}
