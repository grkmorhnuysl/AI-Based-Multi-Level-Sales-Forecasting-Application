// Build the editable PowerPoint with the bundled Artifact Tool.
import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";

const [moduleDir, skillDir, python, output, scratch] = process.argv.slice(2);
if (!scratch) throw new Error("Supply module, skill, Python, output and scratch paths");
process.env.RUNTIME_NODE_MODULES ??= moduleDir;
const found = path.join(moduleDir, "@oai", "artifact-tool", "package.json");
const pkg = JSON.parse(await fs.readFile(found, "utf8"));
const entry = pkg.exports["."]?.import ?? pkg.exports["."] ?? pkg.module ?? pkg.main;
const { Presentation, PresentationFile } = await import(pathToFileURL(path.resolve(path.dirname(found), entry)));

const font = "Segoe UI";
const navy = "#112940";
const teal = "#006E65";
const muted = "#38566A";
const paper = "#F7FAFA";
const white = "#FFFFFF";
const rule = "#D6E7EA";
const noLine = { fill: "none", width: 0 };
const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });

function box(slide, x, y, w, h, fill) {
  return slide.shapes.add({
    geometry: "rect", position: { left: x, top: y, width: w, height: h },
    fill, line: noLine,
  });
}

function txt(slide, x, y, w, h, value, size, color = navy, bold = false) {
  const shape = slide.shapes.add({
    geometry: "textbox", position: { left: x, top: y, width: w, height: h },
    fill: "none", line: noLine,
  });
  shape.text = value;
  shape.text.style = { typeface: font, fontSize: size, color, bold, insets: 0, verticalAlignment: "middle" };
  return shape;
}

function page(title, notes) {
  const slide = deck.slides.add();
  slide.background.fill = paper;
  txt(slide, 80, 52, 1120, 72, title, 49, navy, true);
  box(slide, 80, 137, 1120, 2, rule);
  slide.speakerNotes.text = notes;
  return slide;
}

function topic(slide, y, title, body, x = 80, w = 1100) {
  txt(slide, x, y, w, 47, title, 29, teal, true);
  txt(slide, x, y + 47, w, 70, body, 25, muted);
}

const cover = deck.slides.add();
cover.background.fill = navy;
box(cover, 85, 148, 6, 345, "#16A89A");
txt(cover, 123, 160, 1070, 174, "Çok Seviyeli\nSatış Tahmini", 73, white, true);
txt(cover, 126, 365, 1050, 68, "Şirket, bölge, ürün ve müşteri için kayıtlı ciro tahminleri", 32, "#CCE7E7");
txt(cover, 126, 507, 950, 47, "Bitirme projesi · Final entegrasyon taslağı", 24, white);
cover.speakerNotes.text = "Özgün materyaller: docs/delivery/rapor.pdf ve docs/delivery/sunum.pptx.";

const profiles = page("İki veri profili, dört tahmin düzeyi", "Kaynaklar: final-delivery/DATASET-MANIFEST.md ve docs/reproducibility/datasets.json.");
topic(profiles, 183, "Online Retail II · GBP", "Ülke, ürün ve e-ticaret müşterisi. Varsayılan uygulama profili.");
topic(profiles, 321, "Iowa Liquor Sales · USD", "İlçe FIPS, SKU ve Class E lisanslı mağaza. İsteğe bağlı profil.");
topic(profiles, 459, "Ortak kullanıcı akışı", "Geçmiş satış → model eğitimi → 1–12 aylık tahmin → kayıt ve grafik.");

const pipeline = page("Veriden kayıtlı tahmine", "Kaynaklar: final-delivery/SDD-DRAFT.md ve docs/contracts/iowa-api-v1.md.");
for (const [index, name] of ["Veri aktarımı", "PostgreSQL", "Worker", "React"].entries()) {
  const x = 80 + index * 288;
  box(pipeline, x, 222, 252, 95, index % 2 ? teal : navy);
  txt(pipeline, x + 18, 236, 215, 64, name, 30, white, true);
  if (index < 3) txt(pipeline, x + 257, 240, 29, 57, "→", 25, teal, true);
}
topic(pipeline, 360, "Iowa aktarımı", "SHA-256, işlem kimliği ve karantina doğrulaması. PostgreSQL COPY ile toplu yazım.");
topic(pipeline, 500, "Sonuç kaydı", "Sabit başlangıç, veri ve model hash’i, eğitim dönemi, para birimi ve seri kimliği.");

const research = page("Mühürlü araştırma sonuçları", "Kaynaklar: Aşama 5 sonuçları ve tarihsel araştırma PDF’si. 2025 kayıtları yalnızca Ocak–Ağustos.");
const values = [
  ["WAPE (%)", "Şirket", "Bölge", "Ürün", "Müşteri"],
  ["2018 özgün test", "5,24", "12,40", "20,87", "23,56"],
  ["2024 özgün test", "3,97", "9,37", "23,85", "23,42"],
  ["2024 aşama 5", "4,76", "10,86", "24,40", "23,21"],
  ["2025 Ocak–Ağustos", "5,98", "9,69", "25,06", "22,27"],
];
const offsets = [0, 410, 584, 760, 935];
for (const [row, cells] of values.entries()) {
  const y = 177 + row * 67;
  if (row === 0) box(research, 80, y, 1120, 59, navy);
  else box(research, 80, y + 58, 1120, 1, rule);
  for (const [col, cell] of cells.entries()) {
    txt(research, 98 + offsets[col], y + 6, col ? 150 : 360, 48, cell, 24, row ? navy : white, row === 0);
  }
}
txt(research, 80, 554, 1110, 66,
  "2025 ilk sekiz ay: ürün ciro kapsaması %93,35 · mağaza kapsaması %97,15.\n2025 Eylül–Aralık verileri karantinada.", 23, muted);

const methods = page("Model, belirsizlik ve senaryo", "Kaynaklar: backend/app/iowa_models.py ve final-delivery/USER-GUIDE.md.");
topic(methods, 174, "Yöntemler", "Naive, seasonal naive, mevcut XGBoost ve kapsama göre isteğe bağlı Aşama 5 yöntemi.");
topic(methods, 310, "Aşama 5", "Şirket için 24 aylık reel düzey. İlçe, ürün ve mağaza için 60 aylık CatBoost.");
topic(methods, 446, "Yeterli geliştirme verisi varsa", "%80 ve %95 tahmin aralıkları. Senaryolar bağımsız ve koşullu varsayımlardır.");

const verified = page("Gerçek Iowa aktarımı doğrulandı", "Kaynak: final-delivery/PERFORMANCE-REPORT.md. 2024 arşivi kullanıldı. Yeni bağımsız test yapılmadı.");
for (const [index, [n, l]] of [
  ["2.587.992", "kabul edilen işlem"],
  ["170,9 sn", "HTTP aktarım ve doğrulama"],
  ["102,5 ms", "40 sonuç isteğinde p95"],
].entries()) {
  const x = 80 + index * 385;
  txt(verified, x, 207, 367, 85, n, 54, teal, true);
  txt(verified, x, 301, 365, 58, l, 23, muted);
}
topic(verified, 413, "60 aylık gerçek geliştirme paneli", "270.702 gözlem. Dört Aşama 5 modeli, ürün CatBoost’u 2.953 seri ve 3,13 sn.");

const demo = page("Demo ve ekip incelemesi", "Kaynaklar: final-delivery/DEMO-GUIDE.md, final-delivery/TEST-REPORT.md ve docs/finalization/DECISIONS.md.");
topic(demo, 174, "Canlı akış", "Profil ve seri seç → model eğit → tahmini kaydet → grafiği aç → CSV indir.");
topic(demo, 310, "Teslim paketi", "Kurulum, RAD/SDD taslakları, izlenebilirlik, test, performans ve düzenlenebilir diyagramlar.");
topic(demo, 446, "Kalan onay ve doğrulamalar", "Akademik kapsam, Docker/Linux koşusu ve çok yıllı ham arşiv aktarımı.");

await fs.mkdir(scratch, { recursive: true });
for (const [index, slide] of deck.slides.items.entries()) {
  const png = await deck.export({ slide, format: "png", scale: 1 });
  await fs.writeFile(path.join(scratch, "slide-" + (index + 1) + ".png"), new Uint8Array(await png.arrayBuffer()));
}
const draft = path.join(scratch, "candidate.pptx");
await (await PresentationFile.exportPptx(deck)).save(draft);
const { finalizePresentation } = await import(pathToFileURL(path.join(skillDir, "container_tools", "artifact_tool_utils.mjs")));
await finalizePresentation({
  workspaceDir: path.dirname(path.dirname(output)),
  candidatePath: draft,
  finalPath: output,
  pythonExecutable: python,
  explicitTotalSlideCount: 7,
  integrityValidatorPath: path.join(skillDir, "container_tools", "inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(skillDir, "container_tools", "inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--validate-heading-fit"],
  fontPolicy: { basis: "design", families: [font] },
  verifyArtifactToolImport: true,
  receiptPath: path.join(scratch, "presentation.validation.json"),
});
