"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import AiEvaluationCard, { type AiEvaluationResult } from "@/components/lesson-player/common/ai-evaluation-card";
import { getMySpeakingSubmission, retrySpeakingEvaluation } from "@/features/lessons/services/speaking-submission-service";
import { getMyWritingSubmission, retryWritingEvaluation } from "@/features/lessons/services/writing-submission-service";
import type { B1TaskState } from "@/features/b1-book/types";

/** Score and error analysis of a handed-in task that the AI checks: polled until the background evaluation has finished. */
export default function AiResult({ task }: { task: B1TaskState }) {
  const queryClient = useQueryClient();
  const [retrying, setRetrying] = useState(false);
  const writing = task.kind === "writing";
  const key = [writing ? "writing-submission" : "speaking-submission", task.id];
  const { data } = useQuery<{ status: string; score: number | null; ai_score?: number | null; ai_evaluation?: AiEvaluationResult | null; teacher_reviewed?: boolean } | null>({
    queryKey: key,
    queryFn: () => (writing ? getMyWritingSubmission(task.id) : getMySpeakingSubmission(task.id)),
    refetchInterval: (query) => (["SUBMITTED", "EVALUATING"].includes(query.state.data?.status ?? "") ? 3000 : false),
  });
  async function retry() {
    setRetrying(true);
    try {
      await (writing ? retryWritingEvaluation(task.id) : retrySpeakingEvaluation(task.id));
    } finally {
      await queryClient.invalidateQueries({ queryKey: key });
      setRetrying(false);
    }
  }
  if (!data) return null;
  return <AiEvaluationCard status={data.status} score={data.score} aiScore={data.ai_score ?? null} evaluation={data.ai_evaluation ?? null}
                           onRetry={() => void retry()} retrying={retrying} showTranscript={!writing} teacherReviewed={data.teacher_reviewed} />;
}
