import { expect, test } from "@playwright/test";
import { createHash } from "node:crypto";

test("upload, compare, forecast, reopen and monitor an AutoML run", async ({ page }) => {
  const months = Array.from({ length: 99 }, (_, i) =>
    new Date(Date.UTC(2012, i, 1)).toISOString().slice(0, 7));
  const upload = async (n: number) => {
    const file = Buffer.from("sale_date,invoice_no,product_id,customer_id,country,quantity,unit_price,revenue,source_sheet,source_row,description\n" +
      months.slice(0,n).map((m,i) => {
        const price = i < 96 ? 100+i : 800;
        return [m+"-01","I"+i,"SKU","A","UK",1,price,price,"AutoML",i+2,"test"].join(",");
      }).join("\n")+"\n");
    const meta = {
      schema_version:"1", policy_version:"positive-sales-gbp-v1", currency:"GBP",
      canonical_sha256:createHash("sha256").update(file).digest("hex"),
      date_convention:"source-local-calendar-date",source:{kind:"synthetic",series_source_id:"live-auto"},
      coverage:{complete_months:months.slice(0,n), partial_months:[], unknown_months:[]}
    };
    await page.goto("/upload");
    await page.locator("[name=file]").setInputFiles({name:"sales.csv", mimeType:"text/csv", buffer:file});
    await page.locator("[name=metadata]").setInputFiles({name:"meta.json", mimeType:"application/json", buffer:Buffer.from(JSON.stringify(meta))});
    await page.getByRole("button",{name:"Veriyi içe aktar"}).click();
    await page.getByRole("link",{name:/Satış geçmişini aç|Mevcut veriyi aç/}).click();
    await expect(page.getByRole("heading",{name:"Veri kalitesi"})).toBeVisible();
    return new URL(page.url()).searchParams.get("dataset");
  };
  await upload(96);
  await page.getByRole("link",{name:"AutoML ile karşılaştır"}).click();
  await expect(page.locator("select[name=mode]")).toHaveValue("auto");
  await page.getByRole("button",{name:"Tahmini hazırla"}).click();
  await page.getByRole("link",{name:"Model değerlendirmesini aç"}).click({timeout:15000});
  await expect(page.getByRole("heading",{name:"Model karşılaştırması"})).toBeVisible();
  await page.getByRole("button",{name:/^RMSE/}).click();
  await page.goBack();
  await page.getByRole("link",{name:"12 aylık tahmini aç"}).click();
  await expect(page.locator(".forecast-total")).toBeVisible({timeout:15000});
  const forecast = new URL(page.url()).pathname;
  await page.getByRole("link",{name:"Bu veri kümesinin kayıtlı tahminleri"}).click();
  await page.locator('a[href="'+forecast+'"]').first().click();
  await expect(page.locator(".forecast-total")).toBeVisible();
  const newer = await upload(99);
  await expect(page.getByRole("link",{name:"Yeni verilerle eğitimi incele"}).first()).toBeVisible();
  const response = await page.request.get("/api/v1/forecasts/"+forecast.split("/").pop()+"/monitor?dataset_id="+newer);
  expect(await response.json()).toMatchObject({months:3,retrain:true});
});
