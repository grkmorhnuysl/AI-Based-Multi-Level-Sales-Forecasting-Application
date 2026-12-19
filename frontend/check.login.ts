import { request, type FullConfig } from "@playwright/test";
import { rm } from "node:fs/promises";

/** Eski sayfa testleri için gerçek API oturumu aç. Geçici çerezi test bitince kaldır. */
export default async function setup(config: FullConfig) {
  const baseURL = config.projects[0].use.baseURL;
  if (!baseURL || !["localhost", "127.0.0.1"].includes(new URL(baseURL).hostname)) {
    throw new Error("Bu yapılandırma yerel test sunucusu içindir.");
  }
  const api = await request.newContext({ baseURL });
  const path = "../.pytest_cache/login.json";
  try {
    const response = await api.post("/api/v1/auth/login", {
      data: { email: "analist@example.com", password: "Demo2026!" },
    });
    if (!response.ok()) throw new Error(await response.text());
    await api.storageState({ path });
  } finally {
    await api.dispose();
  }
  return () => rm(path, { force: true });
}
