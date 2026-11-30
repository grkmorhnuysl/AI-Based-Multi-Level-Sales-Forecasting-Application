import { createHash, randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test("optional Iowa route uses real import, worker, forecast and scenario", async ({ page }) => {
  test.skip(process.env.E2E_IOWA !== "1", "Requires the opt-in Iowa API and worker");
  await page.goto("/");
  await page.getByRole("link", { name: "Iowa", exact: true }).click();
  const suffix = randomUUID();
  const rows = ["invoice_id,ordered_on,county_fips_code,item_no,store_no,sales_bottles,sales_dollars"];
  for (let year = 2020; year <= 2023; year++) {
    for (let month = 1; month <= 12; month++) {
      const day = `${year}-${String(month).padStart(2, "0")}-01`;
      rows.push(`${suffix}-${year}-${month},${day},19113,0007,0010,2,${100+month}`);
    }
  }
  const sample = Buffer.from(rows.join("\n") + "\n");
  await page.getByLabel("CSV veya ZIP").setInputFiles({ name: "iowa.csv", mimeType: "text/csv", buffer: sample });
  await page.getByLabel("Veri kümesi adı").fill("Iowa sentetik tarayıcı");
  await page.getByLabel("Kaynak sürümü").fill("fixture");
  await page.getByLabel("Beklenen SHA-256").fill(createHash("sha256").update(sample).digest("hex"));
  await page.getByRole("button", { name: "Iowa verisini aktar" }).click();
  await expect(page.getByLabel("Tahmin başlangıcı")).toHaveValue("2024-01");
  await page.getByRole("combobox", { name: "Kapsam", exact: true }).selectOption("region");
  await page.getByRole("combobox", { name: "Seri kimliği", exact: true }).selectOption("19113");
  await page.getByRole("button", { name: "Modeli eğit" }).click();
  await expect(page.getByRole("status")).toContainText("Completed", { timeout: 15_000 });
  await expect(page.getByText("Geliştirme WAPE")).toBeVisible();
  await page.getByLabel("Tahmin ayı").fill("8");
  await page.getByRole("button", { name: "Tahmini oluştur" }).click();
  const table = page.getByRole("table", { name: "Aylık tahminler (USD)" });
  await expect(table.locator("tbody tr")).toHaveCount(8);
  await expect(page.getByRole("img", { name: "Aylık USD satış grafiği" })).toBeVisible();
  await page.getByRole("combobox", { name: "Senaryo türü", exact: true }).selectOption("custom");
  await page.getByLabel("Talep değişimi (%)").fill("12");
  await page.getByRole("button", { name: "Senaryoyu hesapla ve kaydet" }).click();
  await expect(table.getByRole("columnheader", { name: "Senaryo" })).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Tahmini CSV indir" }).click();
  expect((await download).suggestedFilename()).toMatch(/^iowa-.+\.csv$/);
});
