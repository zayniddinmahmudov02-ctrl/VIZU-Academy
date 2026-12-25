import { useQuery } from "@tanstack/react-query";

import { fetchB1Blob, getB1Layout } from "../services/b1-book-service";

export const b1Keys = {
  layout: (lessonId: string) => ["b1-book", "layout", lessonId] as const,
  blob: (lessonId: string, kind: string, name: string | number) => ["b1-book", "blob", lessonId, kind, name] as const,
};

/** Layout of a lesson; `data === null` means "no book edition yet". Only asked for B1 lessons. */
export function useB1Layout(lessonId: string, enabled: boolean) {
  return useQuery({ queryKey: b1Keys.layout(lessonId), queryFn: () => getB1Layout(lessonId), enabled, staleTime: 5 * 60_000 });
}

/** Blob URL of one page / audio file, kept in the query cache for the session (the files never change). */
export function useB1Blob(lessonId: string, kind: "pages" | "audio", name: string | number, enabled = true) {
  return useQuery({ queryKey: b1Keys.blob(lessonId, kind, name), queryFn: () => fetchB1Blob(lessonId, kind, name), enabled,
                    staleTime: Infinity, gcTime: 30 * 60_000, retry: 1 });
}
