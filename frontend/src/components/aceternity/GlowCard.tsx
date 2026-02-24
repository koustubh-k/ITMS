import { motion } from "framer-motion";

import { cn } from "@/lib/utils";

export function GlowCard({
  children,
  className,
  glowColor = "teal",
}: {
  children: React.ReactNode;
  className?: string;
  glowColor?: "teal" | "emerald" | "amber" | "red";
}) {
  const glow = {
    teal: "hover:shadow-teal-100",
    emerald: "hover:shadow-emerald-100",
    amber: "hover:shadow-amber-100",
    red: "hover:shadow-red-100",
  }[glowColor];

  return (
    <motion.div
      whileHover={{ y: -2 }}
      className={cn(
        "rounded-xl border border-border bg-card p-5 shadow-sm transition-all duration-200 hover:shadow-lg",
        glow,
        className,
      )}
    >
      {children}
    </motion.div>
  );
}
