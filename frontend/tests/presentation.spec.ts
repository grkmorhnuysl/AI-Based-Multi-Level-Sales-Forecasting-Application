import { expect, test } from "@playwright/test";

test.beforeEach(async ({page}) => {
  // Yalnızca veri kümesi yanıtlarını taklit et. Oturum sorgusu gerçek API üzerinden geçmeli.
  await page.route("**/api/v1/datasets/**", route => route.fulfill({json:{items:["company-demo","online-retail-ii"]}}));
  await page.goto("/?sunum=1");
  // İkinci sayfaya geçmeden önce oturum kontrolünün bitmesini ve rehberin açılmasını bekle.
  await expect(page.getByRole("complementary", { name: "Sunum rehberi" })).toBeVisible();
});

test("guided notes highlight controls, persist, and leave form selections intact",async({page})=>{
  await page.getByRole("button",{name:/Hazır veri setleri/}).click();
  await expect(page.locator(".ready-dataset").first()).toHaveClass(/guide-highlight/);
  await page.getByRole("link",{name:"Tahmin oluştur"}).click();
  await expect(page.getByRole("heading",{name:"İki farklı soru"})).toBeVisible();
  await page.reload();
  const annual=page.getByRole("radio",{name:/12 aylık/});
  await annual.check();
  await page.getByRole("button",{name:/Yıllık planlama/}).click();
  await expect(page.locator(".guide-highlight")).toHaveCount(1);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("complementary")).toHaveCount(0);
  await expect(annual).toBeChecked();
});

test("tour supports keys, direct steps and returning to the live page",async({page})=>{
  await page.getByText("Araştırma sonuçları ve slaytlar").click();
  await page.getByText("Slayt turunu başlat",{exact:false}).click();
  const deck=page.getByRole("dialog");
  await expect(deck).toBeVisible();
  await page.keyboard.press("ArrowRight");
  await expect(deck).toContainText("Satış kaydından tahmine");
  await page.keyboard.press("ArrowLeft");
  await expect(deck).toContainText("Gelecek 12 ayda");
  await deck.getByRole("button",{name:/Araştırma sonucu/}).click();
  await expect(deck).toContainText("%22,61");
  const colors = await deck.locator(".bar-pair").first().locator("i").evaluateAll(bars =>
    bars.map(bar => getComputedStyle(bar).backgroundColor));
  expect(new Set(colors).size).toBe(2);
  await page.keyboard.press("Escape");
  await expect(deck).not.toBeVisible();
  await expect(page.getByRole("complementary")).toBeVisible();
});

test("small screen, all slides and closed details",async({page})=>{
  await page.setViewportSize({width:375,height:760});
  await page.goto("/day21-revenue?dataset=demo");
  await page.getByRole("button",{name:/Ay ve başlangıç dosyası/}).click();
  await expect(page.locator(".month-update-format")).toHaveAttribute("open","");
  await expect(page.locator("body")).toHaveJSProperty("scrollWidth",375);
  await page.getByText("Araştırma sonuçları ve slaytlar").click();
  await page.getByRole("button",{name:/Slayt turunu/}).click();
  const deck=page.getByRole("dialog");
  for(let step=0;step<7;step++){
    expect(await deck.evaluate(e=>e.scrollWidth<=e.clientWidth)).toBeTruthy();
    await deck.getByRole("button",{name:step===6?"Uygulamaya dön":/İleri/}).click();
  }
  await expect(deck).not.toBeVisible();
});
