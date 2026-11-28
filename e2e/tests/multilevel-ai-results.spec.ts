import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, apiToken, loginViaForm } from "./helpers";

// Multilevel scoring (owner 2026-11-28): the AI explanation of Schreiben / Sprechen for the student and the group teacher, the official
// Schreiben table with its unreadable ranges flagged (never invented), and the Super Admin override (reason required, history, clear).
// Needs the seeds D:\vz_tmp\work\mlg_e2e_seed.py then mla_e2e_seed.py on vizu_gcr_e2e (stored AI results — no AI is called).
// Local stack only.

const S1 = "mlg-s1@example.com";
const TEACHER = "mlg-teacher@example.com";

async function uz(page: Page) {
  await page.evaluate(() => localStorage.setItem("vizu-language", JSON.stringify({ state: { language: "uz" }, version: 0 })));
}

async function adminLogin(page: Page) {
  await loginViaForm(page, ADMIN.email, ADMIN.password);
  await page.getByPlaceholder("Admin-Passwort").fill(ADMIN.verify);
  await page.getByRole("button", { name: "Bestätigen" }).click();
  await expect(page).toHaveURL(/\/admin/);
}

test.describe("Multilevel AI results", () => {
  test("student: result page shows the AI explanation per Teil", async ({ page }, info) => {
    const token = await apiToken(S1, PASSWORD);
    const history = await (await fetch(`${API_URL}/api/v1/multilevel-exam/history`, { headers: { Authorization: `Bearer ${token}` } })).json();
    const attempt = history.find((h: { total_score: number }) => h.total_score === 268);
    expect(attempt).toBeTruthy();
    await loginViaForm(page, S1, PASSWORD);
    await expect(page).toHaveURL(/\/dashboard/);
    await uz(page);
    await page.goto(`/vorbereitung/multilevel/ergebnis/${attempt.attempt_id}`);
    const schreiben = page.getByTestId("result-SCHREIBEN");
    await expect(schreiben.getByTestId("ai-evaluation-scores")).toContainText("29 / 36");
    await expect(schreiben.getByTestId("ai-evaluation-scores")).toContainText("65 / 75");
    await expect(schreiben.getByTestId("ai-teil")).toHaveCount(3);
    const sprechen = page.getByTestId("result-SPRECHEN");
    await expect(sprechen.getByTestId("ai-evaluation")).toContainText("Sicher gesprochen");
    // official Speaking scale: raw 19 / 21 → 67 / 75, three tasks (Teil 1 = 1.1 + 1.2)
    await expect(sprechen.getByTestId("ai-evaluation-scores")).toContainText("19 / 21");
    await expect(sprechen.getByTestId("ai-evaluation-scores")).toContainText("67 / 75");
    await expect(sprechen.getByTestId("ai-teil")).toHaveCount(3);
    await expect(sprechen.getByTestId("ai-teil").first()).toContainText("Aussprache");
    // final result (owner 2026-11-28 #3): Final Score = 268 / 4 = 67 → C1, computed by the server; the sum stays visible
    await expect(page.getByTestId("final-score")).toContainText("67");
    await expect(page.getByTestId("final-score")).toContainText("/ 75");
    await expect(page.getByTestId("overall-level")).toHaveText("C1");
    await expect(page.getByTestId("total-score")).toHaveText("268 / 300");
    const cert = page.getByTestId("ml-certificate");
    await expect(cert).toHaveAttribute("data-available", "1");
    await expect(cert.getByTestId("ml-certificate-number")).toHaveText(/^VIZU-MT-20\d\d-[0-9A-F]{10}$/);
    const [pdf] = await Promise.all([
      page.waitForResponse((r) => r.url().includes("/api/v1/my-certificates/mt%3A") && r.url().endsWith("/pdf")),
      cert.getByTestId("ml-certificate-download").click(),
    ]);
    expect(pdf.status()).toBe(200);
    expect(pdf.headers()["content-type"]).toContain("application/pdf");
    expect((await pdf.body()).subarray(0, 4).toString()).toBe("%PDF");
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
    await page.screenshot({ path: `test-results/ml-ai-student-${info.project.name}.png`, fullPage: true });

    // the same certificate under "Sertifikatlar": score = the final average out of 75, not a percentage
    await page.goto("/certificates");
    const card = page.getByTestId("certificates-VORBEREITUNG").getByTestId("certificate-card").filter({ hasText: "67 / 75" });
    await expect(card.first()).toBeVisible();
    await expect(card.first()).toContainText("C1");
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
  });

  test("student: below B1 / not graded yet → no certificate, never 0 for a missing skill", async () => {
    const token = await apiToken(S1, PASSWORD);
    const history = await (await fetch(`${API_URL}/api/v1/multilevel-exam/history`, { headers: { Authorization: `Bearer ${token}` } })).json();
    for (const h of history as { status: string; final_score: number | null; cefr_level: string | null; sections: Record<string, { score: number | null } | null>; certificate: { available: boolean; reason: string | null } }[]) {
      const scores = Object.values(h.sections).map((s) => s?.score ?? null);
      if (h.status !== "GRADED" || scores.some((s) => s === null)) {
        expect(h.final_score).toBeNull();
        expect(h.certificate.available).toBe(false);
      } else {
        expect(h.final_score).toBe(Math.floor(((scores as number[]).reduce((a, b) => a + b, 0) * 2 + 4) / 8)); // half up
        expect(h.certificate.available).toBe(h.final_score! >= 38);
        if (h.final_score! < 38) expect(h.certificate.reason).toBe("BELOW_B1");
      }
    }
  });

  test("teacher: drill-down shows the AI explanation and the student's text, read only", async ({ page }) => {
    await loginViaForm(page, TEACHER, PASSWORD);
    await expect(page).toHaveURL(/\/teacher/);
    await uz(page);
    await page.goto("/teacher/groups");
    await page.getByText("Multilevel E2E 1.Gruppe").first().click();
    await page.getByTestId("ml-student-row").filter({ hasText: "Aziz" }).click();
    const detail = page.getByTestId("ml-student-detail");
    const latest = detail.getByTestId("ml-attempt").first();
    await expect(latest.getByTestId("ml-ai-SCHREIBEN")).toBeVisible();
    await latest.getByTestId("ml-ai-SCHREIBEN").getByText("AI baholashi").click();
    await expect(latest.getByTestId("ml-ai-SCHREIBEN").getByTestId("ai-evaluation-scores")).toContainText("29 / 36");
    await latest.getByTestId("ml-work-toggle").click();
    await expect(latest.getByTestId("ml-writing")).toContainText("weil ich arbeite");
    await expect(detail.locator("input, textarea, select")).toHaveCount(0);
  });

  test("super admin: table gaps flagged, override with reason + history, clear again", async ({ page, isMobile }) => {
    test.skip(isMobile, "admin checks run on desktop");
    await adminLogin(page);
    await page.goto("/admin/mock-exams/multilevel");
    await expect(page.getByTestId("setting-schreiben-missing")).toContainText("0.0–5.5, 17.0–22.0");
    await expect(page.getByTestId("setting-lesen-table").locator("input")).toHaveCount(36);

    await page.getByRole("row").filter({ hasText: "mlg_s3" }).first().click();
    const grade = page.getByTestId("grade-SCHREIBEN");
    await expect(page.getByTestId("ml-ai-status-SCHREIBEN")).toContainText("außerhalb der Tabelle");
    await expect(page.getByTestId("old-teacher-score")).toContainText("14");
    await grade.getByTestId("override-score-SCHREIBEN").fill("47");
    await grade.getByTestId("override-save-SCHREIBEN").click();
    await expect(grade.getByTestId("override-msg-SCHREIBEN")).toContainText("Grund");  // reason is required
    await grade.getByTestId("override-reason-SCHREIBEN").fill("Zweitkorrektur E2E");
    await grade.getByTestId("override-save-SCHREIBEN").click();
    await expect(page.getByTestId("ml-source-SCHREIBEN")).toContainText("Super Admin: 47");
    await expect(page.getByText(/Summe 242 \/ 300/)).toBeVisible();  // 68 + 66 + 47 + 61
    await expect(page.getByText(/Gesamtergebnis \(Ø der vier\) 61 \/ 75/)).toBeVisible();  // 242 / 4 = 60.5 → 61 (half up) = B2
    const certLine = page.getByTestId(/^admin-certificate-[0-9a-f-]{36}$/);
    await expect(certLine).toContainText("Niveau B2");
    await expect(certLine).toContainText(/VIZU-MT-20\d\d-/);
    const [adminPdf] = await Promise.all([
      page.waitForResponse((r) => r.url().includes("/api/v1/admin/zertifikate/mt%3A") && r.url().endsWith("/pdf")),
      certLine.getByTestId("admin-certificate-pdf").click(),
    ]);
    expect(adminPdf.status()).toBe(200);
    expect(adminPdf.headers()["content-type"]).toContain("application/pdf");
    await page.getByTestId("history-toggle-SCHREIBEN").click();
    await expect(page.getByTestId("history-SCHREIBEN")).toContainText("— → 47");
    await expect(page.getByTestId("history-SCHREIBEN")).toContainText("Zweitkorrektur E2E");

    await page.getByTestId("override-reason-SCHREIBEN").fill("zurück E2E");
    await page.getByTestId("override-clear-SCHREIBEN").click();
    await expect(page.getByTestId("ml-source-SCHREIBEN")).not.toContainText("Super Admin:");
    await expect(page.getByText(/Summe — \/ 300/)).toBeVisible();  // Schreiben waits for the Super Admin again
    await expect(page.getByText(/Gesamtergebnis \(Ø der vier\) — \/ 75/)).toBeVisible();  // a missing skill is never counted as 0
    await expect(page.getByTestId(/^admin-certificate-[0-9a-f-]{36}$/)).toContainText("noch nicht alle vier bewertet");

    // Sprechen: facts table + a raw score converted by the server with the official Speaking table (18.5 → 65)
    await expect(page.getByTestId("ml-fact-SPRECHEN-Rohpunkte")).toHaveText("17");
    await expect(page.getByTestId("ml-fact-SPRECHEN-Max. Rohpunkte")).toHaveText("21");
    await expect(page.getByTestId("ml-fact-SPRECHEN-Bewertung")).toHaveText("61");
    await expect(page.getByTestId("ml-fact-SPRECHEN-Skalenversion")).toHaveText("UZ-MULTILEVEL-2026-11-28");
    const sp = page.getByTestId("grade-SPRECHEN");
    await sp.getByTestId("override-raw-SPRECHEN").fill("18,5");
    await sp.getByTestId("override-score-SPRECHEN").fill("");
    await sp.getByTestId("override-reason-SPRECHEN").fill("Zweitbewertung E2E");
    await sp.getByTestId("override-save-SPRECHEN").click();
    await expect(page.getByTestId("ml-fact-SPRECHEN-Bewertung")).toHaveText("65");
    await expect(page.getByTestId("ml-fact-SPRECHEN-Rohpunkte")).toHaveText("18.5 (Super Admin)");
    await expect(page.getByTestId("ml-source-SPRECHEN")).toContainText("Super Admin: 65");
    await expect(page.getByTestId("setting-sprechen-table").locator("input")).toHaveCount(43);
    await expect(page.getByTestId("setting-scale-version")).toContainText("UZ-MULTILEVEL-2026-11-28");
    await page.screenshot({ path: "test-results/ml-ai-admin.png", fullPage: true });
  });
});
