import { expect, test } from "@playwright/test";

test("new account can compare two scenarios and switch from units to revenue", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Yeni hesap oluştur").click();
  await page.locator('[name="email"]').fill("preview-" + crypto.randomUUID() + "@example.com");
  await page.locator('[name="password"]').fill(crypto.randomUUID());
  await page.getByRole("button", { name: "Kayıt ol", exact: true }).click();

  await page.locator(".lab-link").click();
  const bars = page.locator(".bars > div");
  await expect(bars).toHaveCount(60);
  await expect(page.locator(".score")).toHaveCount(10);
  const first = await bars.first().getAttribute("title");
  await page.getByLabel("Hedef", { exact: true }).selectOption("revenue");
  await expect(bars.first()).not.toHaveAttribute("title", first!);

  await page.getByText(/Bu sonucu sabitle/).click();
  const result = page.waitForResponse(response =>
    response.url().endsWith("/api/v1/synthetic") && response.ok()
  );
  await page.getByRole("button", { name: "Seyrek", exact: true }).click();
  await result;
  await expect(page.locator(".score span")).toHaveCount(20);
  await page.getByText(/Çıkış yap/).click();
  await expect(page.getByText("Yeni hesap oluştur")).toBeVisible();
});
