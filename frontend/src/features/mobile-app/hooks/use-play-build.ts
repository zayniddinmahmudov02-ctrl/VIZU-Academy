"use client";

import { useSyncExternalStore } from "react";

import { isPlayStoreApp } from "../utils/native";

const subscribe = () => () => undefined;

/** True inside the Google Play build of the Android app (user agent marker `VIZU-Play`). The server render and the first client render
 * answer false (no hydration difference); the real answer arrives right after. */
export function usePlayBuild(): boolean {
  return useSyncExternalStore(subscribe, isPlayStoreApp, () => false);
}
