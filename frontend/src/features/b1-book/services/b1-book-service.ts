import { API_URL } from "@/constants/api";
import { api, ApiError } from "@/lib/api";
import { refreshAccessToken } from "@/services/api";
import { getToken } from "@/src/lib/token";

import type { B1Layout } from "../types";

/** The B1 layout of a lesson, or null while that lesson has no book-page edition yet (the old lesson view is used then). */
export async function getB1Layout(lessonId: string): Promise<B1Layout | null> {
  try {
    return await api<B1Layout>(`/api/v1/b1-book/${lessonId}/layout`);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) return null;
    throw err;
  }
}

async function fetchFile(path: string, token: string | null): Promise<Response> {
  return fetch(`${API_URL}${path}`, { headers: token ? { Authorization: `Bearer ${token}` } : {} });
}

/** A protected page image / audio file as a blob URL (a bare <img src> cannot carry the Bearer token). */
export async function fetchB1Blob(lessonId: string, kind: "pages" | "audio", name: string | number): Promise<string> {
  const path = `/api/v1/b1-book/${lessonId}/${kind}/${encodeURIComponent(String(name))}`;
  let response = await fetchFile(path, getToken());
  if (response.status === 401) {
    const fresh = await refreshAccessToken();
    if (fresh) response = await fetchFile(path, fresh);
  }
  if (!response.ok) throw new Error(`b1-book ${kind} ${response.status}`);
  return URL.createObjectURL(await response.blob());
}
