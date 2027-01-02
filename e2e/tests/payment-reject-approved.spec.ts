import { expect, test, type Page } from "@playwright/test";

import { ADMIN, API_URL, PASSWORD, apiToken, createStudent, loginViaForm } from "./helpers";

// Admin → Payments: an already APPROVED payment can be rejected ("Rad etish"): confirmation dialog with payment id / student / product / amount,
// the warning that it was approved, a required reason; afterwards the card is REJECTED with reason, "rejected by" and the previous status APPROVED,
// the student's access of THIS order is gone, a student can never call the endpoint. Local stack only. Money is never refunded by this action.

const PNG = Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), Buffer.alloc(64)]);

async function studentOrder(email: string): Promise<string> {
  const bearer = await apiToken(email, PASSWORD);
  const form = new FormData();
  form.append("proof", new Blob([PNG], { type: "image/png" }), "chek.png");
  form.append("note", "E2E reject approved");
  const res = await fetch(`${API_URL}/api/v1/vizu-pay/multilevel/orders`, { method: "POST", headers: { Authorization: `Bearer ${bearer}` }, body: form });
  expect(res.status, await res.clone().text()).toBe(200);
  return (await res.json()).id as string;
}

async function entitled(email: string): Promise<boolean> {
  const bearer = await apiToken(email, PASSWORD);
  const res = await fetch(`${API_URL}/api/v1/vizu-pay/multilevel`, { headers: { Authorization: `Bearer ${bearer}` } });
  return (await res.json()).entitled as boolean;
}

async function adminLogin(page: Page) {
  await loginViaForm(page, ADMIN.email, ADMIN.password);
  await page.getByPlaceholder("Admin paroli").fill(ADMIN.verify);
  await page.getByRole("button", { name: "Tasdiqlash" }).click();
  await expect(page).toHaveURL(/\/admin/);
}

test.describe.serial("admin: reject an approved payment", () => {
  let student = "";
  let orderId = "";

  test.beforeAll(async () => {
    student = await createStudent();
    orderId = await studentOrder(student);
  });

  test("approve, then reject the approved payment with a required reason", async ({ page, isMobile }) => {
    await adminLogin(page);
    await page.goto("/admin/payments");
    await page.getByRole("tab", { name: "Multilevel Modelltest Payments", exact: true }).click();
    const tab = page.getByTestId("multilevel-payments-tab");
    const pending = tab.getByTestId("buyer-card").filter({ hasText: student });
    await pending.getByRole("button", { name: "Genehmigen" }).click();
    await expect(pending).toHaveCount(0);
    expect(await entitled(student)).toBe(true);

    await tab.getByRole("button", { name: "Approved", exact: true }).click();
    const card = tab.getByTestId("buyer-card").filter({ hasText: student });
    await expect(card).toHaveCount(1);
    await expect(card.getByTestId("buyer-reject-approved")).toHaveText(/Ablehnen/); // the admin panel follows the chosen language (German here)
    await card.getByTestId("buyer-reject-approved").click();

    const dialog = page.getByRole("dialog");
    await expect(dialog.getByTestId("reject-order-id")).toHaveText(orderId);
    await expect(dialog).toContainText(student);
    await expect(dialog).toContainText("99");
    await expect(dialog.getByTestId("reject-approved-warning")).toContainText("bereits genehmigt");
    await expect(dialog.getByTestId("reject-approved-warning")).toContainText("keine Rückzahlung");
    const confirm = dialog.getByTestId("reject-confirm");
    await expect(confirm).toBeDisabled(); // a reason is required
    await dialog.getByTestId("reject-reason").fill("ab");
    await expect(confirm).toBeDisabled(); // at least 3 characters
    await dialog.getByTestId("reject-reason").fill("Pul tushmagan (E2E)");
    if (isMobile) {
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow).toBeLessThanOrEqual(1);
    }
    await confirm.click();
    await expect(dialog).toHaveCount(0);
    await expect(card).toHaveCount(0); // left the Approved list
    expect(await entitled(student)).toBe(false); // access of this order ended

    await tab.getByRole("button", { name: "Rejected", exact: true }).click();
    const rejected = tab.getByTestId("buyer-card").filter({ hasText: student });
    await expect(rejected).toHaveCount(1);
    await expect(rejected.getByTestId("buyer-rejected-info")).toContainText("Pul tushmagan (E2E)");
    await expect(rejected.getByTestId("buyer-previous-status")).toContainText("APPROVED");
    await expect(rejected.getByTestId("buyer-rejected-info")).toContainText(ADMIN.email);
    await expect(rejected.getByTestId("buyer-reject-approved")).toHaveCount(0); // nothing left to reject twice
    await expect(rejected.getByTestId("buyer-rejected-info")).toBeVisible();
  });

  test("a PENDING payment is still rejected with a preset reason (no previous-status line, access never existed)", async ({ page }) => {
    const other = await createStudent();
    await studentOrder(other);
    await adminLogin(page);
    await page.goto("/admin/payments");
    await page.getByRole("tab", { name: "Multilevel Modelltest Payments", exact: true }).click();
    const tab = page.getByTestId("multilevel-payments-tab");
    const card = tab.getByTestId("buyer-card").filter({ hasText: other });
    await expect(card.getByTestId("buyer-reject-approved")).toHaveCount(0); // "Rad etish" is only for approved payments
    await card.getByRole("button", { name: "Ablehnen" }).click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByTestId("reject-approved-info")).toHaveCount(0);
    await dialog.getByRole("combobox").selectOption("Zahlung konnte nicht verifiziert werden");
    await dialog.getByTestId("reject-confirm").click();
    await expect(card).toHaveCount(0);
    await tab.getByRole("button", { name: "Rejected", exact: true }).click();
    const rejected = tab.getByTestId("buyer-card").filter({ hasText: other });
    await expect(rejected.getByTestId("buyer-rejected-info")).toContainText("Zahlung konnte nicht verifiziert werden");
    await expect(rejected.getByTestId("buyer-previous-status")).toHaveCount(0);
    expect(await entitled(other)).toBe(false);
  });

  test("a student cannot call the reject endpoint (a repeat by the admin is covered by the backend tests)", async () => {
    const bearer = await apiToken(student, PASSWORD);
    const res = await fetch(`${API_URL}/api/v1/admin/vizu-pay/orders/${orderId}/reject`, {
      method: "POST", headers: { Authorization: `Bearer ${bearer}`, "Content-Type": "application/json" }, body: JSON.stringify({ reason: "student tries" }),
    });
    expect(res.status).toBe(403);
    expect(await entitled(student)).toBe(false);
  });
});
