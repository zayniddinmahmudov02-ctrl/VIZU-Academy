import { redirect } from "next/navigation";

/** VIZU-Pay was renamed to "Angebote" and then merged into the Xarid markazi — old links and bookmarks keep working. */
export default function VizuPayRedirect() {
  redirect("/purchases/video-courses");
}
