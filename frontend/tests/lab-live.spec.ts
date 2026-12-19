import { expect, test } from "@playwright/test";

test("synthetic preview opens saved history and reuses the same dataset", async ({ page }) => {
  await page.goto("/");
  await page.getByText("analist@example.com", {exact:false}).click();
  await page.locator(".lab-link").click();
  await expect(page.locator(".score")).toHaveCount(10);
  const save = async () => {
    await page.getByRole("button", {name:/Veriyi kaydet/}).click();
    await expect(page).toHaveURL(/history\?dataset=/);
    await expect(page.locator("main dl.summary dd").nth(1)).toHaveText("60");
    return page.url();
  };
  const first = await save();
  await page.goto("/synthetic");
  expect(await save()).toBe(first);
  await page.getByText(/Çıkış yap/).click();
  await expect(page.getByText("Yeni hesap oluştur")).toBeVisible();
});

