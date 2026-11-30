import { createHash, randomUUID } from "node:crypto";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, test } from "@playwright/test";

const fixtures = new URL("../../data/fixtures/", import.meta.url);
const csv = readFileSync(new URL("company_demo.csv", fixtures));
const metadata = JSON.parse(readFileSync(new URL("company_demo.metadata.json", fixtures), "utf8"));

test("UC-01–UC-11 walkthrough against the live API", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  async function capture(name: string) {
    const directory = process.env.WALKTHROUGH_EVIDENCE_DIR;
    if (directory) await page.screenshot({ path: resolve(directory, name + ".png"), fullPage: true });
  }
  await page.goto("/upload");
  const upload = async (bytes: Buffer) => {
    await page.getByLabel("Canonical satış CSV").setInputFiles({
      name: "company_demo.csv", mimeType: "text/csv", buffer: bytes,
    });
    await page.getByLabel("Metadata JSON").setInputFiles({
      name: "metadata.json",
      mimeType: "application/json",
      buffer: Buffer.from(JSON.stringify({
        ...metadata, canonical_sha256: createHash("sha256").update(bytes).digest("hex"),
      })),
    });
    await page.getByRole("button", { name: "Veriyi içe aktar" }).click();
  };

  await upload(Buffer.from(csv.toString().replace("2009-12-01", "2009-99-01")));
  await expect(page.getByRole("alert")).toContainText("CSV dosyasının tamamı reddedildi");
  await expect(page.getByText(/sale_date/)).toBeVisible();
  await capture("uc-02-validation");

  // A unique invoice suffix keeps this test independent of earlier demo runs.
  const multiScope = csv.toString().replaceAll(/,001,,,1,/g, ",001,DEMO-CUSTOMER,United Kingdom,1,").trimEnd()
    + "\n2009-12-01,DEMO-SPARSE,001,DEMO-SPARSE,United Kingdom,1,1.0000,1.0000,Company demo,27,Synthetic\n";
  await upload(Buffer.from(multiScope.replace("DEMO2,", `DEMO2-${randomUUID()},`)));
  const activeDataset = page.getByRole("banner").locator(".active-dataset");
  await expect(activeDataset.getByRole("link")).toHaveAttribute("href", /\/history\?dataset=/);
  await capture("uc-01-upload");
  await page.getByRole("link", { name: "Satış geçmişini aç" }).click();
  const datasetHistory = page.url();
  const nav = page.getByRole("navigation", { name: "Ana menü" });
  await nav.getByRole("link", { name: "Genel Bakış" }).click();
  await nav.getByRole("link", { name: "Satış Geçmişi" }).click();
  await expect(page).toHaveURL(datasetHistory);
  await expect(page.getByRole("table", { name: "Aylık şirket cirosu" }).locator("tbody tr"))
    .toHaveCount(25);
  await expect(page.getByRole("cell", { name: "Kısmi", exact: true })).toBeVisible();
  const patterns = page.locator("details").filter({ hasText: "Trend ve mevsimsellik" });
  await patterns.getByText("Trend ve mevsimsellik", { exact: true }).click();
  await expect(patterns.getByText(/Son üç tam ay ortalaması/)).toBeVisible();
  await expect(patterns.getByRole("table").locator("tbody tr")).toHaveCount(12);

  await page.getByLabel("Satış kapsamı").selectOption("product");
  await page.getByLabel("Ürün kimliği").fill("001");
  await page.getByRole("combobox", { name: /Hedef/ }).selectOption("quantity");
  await page.getByLabel("Başlangıç ayı").fill("2011-10");
  await page.getByLabel("Bitiş ayı").fill("2011-11");
  await page.getByRole("button", { name: "Satış geçmişini filtrele" }).click();
  const quantity = page.getByRole("table", { name: "Aylık ürün satış miktarı · 001" });
  await expect(quantity.locator("tbody tr")).toHaveCount(2);
  await expect(quantity.getByRole("cell", { name: "2011-11" })).toBeVisible();
  await capture("uc-03-history");

  const history = page.url();
  await page.getByRole("link", { name: "Model eğitimine geç" }).click();
  const plan = page.getByRole("group", { name: "Deney planı" });
  await expect(plan).toContainText("2010-12 – 2011-05");
  await expect(plan).toContainText("2011-06 – 2011-11");
  await expect(plan.getByRole("option", { name: /SARIMA.*36/ })).toBeDisabled();
  await expect(plan.getByRole("option", { name: /XGBoost ve baseline/ })).toBeEnabled();
  await page.getByRole("button", { name: "Model eğitimini başlat" }).click();
  await expect(page.getByRole("link", { name: "Model değerlendirmesini aç" })).toBeVisible({ timeout: 15_000 });
  await capture("uc-04-training");
  await page.getByRole("link", { name: "Model değerlendirmesini aç" }).click({ timeout: 15_000 });
  await expect(page.getByRole("heading", { name: "Doğrulama", exact: true })).toBeVisible();
  await expect(page.getByRole("columnheader", { name: "MAE (GBP)" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Bağımsız test" })).toBeVisible();
  await expect(page.getByText("Bu model serisi için sonuç kaydedilmemiş.")).toBeVisible();
  await capture("uc-11-evaluation");
  await page.goBack();
  await page.getByRole("link", { name: "Mali yıl tahmini oluştur" }).click({ timeout: 15_000 });
  const actualModel = await page.getByLabel("Model kimliği").inputValue();
  const datasetField = page.getByLabel("Dataset kimliği");
  const actualDataset = await datasetField.inputValue();
  await datasetField.fill(randomUUID());
  await expect(page.getByLabel("Model kimliği")).toHaveValue("");
  await datasetField.fill(actualDataset);
  await page.getByLabel("Model kimliği").fill(randomUUID());
  await page.getByLabel(/Mali yıl başlangıcı/).fill("2011");
  await page.getByRole("button", { name: "Tahmin oluştur" }).click();
  await expect(page.getByRole("alert")).toContainText("Model not found");

  await page.getByLabel("Model kimliği").fill(actualModel);
  await expect(page.getByLabel(/Mali yıl başlangıcı/)).toHaveValue("2011");
  await expect(page.getByRole("option", { name: /Miktar.*kullanılamıyor/ })).toBeDisabled();
  await page.getByRole("button", { name: "Tahmin oluştur" }).click();
  const rows = page.getByRole("table", { name: "Aylık şirket gerçekleşen ve tahmini ciro (GBP)" }).locator("tbody tr");
  await expect(rows).toHaveCount(24, { timeout: 15_000 });
  await expect(rows.filter({ hasText: "2011-12" })).toContainText("Kısmi ay");
  await expect(page.getByText(/Tahmin başlangıcı 2011-12/)).toBeVisible();
  await expect(page.getByText("12 aylık tahmin toplamı")).toBeVisible();
  await capture("uc-05-10-company-comparison");
  const values = await rows.allTextContents();
  const url = page.url();

  await page.reload();
  await expect(rows).toHaveCount(24);
  expect(await rows.allTextContents()).toEqual(values);
  await page.goto("/forecast/" + randomUUID());
  await expect(page.getByRole("alert")).toContainText("Run not found");
  await page.goto(url);
  await expect(rows).toHaveCount(24);
  expect(await rows.allTextContents()).toEqual(values);

  for (const [scope, label, entity, evidence] of [
    ["country", "Ülke", "United Kingdom", "uc-06-country"],
    ["customer", "Müşteri", "DEMO-CUSTOMER", "uc-08-customer"],
  ]) {
    await page.goto(history);
    await page.getByRole("link", { name: "Model eğitimine geç" }).click();
    await page.getByLabel("Tahmin kapsamı").selectOption(scope);
    if (scope === "customer") {
      await page.getByLabel("Müşteri kimliği").fill("DEMO-SPARSE");
      await page.getByRole("button", { name: "Model eğitimini başlat" }).click();
      await expect(page.getByRole("alert")).toContainText("Series is ineligible");
      await capture("uc-08-sparse-customer");
    }
    await page.getByLabel(label + " kimliği").fill(entity);
    await page.getByRole("button", { name: "Model eğitimini başlat" }).click();
    await page.getByRole("link", { name: "Mali yıl tahmini oluştur" }).click({ timeout: 15_000 });
    await expect(page.getByLabel(label + " kimliği")).toHaveValue(entity);
    await expect(page.getByLabel(/Mali yıl başlangıcı/)).toHaveValue("2011");
    await page.getByRole("button", { name: "Tahmin oluştur" }).click();
    const table = page.getByRole("table", { name: new RegExp(`Aylık ${label.toLocaleLowerCase("tr-TR")} gerçekleşen`) });
    await expect(table.locator("tbody tr")).toHaveCount(24, { timeout: 15_000 });
    await expect(page.getByText(`${label} · ${entity}`)).toBeVisible();
    await capture(evidence);
  }

  await page.goto(history);
  await page.getByRole("link", { name: "Model eğitimine geç" }).click();
  await page.getByLabel("Tahmin kapsamı").selectOption("product");
  await page.getByLabel("Ürün kimliği").fill("001");
  await page.getByRole("button", { name: "Model eğitimini başlat" }).click();
  await page.getByRole("link", { name: "Mali yıl tahmini oluştur" }).click({ timeout: 15_000 });
  await expect(page.getByLabel("Ürün kimliği")).toHaveValue("001");
  await expect(page.getByLabel(/Mali yıl başlangıcı/)).toHaveValue("2011");
  await page.getByLabel("Dataset kimliği").fill(randomUUID());
  await expect(page.getByLabel("Ürün kimliği")).toHaveValue("");
  await expect(page.getByLabel("Model kimliği")).toHaveValue("");
  await expect(page.getByLabel(/Mali yıl başlangıcı/)).toHaveValue("");
  await page.reload();
  await expect(page.getByLabel(/Mali yıl başlangıcı/)).toHaveValue("2011");
  await page.getByRole("button", { name: "Tahmin oluştur" }).click();
  const product = page.getByRole("table", { name: "Aylık ürün gerçekleşen ve tahmini ciro (GBP)" });
  await expect(product.locator("tbody tr")).toHaveCount(24, { timeout: 15_000 });
  await capture("uc-07-product");
  const productUrl = page.url();
  await page.getByRole("link", { name: "Bu veri kümesinin kayıtlı tahminleri" }).click();
  await expect(page.getByLabel("Dataset filtresi")).toHaveValue(actualDataset);
  await page.getByLabel("Kapsam filtresi").selectOption("product");
  await page.getByRole("button", { name: "Filtrele" }).click();
  const saved = page.getByRole("row").filter({ hasText: "Ürün · 001" }).first();
  await expect(saved).toBeVisible();
  await capture("uc-09-saved");
  await saved.getByRole("link", { name: "Aç" }).click();
  expect(page.url()).toBe(productUrl);
  await page.goto("/saved-forecasts");
  await page.getByLabel("Kayıtlı tahmin kimliği").fill(url.split("/").at(-1)!);
  await page.getByRole("button", { name: "Aç", exact: true }).click();
  await expect(page).toHaveURL(url);
  await expect(rows).toHaveCount(24);
  expect(await rows.allTextContents()).toEqual(values);
});

test("keyboard navigation and narrow upload layout", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 720 });
  await page.goto("/upload");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Ana içeriğe geç" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("main")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Canonical satış CSV")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Metadata JSON")).toBeFocused();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
});


test("UC-04 trains and compares an eligible XGBoost candidate via the web", async ({ page, request }) => {
  const [header, ...sample] = csv.toString().trimEnd().split(/\r?\n/);
  const invoice = randomUUID();
  const rows = sample.flatMap((line, month) => Array.from({ length: 20 }, (_, id) => {
    const date = line.split(",", 1)[0];
    const price = 100 + month % 12 + id;
    const key = month * 20 + id + 2;
    return `${date},${invoice}-${key},P${id},,,1,${price},${price},Pooled test,${key},Synthetic`;
  }));
  const data = Buffer.from([header, ...rows, ""].join("\n"));
  const uploaded = await request.post("/api/v1/datasets/import", {
    multipart: {
      file: { name: "pooled.csv", mimeType: "text/csv", buffer: data },
      metadata: JSON.stringify({ ...metadata, canonical_sha256: createHash("sha256").update(data).digest("hex") }),
    },
  });
  expect(uploaded.status(), await uploaded.text()).toBe(201);
  const { dataset_id: dataset } = await uploaded.json();
  await page.goto("/training?dataset=" + dataset);
  await page.getByLabel("Tahmin kapsamı").selectOption("product");
  await page.getByLabel("Ürün kimliği").fill("P0");
  await page.getByLabel("Eğitim yöntemi").selectOption("xgboost");
  await page.getByRole("button", { name: "Model eğitimini başlat" }).click();
  await page.getByRole("link", { name: "Model değerlendirmesini aç" }).click({ timeout: 20_000 });
  const metrics = page.getByRole("table", { name: "XGBoost kapsam doğrulaması · 20 seri" });
  await expect(metrics.getByRole("rowheader", { name: "xgboost", exact: true })).toBeVisible();
  await expect(metrics.getByRole("rowheader", { name: "naive", exact: true })).toBeVisible();
  await expect(metrics.getByRole("rowheader", { name: "seasonal_naive", exact: true })).toBeVisible();
  await expect(page.getByText(/Karşılaştırmada seasonal_naive korundu/)).toBeVisible();
  await page.goBack();
  await page.getByRole("link", { name: "Mali yıl tahmini oluştur" }).click();
  await expect(page.getByLabel(/Mali yıl başlangıcı/)).toHaveValue("2011");
  await page.getByRole("button", { name: "Tahmin oluştur" }).click();
  await expect(page.getByRole("table", { name: "Aylık ürün gerçekleşen ve tahmini ciro (GBP)" })
    .locator("tbody tr")).toHaveCount(24, { timeout: 15_000 });
});
