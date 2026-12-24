import { redirect } from "next/navigation";

export const dynamic = "force-dynamic";

/** The old level page (cards of one level) is gone (owner 2026-12-24): lessons open only through the "Mein Weg nach Deutschland" map on /kurse.
 * Old links, bookmarks and the "back to the level" links of lessons land on the map. `lms-level-client.tsx` stays unused for now. */
export default function LmsLevelPage() {
  redirect("/kurse");
}
