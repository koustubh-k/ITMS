import { useMemo, useState } from "react";
import { BrainCircuit, Send, Sparkles } from "lucide-react";

import { internsApi } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

type Question = {
  question: string;
  answer: string;
};

export function SkillQuestionnairePanel() {
  const [skill, setSkill] = useState("");
  const [questionnaireId, setQuestionnaireId] = useState<string | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [assessment, setAssessment] = useState<any>(null);

  const canSubmitAnswers = useMemo(
    () => questions.length > 0 && questions.every((q) => q.answer.trim().length > 0),
    [questions],
  );

  const generate = async () => {
    if (!skill.trim()) return;
    setLoading(true);
    setError(null);
    setAssessment(null);
    try {
      const response = await internsApi.generateQuestionnaire(skill.trim());
      const payload = response.data;
      setQuestionnaireId(payload.questionnaire_id);
      setQuestions((payload.questions || []).map((question: string) => ({ question, answer: "" })));
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to generate questionnaire");
    } finally {
      setLoading(false);
    }
  };

  const submit = async () => {
    if (!questionnaireId || !canSubmitAnswers) return;
    setSubmitting(true);
    setError(null);
    try {
      const response = await internsApi.submitQuestionnaire({
        questionnaire_id: questionnaireId,
        answers: questions,
      });
      setAssessment(response.data.assessment);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to submit answers");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <div className="mb-3 flex items-center gap-2">
        <BrainCircuit className="h-4 w-4 text-cyan-600" />
        <h3 className="text-sm font-semibold text-slate-900">AI Skill Questionnaire</h3>
      </div>
      <p className="mb-3 text-xs text-slate-600">
        Enter a skill, answer 3-5 dynamic questions, and get AI-estimated proficiency.
      </p>

      <div className="flex gap-2">
        <Input
          value={skill}
          onChange={(event) => setSkill(event.target.value)}
          placeholder="e.g. FastAPI, React, Docker"
        />
        <Button onClick={generate} disabled={loading || !skill.trim()}>
          <Sparkles className="mr-1 h-4 w-4" />
          {loading ? "Generating..." : "Generate"}
        </Button>
      </div>

      {questions.length > 0 && (
        <div className="mt-4 space-y-3">
          {questions.map((item, index) => (
            <div key={`${item.question}-${index}`} className="rounded-lg border border-slate-200 p-3">
              <p className="text-sm font-medium text-slate-800">
                {index + 1}. {item.question}
              </p>
              <textarea
                className="mt-2 min-h-20 w-full rounded-md border border-slate-300 p-2 text-sm outline-none focus:border-cyan-500"
                value={item.answer}
                onChange={(event) =>
                  setQuestions((prev) =>
                    prev.map((question, i) =>
                      i === index ? { ...question, answer: event.target.value } : question,
                    ),
                  )
                }
                placeholder="Write your practical experience and approach..."
              />
            </div>
          ))}
          <Button onClick={submit} disabled={submitting || !canSubmitAnswers}>
            <Send className="mr-1 h-4 w-4" />
            {submitting ? "Submitting..." : "Submit Answers"}
          </Button>
        </div>
      )}

      {assessment && (
        <div className="mt-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm">
          <p className="font-semibold text-emerald-800">
            Estimated Level: {assessment.level} ({Math.round((assessment.confidence || 0) * 100)}% confidence)
          </p>
          {assessment.summary && <p className="mt-1 text-emerald-700">{assessment.summary}</p>}
        </div>
      )}

      {error && <p className="mt-3 text-xs text-red-600">{error}</p>}
    </div>
  );
}
