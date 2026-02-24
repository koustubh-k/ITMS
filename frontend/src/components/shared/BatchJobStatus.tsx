import { Badge } from "@/components/ui/badge";

type BatchJobStatusProps = {
  status: string;
};

export function BatchJobStatus({ status }: BatchJobStatusProps) {
  if (status === "completed") return <Badge variant="success">completed</Badge>;
  if (status === "running") return <Badge variant="secondary">running</Badge>;
  if (status === "failed") return <Badge variant="destructive">failed</Badge>;
  return <Badge variant="outline">{status}</Badge>;
}
