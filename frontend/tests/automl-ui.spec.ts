import { expect, test } from "@playwright/test";

const id = "00000000-0000-4000-8000-000000000001";
const plan = {
  profile: { months: 24, start: "2020-01", end: "2021-12", warnings: ["Kısa seri"] },
  registry: [
    { id: "ses", name: "Üstel düzeltme", enabled: true },
    { id: "tsb", name: "Kesikli talep", enabled: false, reason: "Seyrek değil" },
  ],
  models: [],
};

test("a saved forecast opens manual training for the same series", async ({ page }) => {
  const entity = "Ürün & 12";
  await page.route("**/api/v1/forecast-runs/" + id, route => route.fulfill({ json: {
    id, dataset_id: id, status: "Completed", scope: "product", entity_id: entity, points: null,
  } }));
  await page.route("**/api/v1/automl?*", route => route.fulfill({ json: plan }));
  await page.route("**/api/v1/datasets/**/entities?*", route => route.fulfill({ json: { items: [] } }));
  await page.route("**/api/v1/training-runs", route => route.fulfill({ json: { id } }));
  await page.route("**/api/v1/training-runs/" + id, route => route.fulfill({
    json: { id, status: "Processing" },
  }));

  await page.goto("/forecast/" + id);
  await page.getByRole("link", { name: "Başka yöntemle tahmin oluştur" }).click();
  await expect(page.getByLabel("Eğitim modu")).toHaveValue("manual");
  await page.getByLabel("Deneysel algoritma").selectOption("ses");
  const request = page.waitForRequest("**/api/v1/training-runs");
  await page.getByRole("button", { name: "Tahmini hazırla" }).click();
  expect((await request).postDataJSON()).toMatchObject({
    dataset_id: id, scope: "product", entity_id: entity, algorithm: "ses", mode: "manual",
  });
});

test("manual training submits the chosen parameter and hides unavailable algorithms from selection", async ({ page }) => {
  await page.route("**/api/v1/automl?*", route => route.fulfill({ json: plan }));
  await page.route("**/api/v1/training-runs", route => route.fulfill({ json: { id } }));
  await page.route("**/api/v1/training-runs/" + id, route => route.fulfill({
    json: { id, status: "Processing", progress: { completed: 1, total: 2 } },
  }));
  await page.goto("/training?mode=auto&dataset=" + id);
  await page.getByLabel("Eğitim modu").selectOption("manual");
  await expect(page.getByText("Kısa seri")).toBeVisible();
  await expect(page.locator('option[value="tsb"]')).toBeDisabled();
  await page.getByLabel("Deneysel algoritma").selectOption("ses");
  await page.getByLabel("Yeni gözlemin ağırlığı").fill("0.7");
  const request = page.waitForRequest("**/api/v1/training-runs");
  await page.getByRole("button", { name: "Tahmini hazırla" }).click();
  expect((await request).postDataJSON()).toMatchObject({ mode: "manual", algorithm: "ses", params: { alpha: 0.7 } });
  await expect(page.getByRole("progressbar")).toHaveAttribute("value", "1");
});

test("comparison distinguishes winner and fallback, keeps missing scores last and filters failures", async ({ page }) => {
  await page.route("**/api/v1/automl?*", route => route.fulfill({ json: plan }));
  await page.route("**/api/v1/datasets/**/series-coverage?*", route => route.fulfill({ json: {} }));
  await page.route("**/api/v1/datasets/**/sales?*", route => route.fulfill({ json: {
    points: Array.from({ length: 24 }, () => ({ coverage: "complete", actual: "100" })),
  } }));
  await page.route("**/api/v1/models/*/evaluation", route => route.fulfill({ json: {
    dataset_id: id, scope: "company", fit_start: "2020-01", fit_end: "2021-12",
    automl: {
      ...plan, selected: "naive", winner: "ses", recommended: null, origins: ["2020-12"],
      profile: { ...plan.profile, volatility: 0.25, seasonality: 0.8, zero_percent: 0 },
      results: {
        naive: { status: "success", metrics: { wape_percent: 40 } },
        ses: { status: "success", metrics: { wape_percent: 22 } },
        tsb: { status: "failed", reasons: ["ValueError"] },
      },
    },
  } }));
  await page.goto("/evaluation?model=" + id);
  const rows = page.locator("tbody tr");
  await expect(rows.first()).toContainText("Üstel düzeltme");
  const guideButton = page.getByRole("button", { name: "Üstel düzeltme yöntem rehberi" });
  await expect(guideButton).toHaveAttribute("title", "1 yeşil, 2 gri, 1 kırmızı");
  const background = await guideButton.evaluate(button => getComputedStyle(button).backgroundImage);
  expect(background.match(/\d+%/g)?.slice(-5)).toEqual(["25%", "25%", "75%", "75%", "100%"]);
  await guideButton.click();
  const guide = page.getByRole("region", { name: "Üstel düzeltme yöntem rehberi" });
  await expect(guideButton).toHaveAttribute("aria-expanded", "true");
  await expect(guide).toContainText("%30 yeni satış");
  await expect(guide.locator(".ml-guide-good")).toContainText("Düşük oynaklık");
  await expect(guide.locator(".ml-guide-risk")).toContainText("yıllık korelasyonu");
  await guideButton.click();
  await expect(guide).toHaveCount(0);
  await expect(page.getByText("Önerilen yöntem")).toContainText("Yok");
  await page.getByRole("button", { name: /WAPE/ }).click();
  await expect(rows.first()).toContainText("naive");
  await page.getByLabel("Modelleri filtrele").fill("başarısız");
  await expect(rows).toHaveCount(1);
  await rows.locator("summary").click();
  await expect(rows).toContainText("ValueError");
});
