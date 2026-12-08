import { expect, test } from "@playwright/test";

test("updates month-end revenue from a ready dataset and an uploaded baseline", async ({ page }) => {
  await page.goto("/forecast-guide");
  await page.getByRole("radio", { name: /Ay sonu tahminini güncelle/ }).check();
  await page.getByRole("button", { name: "Demoyla başla" }).click();
  await page.getByLabel("Güncellenecek ay").selectOption("2011-11");

  const update = page.getByRole("link", { name: "Ay sonu tahminini güncelle" });
  await expect(update).toHaveCount(0);
  await page.getByRole("checkbox", { name: /ay başı tahmin dosyam var/ }).check();
  await expect(update).toHaveCount(0);
  await page.getByRole("checkbox", { name: /21. günü dahil/ }).check();
  await update.click();
  await expect(page.getByLabel("Tahmin edilecek ay")).toHaveValue("2011-11");
  await expect(page.getByRole("checkbox", { name: /eksiksiz/ })).toBeChecked();

  const baseline = page.getByLabel("Ay başı tahmin dosyası");
  const calculate = page.getByRole("button", { name: "Tahmini hesapla" });
  const upload = (data: string) => baseline.setInputFiles({
    name: "ay-basi.csv", mimeType: "text/csv", buffer: Buffer.from(data),
  });
  await upload("wrong,header\n2011-11,001,1770000\n");
  await calculate.click();
  await expect(page.getByText(/sütunları gerekli/)).toBeVisible();

  await upload("month,product,forecast_units\n2011-11,001,1770000\n");
  const response = page.waitForResponse((res) =>
    res.request().method() === "POST" && res.url().endsWith("/day21-revenue") && res.ok());
  await calculate.click();
  const result = await (await response).json();
  expect(result).toMatchObject({
    method: "day21_calendar_v1", month: "2011-11", sales_through: "2011-11-21",
    currency: "GBP", products: [{ product: "001", observed_units: 1770000, actual_units: 1770000 }],
  });
  const [product] = result.products;
  expect(product.forecast_units).toBe(product.observed_units + product.remaining_forecast_units);
  await expect(page.getByText("Beklenen ay sonu cirosu")).toBeVisible();
  await expect(page.getByRole("rowheader", { name: "001" })).toBeVisible();
  await page.getByRole("searchbox", { name: "Ürün kodu" }).fill("missing");
  await expect(page.getByText("Bu koda uyan ürün bulunamadı.")).toBeVisible();
});
