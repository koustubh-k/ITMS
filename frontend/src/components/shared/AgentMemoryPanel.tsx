import { useEffect, useState } from "react";
import { Brain, Trash2 } from "lucide-react";

import api from "@/lib/api";

export function AgentMemoryPanel() {
  const [memory, setMemory] = useState<Record<string, string>>({});
  const entries = Object.entries(memory);

  const loadMemory = async () => {
    try {
      const response = await api.get("/api/v1/agent/memory");
      setMemory(response.data.memory || {});
    } catch (error) {
      setMemory({});
    }
  };

  const removeMemory = async (key: string) => {
    try {
      await api.delete(`/api/v1/agent/memory/${key}`);
      setMemory((state) => {
        const next = { ...state };
        delete next[key];
        return next;
      });
    } catch (error) {
      // Best-effort only.
    }
  };

  useEffect(() => {
    loadMemory();
  }, []);

  if (!entries.length) return null;

  return (
    <div className="rounded-xl border border-border bg-card p-4">
      <div className="mb-3 flex items-center gap-2">
        <Brain size={16} className="text-cyan-600" />
        <span className="text-sm font-semibold text-foreground">AI Remembers About You</span>
      </div>
      <div className="space-y-2">
        {entries.map(([key, value]) => (
          <div key={key} className="flex items-center justify-between text-sm">
            <div>
              <span className="text-xs text-muted-foreground capitalize">{key.replace(/_/g, " ")}: </span>
              <span className="text-foreground">{String(value)}</span>
            </div>
            <button onClick={() => removeMemory(key)} className="ml-2 text-muted-foreground hover:text-red-500">
              <Trash2 size={12} />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
