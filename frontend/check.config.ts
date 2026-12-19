/** Yerel uçtan uca testler. Giriş ekranını sınayanlar temiz bir tarayıcıyla başlar. */
import config from "./playwright.config";

const publicTests = /(?:lab-live|account-preview)\.spec\.ts$/;

export default {
  ...config,
  globalSetup: "./check.login.ts",
  projects: [
    { name: "public", testMatch: publicTests },
    {
      name: "authenticated",
      testIgnore: publicTests,
      use: { storageState: "../.pytest_cache/login.json" },
    },
  ],
};
