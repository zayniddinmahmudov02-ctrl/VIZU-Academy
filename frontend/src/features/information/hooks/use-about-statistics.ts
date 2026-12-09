"use client";

import { useQuery } from "@tanstack/react-query";

import { getAboutStatistics } from "../services/results-service";

/** The server keeps one snapshot for ~5 minutes, so the page asks again no more often than that. */
export function useAboutStatistics() {
  return useQuery({
    queryKey: ["about-statistics"],
    queryFn: getAboutStatistics,
    staleTime: 5 * 60 * 1000,
    retry: 1,
  });
}
