import { useEffect, useState } from "react";
import { TrendingUp } from "lucide-react";

import { SkillTimeline } from "@/components/aceternity/TimelineCard";
import { GlowCard } from "@/components/aceternity/GlowCard";
import { Skeleton } from "@/components/ui/skeleton";
import { skillsApi } from "@/lib/api";

export default function SkillProgressPage() {
  const [data, setData] = useState<{ skills: any[]; total_skills: number } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const response = await skillsApi.progression();
        setData(response.data);
        setError(null);
      } catch (error) {
        setData({ skills: [], total_skills: 0 });
        setError("Unable to load skill progression right now.");
      } finally {
        setIsLoading(false);
      }
    };
    load();
  }, []);

  const progressed = data?.skills.filter((skill: any) => skill.progressed) || [];

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-cyan-100 bg-gradient-to-r from-cyan-50 via-white to-emerald-50 p-6">
        <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight text-slate-900">
          <TrendingUp className="h-6 w-6 text-cyan-600" />
          Skill Progression
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Track growth from manual updates, resume parsing, and AI inference.
        </p>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-24 rounded-xl" />
          <Skeleton className="h-24 rounded-xl" />
          <Skeleton className="h-24 rounded-xl" />
        </div>
      ) : (
        <>
          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {progressed.length > 0 && (
            <GlowCard glowColor="emerald">
              <p className="text-sm font-semibold text-emerald-800">
                You progressed in {progressed.length} skill(s):{" "}
                {progressed.map((item: any) => item.skill_name).join(", ")}
              </p>
            </GlowCard>
          )}

          <div className="grid gap-3">
            {(data?.skills || []).map((skill: any) => (
              <SkillTimeline key={skill.skill_name} skill={skill} />
            ))}
          </div>

          {(data?.skills || []).length === 0 && (
            <p className="rounded-xl border border-border bg-card py-10 text-center text-sm text-muted-foreground">
              No skill history yet. Update your profile or upload your resume.
            </p>
          )}
        </>
      )}
    </div>
  );
}
