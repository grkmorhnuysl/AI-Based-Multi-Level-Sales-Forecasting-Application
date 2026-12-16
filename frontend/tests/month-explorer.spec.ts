import { test, expect } from "@playwright/test";

test("opens a real demo run and explores individual months and validation years", async ({page}, info) => {
  await page.goto("/");
  await page.getByRole("button", {name:"Örnek tahmini aç"}).click();
  const explorer = page.locator(".mx");
  await expect(explorer.locator(".mx-stats")).toContainText("WAPE",{timeout:20000});
  await expect(explorer.locator(".mx-stats strong")).toHaveCount(4);
  const detail = explorer.locator(".mx-focus");
  await expect(detail).toContainText("Ocak 2024");
  await explorer.getByRole("button",{name:"Mart 2024"}).click();
  await expect(detail).toContainText("Mart 2024");
  await explorer.getByRole("button",{name:"Sonraki ay"}).click();
  await expect(detail).toContainText("Nisan 2024");
  await explorer.getByLabel("İncelenen dönem").selectOption("2021-12");
  await expect(detail).toContainText("Nisan 2022");
  await expect(detail).toContainText("Mutlak hata oranı");
  const id = page.url().split("/").pop();
  const run = await (await page.request.get("/api/v1/forecast-runs/"+id)).json();
  const {automl} = await (await page.request.get("/api/v1/models/"+run.model_id+"/evaluation")).json();
  const result = automl.results[automl.selected];
  const pairs = result.folds.flatMap((f:{actual:number[];predicted:number[]}) =>
    f.actual.map((v,i)=>Math.abs(v-f.predicted[i])<=v*0.1));
  await expect(explorer.locator(".mx-hits")).toContainText(pairs.length+" ayın "+pairs.filter(Boolean).length+" tanesinde");
  await expect(explorer.locator("figcaption")).toContainText("2022-01");
  const april = result.folds.find((fold:{origin:string})=>fold.origin==="2021-12");
  const money = new Intl.NumberFormat("tr-TR",{style:"currency",currency:"GBP"});
  await expect(detail).toContainText(money.format(april.actual[3]));
  await expect(detail).toContainText(money.format(april.predicted[3]));
  await explorer.screenshot({path:info.outputPath("months.png")});
  await page.setViewportSize({width:375,height:812});
  await explorer.getByLabel("İncelenen dönem").selectOption("2022-12");
  await explorer.getByRole("button",{name:"Aralık 2023"}).click();
  await expect(detail).toContainText("Aralık 2023");
  await expect(explorer.getByRole("button",{name:"Sonraki ay"})).toBeDisabled();
  expect(await explorer.evaluate(el=>el.scrollWidth <= el.clientWidth+1)).toBe(true);
  await explorer.screenshot({path:info.outputPath("mobile.png")});
});
