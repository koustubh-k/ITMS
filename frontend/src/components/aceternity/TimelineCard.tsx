import { motion } from "framer-motion";

const levelWidth: Record<string, string> = {
  beginner: "33%",
  intermediate: "66%",
  advanced: "100%",
};

const levelColor: Record<string, string> = {
  beginner: "bg-slate-400",
  intermediate: "bg-cyan-500",
  advanced: "bg-emerald-500",
};

type SkillHistory = {
  level: string;
  source: string;
};

type SkillTimelineProps = {
  skill: {
    skill_name: string;
    current_level: string;
    progressed: boolean;
    history: SkillHistory[];
  };
};

export function SkillTimeline({ skill }: SkillTimelineProps) {
  return (
    <motion.div
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      className="rounded-xl border border-border bg-card p-4"
    >
      <div className="mb-2 flex items-center justify-between">
        <div>
          <span className="font-medium text-foreground">{skill.skill_name}</span>
          {skill.progressed && (
            <span className="ml-2 text-xs font-medium text-emerald-600">Progressed</span>
          )}
        </div>
        <span
          className={`rounded-full px-2 py-0.5 text-xs font-medium ${
            skill.current_level === "advanced"
              ? "bg-emerald-100 text-emerald-700"
              : skill.current_level === "intermediate"
                ? "bg-cyan-100 text-cyan-700"
                : "bg-slate-100 text-slate-600"
          }`}
        >
          {skill.current_level}
        </span>
      </div>

      <div className="mb-3 h-2 overflow-hidden rounded-full bg-muted">
        <motion.div
          className={`h-full rounded-full ${levelColor[skill.current_level] ?? levelColor.beginner}`}
          initial={{ width: 0 }}
          animate={{ width: levelWidth[skill.current_level] ?? levelWidth.beginner }}
          transition={{ duration: 0.8, ease: "easeOut" }}
        />
      </div>

      {skill.history.length > 1 && (
        <div className="flex items-center gap-1 overflow-x-auto">
          {skill.history.map((history, index) => (
            <div key={`${history.source}-${index}`} className="flex flex-shrink-0 items-center gap-1">
              <div className="text-center">
                <div
                  className={`mx-auto h-2 w-2 rounded-full ${
                    history.source === "resume"
                      ? "bg-cyan-400"
                      : history.source === "ai-inferred"
                        ? "bg-amber-400"
                        : "bg-slate-400"
                  }`}
                />
                <p className="mt-0.5 w-16 truncate text-[10px] text-muted-foreground">
                  {history.level}
                </p>
              </div>
              {index < skill.history.length - 1 && <div className="h-px w-6 bg-border" />}
            </div>
          ))}
        </div>
      )}
    </motion.div>
  );
}
