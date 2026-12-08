import path from "node:path";
import { expect, test } from "@playwright/test";

const SAMPLE_BILL_PATH = path.resolve("public", "sample-bill.png");

test.describe("BillGuard E2E", () => {
  test("a-d & f: upload sample bill, inspect report, switch languages, check complaints, reload, and history", async ({
    page,
  }) => {
    await page.goto("/");

    // a. Upload the bundled sample bill -> progress -> report
    await page.getByRole("button", { name: "Try a sample bill" }).click();
    await expect(page).toHaveURL(/\/bills\/[A-Za-z0-9_-]{16,}$/);

    await expect(page.locator(".med-name", { hasText: "Avomine" })).toBeVisible({
      timeout: 90_000,
    });
    await expect(page.locator(".summary-value-high")).toContainText("₹30.00");
    await expect(page.getByText(/High \(\+₹30\.00\)/)).toBeVisible();

    const avomineRow = page.getByRole("button", { name: /Avomine/i });
    await avomineRow.click();
    await expect(avomineRow).toHaveAttribute("aria-expanded", "true");
    await expect(page.getByText("(₹70.98 − ₹55.98) × 2 = ₹30.00")).toBeVisible();

    const reportUrl = page.url();

    // b. Switch to Hindi and Telugu: heading and badge change, <html lang> changes, amounts stay identical
    await page.getByRole("button", { name: "हिन्दी" }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "hi");
    await expect(page.getByRole("heading", { name: "BillGuard मूल्य रिपोर्ट" })).toBeVisible();
    await expect(page.getByText(/अधिक \(\+₹30\.00\)/)).toBeVisible();
    await expect(page.locator(".summary-value-high")).toContainText("₹30.00");

    await page.getByRole("button", { name: "తెలుగు" }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "te");
    await expect(page.getByRole("heading", { name: "BillGuard ధర నివేదిక" })).toBeVisible();
    await expect(page.getByText(/ఎక్కువ \(\+₹30\.00\)/)).toBeVisible();
    await expect(page.locator(".summary-value-high")).toContainText("₹30.00");

    // Switch back to English
    await page.getByRole("button", { name: "English" }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "en");

    // c. Open "Write complaint": draft contains ₹30.00 in all three languages, and no raw check code
    await page.getByRole("button", { name: "Write complaint" }).click();
    const complaintBody = page.locator(".complaint-body");
    await expect(complaintBody).toContainText("₹30.00");
    for (const raw of ["above_mrp", "ceiling_price", "generic_saving"]) {
      await expect(complaintBody).not.toContainText(raw);
    }

    await page.locator(".lang-tabs").getByRole("button", { name: "हिन्दी" }).click();
    await expect(complaintBody).toContainText("₹30.00");
    await expect(complaintBody).not.toContainText("above_mrp");

    await page.locator(".lang-tabs").getByRole("button", { name: "తెలుగు" }).click();
    await expect(complaintBody).toContainText("₹30.00");
    await expect(complaintBody).not.toContainText("above_mrp");

    // d. Reload /bills/<id>: report is shown again (share link)
    await page.goto(reportUrl);
    await expect(page.locator(".med-name", { hasText: "Avomine" })).toBeVisible();
    await expect(page.locator(".summary-value-high")).toContainText("₹30.00");

    // f. History: finished bill appears under "Recent bills"; "Clear history" removes it
    await page.getByRole("button", { name: "Check another bill" }).click();
    await expect(page.getByRole("heading", { name: "Recent bills" })).toBeVisible();
    await expect(page.locator(".recent-bill-amount")).toContainText("₹30.00");

    await page.getByRole("button", { name: "Clear history" }).click();
    await expect(page.getByRole("heading", { name: "Recent bills" })).toHaveCount(0);
  });

  test("e: offline upload queues in IndexedDB and auto-uploads when back online", async ({
    page,
    context,
  }) => {
    await page.goto("/");
    await context.setOffline(true);

    await page.locator("#bill-file").setInputFiles(SAMPLE_BILL_PATH);
    await page.getByRole("button", { name: "Use this photo anyway" }).click();
    await expect(
      page.getByText("Saved on this device. It will upload when you are back online."),
    ).toBeVisible();

    await context.setOffline(false);
    await page.evaluate(() => window.dispatchEvent(new Event("online")));

    await expect(page).toHaveURL(/\/bills\/[A-Za-z0-9_-]{16,}$/);
    await expect(page.locator(".med-name", { hasText: "Avomine" })).toBeVisible({
      timeout: 90_000,
    });
    await expect(page.locator(".summary-value-high")).toContainText("₹30.00");
  });

  test("g: expired or unknown bill id shows unavailable message", async ({ page }) => {
    await page.goto("/bills/999999");
    await expect(
      page.getByRole("heading", { name: "This bill report has expired or does not exist" }),
    ).toBeVisible();
  });
});
