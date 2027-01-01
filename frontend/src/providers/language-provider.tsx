"use client";

import { ReactNode, useEffect } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import { CURRENT_USER_QUERY_KEY } from "@/features/auth/hooks/use-current-user";
import { getCurrentUser } from "@/features/auth/services/user-service";
import { updateLanguage } from "@/features/profile/services/profile-service";
import { languageToAdopt, languageToSave } from "@/lib/i18n/language-sync";
import { useLanguageStore } from "@/store/language-store";

interface Props {
  children: ReactNode;
}

export default function LanguageProvider({
  children,
}: Props) {
  const language = useLanguageStore((state) => state.language);
  const queryClient = useQueryClient();
  // only watches the signed-in user other components load: public pages must not call /users/me because of this
  const { data: user } = useQuery({ queryKey: CURRENT_USER_QUERY_KEY, queryFn: getCurrentUser, enabled: false });
  const userId = user?.id;
  const saved = user?.preferredLanguage;

  useEffect(() => {
    useLanguageStore.persist.rehydrate();
  }, []);

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  // a new device takes over the account's language (declared before the saving effect below)
  useEffect(() => {
    if (!userId || !saved) return;
    const adopt = languageToAdopt(localStorage.getItem("vizu-language") !== null, saved);
    if (adopt) useLanguageStore.getState().setLanguage(adopt);
  }, [userId, saved]);

  // the account remembers the language in use (notifications "to students of one language", server texts)
  useEffect(() => {
    if (!userId || !saved || !useLanguageStore.persist.hasHydrated()) return;
    const wanted = languageToSave(useLanguageStore.getState().language, saved);
    if (!wanted) return;
    const timer = setTimeout(() => {
      updateLanguage(wanted)
        .then((next) => queryClient.setQueryData(CURRENT_USER_QUERY_KEY, next))
        .catch(() => {}); // the interface language is kept on the device either way
    }, 1200);
    return () => clearTimeout(timer);
  }, [userId, saved, language, queryClient]);

  return <>{children}</>;
}
