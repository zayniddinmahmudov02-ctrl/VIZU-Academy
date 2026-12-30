/** A link of this site the Android app was opened with (App Links). The app shows its start page then, so the page has to go there itself.
 * Only the bot's sign-in address is taken: nothing else from outside may steer the app. */
export function telegramSignInPath(url: string | null | undefined, origin: string): string | null {
  if (!url) return null;
  try {
    const link = new URL(url);
    if (link.origin !== origin || link.pathname !== "/login/telegram" || !/^#[A-Za-z0-9_-]{20,100}$/.test(link.hash)) return null;
    return link.pathname + link.hash;
  } catch {
    return null;
  }
}
