"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

import { getToken } from "@/lib/token";

import { useCurrentUser } from "../hooks/use-current-user";
import { sessionHome } from "./session-redirect";

/** "/": a device with a session goes to its panel, a guest to the sign-in page. While the intro covers "/", its button does this instead
 * (features/intro). Renders nothing. */
export default function HomeRedirect() {
  const router = useRouter();
  const { user, loading } = useCurrentUser();

  useEffect(() => {
    if (document.documentElement.classList.contains("intro-open")) return;
    if (!getToken()) router.replace("/login");
    else if (!loading) router.replace(sessionHome(user?.role));
  }, [loading, user, router]);

  return null;
}
