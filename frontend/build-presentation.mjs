import { mkdir, writeFile } from "node:fs/promises";
import { build } from "vite";

const { output } = await build({
  configFile: false,
  build: {
    write: false, cssCodeSplit: false,
    rollupOptions: { input: "src/offline.tsx", output: { format: "iife", inlineDynamicImports: true } },
  },
});
const css = output.filter(file => file.type === "asset" && file.fileName.endsWith(".css")).map(file => file.source).join("\n");
const script = output.find(file => file.type === "chunk" && file.isEntry)?.code;
if (!css || !script) throw new Error("Sunum paketi eksik.");
await mkdir("../artifacts/presentation", { recursive: true });
await writeFile("../artifacts/presentation/Satis-Tahmini-Sunum.html", `<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Çok düzeyli satış tahmini</title><style>${css}</style></head>
<body><div id="root"></div><script>${script.replaceAll("</script", "<\\/script")}</script></body></html>`);
