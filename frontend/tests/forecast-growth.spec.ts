import { expect, test } from "@playwright/test";

const id = "00000000-0000-4000-8000-000000000001";
const months = Array.from({ length: 12 }, (_, index) =>
  index === 0 ? "2011-12-01" : `2012-${String(index).padStart(2, "0")}-01`);

for (const { name, actual, coverage, expected } of [
  { name: "full fiscal year", actual: "100", coverage: "complete", expected: "%50" },
  { name: "zero denominator", actual: "0", coverage: "complete", expected: "önceki mali yıl cirosu sıfır" },
  { name: "partial month", actual: "100", coverage: "partial", expected: "12 tam ay gerekli" },
]) {
  test(`forecast growth with ${name}`, async ({ page }) => {
    await page.route(`**/api/v1/forecast-runs/${id}`, (route) => route.fulfill({
      json: {
        id, dataset_id: id, model_id: id, scope: "company", entity_id: null,
        status: "Completed", fiscal_start: months[0],
        points: months.map((target_month) => ({ target_month, value: "150" })),
      },
    }));
    await page.route(`**/api/v1/datasets/${id}/sales?*`, (route) => route.fulfill({
      json: {
        points: months.map((month, index) => ({
          month: `${Number(month.slice(0, 4)) - 1}${month.slice(4)}`,
          actual,
          coverage: index === 0 ? coverage : "complete",
        })),
      },
    }));
    await page.goto(`/forecast/${id}`);
    const growth = page.getByRole("paragraph").filter({ hasText: "Önceki mali yıla göre tahmini büyüme" });
    await expect(growth).toContainText(expected);
  });
}
