"use client";

import { useEffect, useState } from "react";

import { readNextParam } from "@/lib/auth-redirect";

/** "/login" / "/register" keeping the validated ?next= (e.g. a video invitation), so signing up still ends on the page the visitor wanted.
 * Read after mount: the server render has no query. */
export function useWithNext(base: "/login" | "/register"): string {
  const [href, setHref] = useState<string>(base);
  useEffect(() => {
    const next = readNextParam();
    // eslint-disable-next-line react-hooks/set-state-in-effect -- the query string exists only in the browser
    setHref(next ? `${base}?next=${encodeURIComponent(next)}` : base);
  }, [base]);
  return href;
}
