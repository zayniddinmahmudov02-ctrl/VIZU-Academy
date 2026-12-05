"use client";

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { evaluateSpeaking, getExamAttempt, getExamAttempts, getExamOverview } from "./service";
import type { AttemptFilters, SpeakingEvaluationBody } from "./types";

export const EXAMS_KEY = ["teacher-exams"] as const;

/** Every exam type of the viewer's scope with its counts (the server decides the scope). */
export function useExamOverview() {
  return useQuery({ queryKey: [...EXAMS_KEY, "overview"], queryFn: getExamOverview, staleTime: 30_000 });
}

/** One page of attempts of one exam type; the previous page stays on screen while the next one loads. */
export function useExamAttempts(filters: AttemptFilters) {
  return useQuery({ queryKey: [...EXAMS_KEY, "attempts", filters], queryFn: () => getExamAttempts(filters), placeholderData: keepPreviousData });
}

/** The profile of one attempt; an attempt outside the viewer's scope is a 404 and is not retried. */
export function useExamAttempt(attemptId: string) {
  return useQuery({
    queryKey: [...EXAMS_KEY, "attempt", attemptId],
    queryFn: () => getExamAttempt(attemptId),
    retry: (count, error) => (error as { response?: { status?: number } })?.response?.status !== 404 && count < 2,
  });
}

/** Saves the Sprechen evaluation; the answer carries the refreshed profile, the counts and the lists are refetched. */
export function useEvaluateSpeaking(attemptId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: SpeakingEvaluationBody) => evaluateSpeaking(attemptId, body),
    onSuccess: (data) => {
      queryClient.setQueryData([...EXAMS_KEY, "attempt", attemptId], data.attempt);
      queryClient.invalidateQueries({ queryKey: [...EXAMS_KEY, "overview"] });
      queryClient.invalidateQueries({ queryKey: [...EXAMS_KEY, "attempts"] });
    },
  });
}
