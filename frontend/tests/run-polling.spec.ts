import { expect, test } from "@playwright/test";

const id = "00000000-0000-4000-8000-000000000001";
const run = { id, dataset_id: id, scope: "company", entity_id: null };

for (const scenario of [
  {
    page: "training",
    result: { ...run, status: "Completed", model_ids: [id] },
    label: "Tamamlandı",
  },
  {
    page: "forecast",
    result: { ...run, status: "Failed", model_id: id, points: null, reason: "Artifact unavailable" },
    label: "Başarısız",
  },
]) {
  test(`${scenario.page} stops polling when the run is ${scenario.result.status}`, async ({ page }) => {
    const endpoint = `**/api/v1/${scenario.page}-runs/${id}`;
    let terminal = false;
    await page.route(endpoint, async (route) => {
      await route.fulfill({
        json: terminal ? scenario.result : { ...scenario.result, status: "Pending", reason: null },
      });
    });
    await page.goto(`/${scenario.page}/${id}`);
    await expect(page.getByText(/Durum\s*Bekliyor/)).toBeVisible();
    terminal = true;
    await expect(page.getByText(new RegExp(`Durum\\s*${scenario.label}`))).toBeVisible();
    await expect(page.waitForRequest(endpoint, { timeout: 1500 })).rejects.toThrow(/Timeout/);
  });
}

test("leaving a pending run cancels its next poll", async ({ page }) => {
  const endpoint = `**/api/v1/training-runs/${id}`;
  await page.route(endpoint, async (route) => {
    await route.fulfill({ json: { ...run, status: "Processing", model_ids: [] } });
  });
  await page.goto(`/training/${id}`);
  await expect(page.getByText(/Durum\s*İşleniyor/)).toBeVisible();
  const nextPoll = page.waitForRequest(endpoint, { timeout: 1500 });
  await page.getByRole("link", { name: "Genel Bakış" }).click();
  await expect(page.getByRole("heading", { name: "Şirket satış tahmini" })).toBeVisible();
  await expect(nextPoll).rejects.toThrow(/Timeout/);
});
