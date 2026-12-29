"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import AiEvaluationCard, { type AiEvaluationResult } from "@/components/lesson-player/common/ai-evaluation-card";
import { getMySpeakingSubmission, retrySpeakingEvaluation } from "@/features/lessons/services/speaking-submission-service";
import { getMyWritingSubmission, retryWritingEvaluation } from "@/features/lessons/services/writing-submission-service";
import type { B1TaskState } from "@/features/b1-book/types";

export interface OwnSubmission {
  status: string;
  score: number | null;
  ai_score?: number | null;
  ai_evaluation?: AiEvaluationResult | null;
  teacher_reviewed?: boolean;
  attempt_count?: number;
  feedback?: string | null;
  answer_text?: string;
}

export const submissionKey = (task: B1TaskState | undefined) => [task?.kind === "writing" ? "writing-submission" : "speaking-submission", task?.id];

/** The caller's hand-in of a task, polled while the background evaluation runs. */
export function useOwnSubmission(task: B1TaskState | undefined) {
  return useQuery<OwnSubmission | null>({
    queryKey: submissionKey(task),
    queryFn: () => (task!.kind === "writing" ? getMyWritingSubmission(task!.id) : getMySpeakingSubmission(task!.id)),
    enabled: Boolean(task?.submitted),
    refetchInterval: (query) => (["SUBMITTED", "EVALUATING"].includes(query.state.data?.status ?? "") ? 3000 : false),
  });
}

/** Score and error analysis of a handed-in task that the AI checks. */
export default function AiResult({ task }: { task: B1TaskState }) {
  const queryClient = useQueryClient();
  const [retrying, setRetrying] = useState(false);
  const writing = task.kind === "writing";
  const key = submissionKey(task);
  const { data } = useOwnSubmission(task);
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
