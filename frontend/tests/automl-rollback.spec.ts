import { expect, test } from "@playwright/test";
import { createHash, randomUUID } from "node:crypto";
import { readFileSync } from "node:fs";

test("manual experiment preserves the active model until explicit activation and supports rollback", async ({ page }) => {
  const fixtures = new URL("../../data/fixtures/", import.meta.url);
  const csv = Buffer.from(readFileSync(new URL("company_demo.csv", fixtures), "utf8").replace("DEMO2,", randomUUID() + ","));
  const metadata = JSON.parse(readFileSync(new URL("company_demo.metadata.json", fixtures), "utf8"));
  metadata.canonical_sha256 = createHash("sha256").update(csv).digest("hex");
  await page.goto("/upload");
  await page.getByLabel("Canonical satış CSV").setInputFiles({ name: "demo.csv", mimeType: "text/csv", buffer: csv });
  await page.getByLabel("Metadata JSON").setInputFiles({
    name: "demo.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify(metadata)),
  });
  await page.getByRole("button", { name: "Veriyi içe aktar" }).click();
  await page.getByRole("link", { name: "Satış geçmişini aç" }).click();
  await page.getByRole("link", { name: "AutoML ile karşılaştır" }).click();
  const train = async () => {
    await page.getByRole("button", { name: "Tahmini hazırla" }).click();
    await page.getByRole("link", { name: "Model değerlendirmesini aç" }).click({ timeout: 15000 });
    await expect(page.getByRole("heading", { name: "Model karşılaştırması" })).toBeVisible();
  };
  await train();
  const first = new URL(page.url()).searchParams.get("model");
  await page.getByRole("link", { name: "Eğitim ayarlarını aç" }).click();
  await page.getByLabel("Eğitim modu").selectOption("manual");
  await page.getByLabel("Deneysel algoritma").selectOption("ses");
  await train();
  const next = new URL(page.url()).searchParams.get("model");
  const saved = (id: string | null) => page.locator("li").filter({ has: page.locator('a[href="/evaluation?model=' + id + '"]') });
  await expect(saved(first)).toContainText("Aktif model");
  page.on("dialog", dialog => dialog.accept());
  for (const id of [next, first]) {
    await saved(id).getByRole("button", { name: "Bu sürüme dön" }).click();
    await expect(saved(id)).toContainText("Aktif model");
    await page.reload();
    await expect(saved(id)).toContainText("Aktif model");
  }
});
