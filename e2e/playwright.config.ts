import { defineConfig, devices } from "@playwright/test";

const baseURL = process.env.E2E_BASE_URL ?? "http://127.0.0.1:3000";

// Runs against an already running stack (see README.md): Next.js on
// E2E_BASE_URL (default http://127.0.0.1:3000) talking to a backend on a
// throwaway, migrated test database — never production.
export default defineConfig({
  testDir: "./tests",
  timeout: 45_000,
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL,
    // The site starts in Uzbek; the specs read the German texts, so every new context starts in German.
    storageState: {
      cookies: [],
      origins: [{ origin: new URL(baseURL).origin, localStorage: [{ name: "vizu-language", value: JSON.stringify({ state: { language: "de" }, version: 0 }) }] }],
    },
    channel: "chrome",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], channel: "chrome" } },
    { name: "mobile", use: { ...devices["Pixel 7"], channel: "chrome" } },
  ],
});
