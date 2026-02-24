import { useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { CheckCircle, FileText, Loader2, Sparkles, Upload } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { resumeApi } from "@/lib/api";

export default function ResumeUploadPage() {
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [isDragActive, setIsDragActive] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const uploadFile = async (file: File) => {
    setError(null);

    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Please upload a PDF file");
      return;
    }

    const form = new FormData();
    form.append("file", file);

    setUploading(true);
    setProgress(20);
    try {
      setProgress(55);
      const response = await resumeApi.upload(form);
      setProgress(100);
      setResult(response.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const onInputChange = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) await uploadFile(file);
  };

  const levelColor: Record<string, string> = {
    advanced: "bg-emerald-100 text-emerald-800",
    intermediate: "bg-cyan-100 text-cyan-800",
    beginner: "bg-slate-100 text-slate-700",
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="rounded-2xl border border-cyan-100 bg-gradient-to-r from-cyan-50 via-white to-emerald-50 p-6">
        <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight text-slate-900">
          <FileText className="h-6 w-6 text-cyan-600" />
          Resume Parser
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Upload your resume PDF and auto-sync structured skills to your profile.
        </p>
      </div>

      {!result && (
        <div
          onClick={() => {
            if (!uploading) inputRef.current?.click();
          }}
          onDragOver={(event) => {
            event.preventDefault();
            setIsDragActive(true);
          }}
          onDragLeave={(event) => {
            event.preventDefault();
            setIsDragActive(false);
          }}
          onDrop={(event) => {
            event.preventDefault();
            setIsDragActive(false);
            const file = event.dataTransfer.files?.[0];
            if (file) void uploadFile(file);
          }}
          className={`cursor-pointer rounded-2xl border-2 border-dashed p-12 text-center transition-colors ${
            isDragActive
              ? "border-cyan-400 bg-cyan-50"
              : "border-slate-300 hover:border-cyan-300 hover:bg-slate-50"
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept="application/pdf,.pdf"
            onChange={onInputChange}
            className="hidden"
          />
          {uploading ? (
            <div className="space-y-4">
              <Loader2 className="mx-auto h-10 w-10 animate-spin text-cyan-600" />
              <p className="font-medium text-slate-700">Parsing with AI...</p>
              <Progress value={progress} className="mx-auto w-52" />
            </div>
          ) : (
            <div className="space-y-3">
              <Upload className="mx-auto h-10 w-10 text-slate-400" />
              <p className="font-medium text-slate-700">
                {isDragActive ? "Drop your resume here" : "Drag and drop your resume PDF"}
              </p>
              <p className="text-sm text-slate-400">or click to browse (max 5MB)</p>
              <div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={(event) => {
                    event.stopPropagation();
                    inputRef.current?.click();
                  }}
                >
                  Choose File
                </Button>
              </div>
            </div>
          )}
        </div>
      )}

      {error && <p className="text-sm text-red-600">{error}</p>}

      <AnimatePresence>
        {result && (
          <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
            {result.parsed?.summary && (
              <div className="rounded-xl border border-cyan-100 bg-cyan-50 p-4">
                <div className="mb-2 flex items-center gap-2 text-sm font-semibold text-cyan-800">
                  <Sparkles size={16} />
                  AI Summary
                </div>
                <p className="text-sm text-cyan-900">{result.parsed.summary}</p>
              </div>
            )}

            <div className="flex items-center gap-3">
              <span className="text-sm text-muted-foreground">Parse confidence</span>
              <Progress value={(result.parsed?.confidence || 0) * 100} className="h-2 w-36" />
              <span className="text-sm font-medium">
                {Math.round((result.parsed?.confidence || 0) * 100)}%
              </span>
            </div>

            <div className="rounded-xl border border-border bg-card p-5">
              <h3 className="mb-3 font-semibold text-slate-900">
                Extracted Skills ({result.parsed?.skills?.length || 0})
              </h3>
              <div className="flex flex-wrap gap-2">
                {(result.parsed?.skills || []).map((skill: any) => (
                  <span
                    key={`${skill.name}-${skill.level}`}
                    className={`rounded-full px-3 py-1 text-xs font-medium ${
                      levelColor[skill.level] || levelColor.beginner
                    }`}
                  >
                    {skill.name} - {skill.level}
                  </span>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4">
              <CheckCircle className="h-5 w-5 flex-shrink-0 text-emerald-600" />
              <div className="text-sm text-emerald-800">
                <strong>{result.merge_result?.added_skills || 0} new skill(s)</strong> were added.
                {(result.merge_result?.fields_updated || []).length > 0 && (
                  <span> Updated: {result.merge_result.fields_updated.join(", ")}.</span>
                )}
                {typeof result.scores_recalculated === "number" && (
                  <span> Recalculated {result.scores_recalculated} pending match score(s).</span>
                )}
              </div>
            </div>

            <Button variant="outline" onClick={() => setResult(null)}>
              Upload Another
            </Button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
