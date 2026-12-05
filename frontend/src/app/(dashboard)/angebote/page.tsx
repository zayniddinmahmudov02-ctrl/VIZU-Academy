import { redirect } from "next/navigation";

/** "Angebote / Xarid qilish" no longer exists as a section (owner 2026-12-05): everything lives in the Xarid markazi (/purchases).
 * Old links, bookmarks and stored notifications (`/angebote?offer=A1`) land on the video courses with the same query. */
export default async function AngeboteRedirect({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(await searchParams)) {
    for (const v of Array.isArray(value) ? value : value === undefined ? [] : [value]) params.append(key, v);
  }
  const query = params.toString();
  redirect(`/purchases/video-courses${query ? `?${query}` : ""}`);
}
