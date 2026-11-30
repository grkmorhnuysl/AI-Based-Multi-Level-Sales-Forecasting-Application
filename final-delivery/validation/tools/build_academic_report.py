"""Build the separate academic PDF from the report source and verified evidence."""

import argparse
import json
import re
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Flowable, Frame, KeepTogether, PageBreak, PageTemplate,
    Paragraph, Spacer, Table, TableStyle,
)

HERE = Path(__file__).resolve().parents[1]
PAGE_W, PAGE_H = A4
MARGIN = 49
WIDTH = PAGE_W - 2 * MARGIN
NAVY = colors.HexColor("#112940")
TEAL = colors.HexColor("#087368")
GRAY = colors.HexColor("#466275")
RULE = colors.HexColor("#D7E5E7")
PALE = colors.HexColor("#EDF6F5")
BLUE = colors.HexColor("#285181")
PURPLE = colors.HexColor("#624985")
OCHRE = colors.HexColor("#875021")
WHITE = colors.white
LABELS = {"company": "Şirket", "region": "İlçe", "product": "Ürün", "customer": "Mağaza"}


def fonts():
    import os
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    if (windows / "segoeui.ttf").exists():
        directory, names = windows, ("segoeui.ttf", "segoeuib.ttf")
    else:
        directory = Path("/usr/share/fonts/truetype/dejavu")
        names = ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf")
    for alias, font in zip(("Text", "Bold"), names, strict=True):
        pdfmetrics.registerFont(TTFont(alias, str(directory / font)))
    pdfmetrics.registerFontFamily("Text", normal="Text", bold="Bold", italic="Text", boldItalic="Bold")


def styles():
    return {
        "body": ParagraphStyle("Text", fontName="Text", fontSize=10.4, leading=15.8,
                               spaceAfter=9, textColor=NAVY, allowWidows=0, allowOrphans=0),
        "chapter": ParagraphStyle("Chapter", fontName="Bold", fontSize=16, leading=22,
                                  textColor=TEAL, spaceBefore=15, spaceAfter=8, keepWithNext=True),
        "cover": ParagraphStyle("Cover", fontName="Bold", fontSize=37, leading=43,
                                spaceAfter=22, textColor=NAVY),
        "cap": ParagraphStyle("Caption", fontName="Text", fontSize=8.4, leading=11.5,
                              spaceBefore=6, spaceAfter=12, textColor=GRAY),
        "contents": ParagraphStyle("Contents", fontName="Text", fontSize=10, leading=16,
                                   textColor=NAVY),
        "table_head": ParagraphStyle("TableHeader", fontName="Bold", fontSize=8.3,
                                     leading=11.5, textColor=WHITE),
        "table_body": ParagraphStyle("TableBody", fontName="Text", fontSize=8.8,
                                     leading=12.2, textColor=NAVY),
    }


def number(value, places=2):
    return f"{value:,.{places}f}".translate(str.maketrans(",.", ".,"))


def read_json(name):
    return json.loads((HERE / name).read_text(encoding="utf-8-sig"))


def markdown(text):
    text = re.sub("[–—]", "-", text)
    plain = escape(text)
    linked = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)",
        lambda m: f'<a href={quoteattr(m[2])} color="#087368">{m[1]}</a>',
        plain,
    )
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", linked)


def grid(headers, rows, widths, style):
    data = [[Paragraph(escape(str(x)), style["table_head"]) for x in headers]]
    data += [[Paragraph(escape(str(x)), style["table_body"]) for x in row] for row in rows]
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), (WHITE, PALE)),
        ("LINEBELOW", (0, 0), (-1, -1), 0.35, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


def label(d, x, y, text, size=10, color=NAVY, bold=False):
    d.add(String(x, y, text, fontName="Bold" if bold else "Text", fontSize=size,
                 fillColor=color))


def point(d, x, y, end, color=TEAL):
    d.add(Line(x, y, end, y, strokeColor=color, strokeWidth=1.5))
    sense = 1 if end > x else -1
    d.add(Polygon([end, y, end - sense * 6, y + 3.6, end - sense * 6, y - 3.6],
                  strokeColor=None, fillColor=color))


def architecture():
    d = Drawing(WIDTH, 110)
    for x, text, sub in (
        (0, "React", "Ekranlar ve polling"),
        (130, "FastAPI v1", "Doğrulama ve işler"),
        (260, "PostgreSQL", "Veri, model ve sonuç"),
        (390, "Worker", "Eğitim ve tahmin"),
    ):
        d.add(Rect(x, 49, 106, 50, rx=4, ry=4, fillColor=PALE, strokeColor=RULE))
        label(d, x + 9, 79, text, 11, bold=True)
        label(d, x + 9, 61, sub, 8)
    point(d, 108, 73, 127)
    point(d, 238, 73, 257)
    point(d, 386, 73, 369)
    label(d, 130, 24, "Online Retail II varsayılan", 9, GRAY)
    label(d, 260, 24, "Iowa ayrı opt-in profilidir", 9, GRAY)
    return d


def sequence():
    d = Drawing(WIDTH, 168)
    xs = (36, 168, 307, 462)
    for x, name in zip(xs, ("React", "FastAPI", "PostgreSQL", "Worker"), strict=True):
        label(d, x - 18, 148, name, 10, bold=True)
        d.add(Line(x, 137, x, 9, strokeColor=RULE, strokeDashArray=[4, 3]))
    for a, b, y, text in (
        (0, 1, 122, "POST tahmin"),
        (1, 2, 97, "Pending kaydı"),
        (3, 2, 72, "İşi al ve sonucu kalıcılaştır"),
        (0, 1, 47, "GET tahmin"),
        (1, 0, 22, "Kayıtlı nokta ve sürüm"),
    ):
        start, end = xs[a], xs[b]
        point(d, start, y, end)
        label(d, min(start, end) + 7, y + 6, text, 8.4, GRAY)
    return d


def stability(evidence):
    d = Drawing(WIDTH, 211)
    x0 = 53
    span = WIDTH - x0 - 32
    adjust = lambda score: 105 + score * 11.2
    for tick in (-4, 0, 4, 8):
        yy = adjust(tick)
        d.add(Line(x0, yy, x0 + span, yy, strokeColor=GRAY if tick == 0 else RULE,
                   strokeWidth=0.9))
        label(d, x0 - 27, yy - 4, str(tick), 8, GRAY)
    label(d, 5, 198, "WAPE kazanımı (yüzde puan)", 9, bold=True)
    label(d, WIDTH - 96, 34, "Geliştirme yılı", 8, GRAY)
    years = list(evidence["development"])
    for index, year in enumerate(years):
        xx = x0 + (index + 0.5) * span / len(years)
        label(d, xx - 14, 49, year, 9, GRAY)
    colors_by_scope = (TEAL, BLUE, PURPLE, OCHRE)
    for idx, (scope, name) in enumerate(LABELS.items()):
        path = []
        color = colors_by_scope[idx]
        for index, rows in enumerate(evidence["development"].values()):
            pair = rows[scope]
            x = x0 + (index + 0.5) * span / len(years)
            y = adjust(pair["reference"]["wape_percent"] - pair["model"]["wape_percent"])
            if path:
                d.add(Line(path[-1][0], path[-1][1], x, y, strokeColor=color, strokeWidth=1.7))
            d.add(Circle(x, y, 3, fillColor=color, strokeColor=None))
            path.append((x, y))
        label(d, 51 + idx * 98, 23, name, 9, color, bold=True)
    return d


class Screenshot(Flowable):
    """Place a legible viewport while keeping the original test PNG unchanged."""

    def __init__(self, path, viewport):
        super().__init__()
        self.source = ImageReader(str(path))
        self.native_width, self.native_height = self.source.getSize()
        self.left, top, right, self.bottom = viewport
        self.scale = min(WIDTH / (right - self.left), 330 / (self.bottom - top))
        self.width = (right - self.left) * self.scale
        self.height = (self.bottom - top) * self.scale
        self.hAlign = "CENTER"

    def draw(self):
        c = self.canv
        c.saveState()
        clip = c.beginPath()
        clip.rect(0, 0, self.width, self.height)
        c.clipPath(clip, stroke=0, fill=0)
        c.drawImage(
            self.source, -self.left * self.scale,
            -(self.native_height - self.bottom) * self.scale,
            width=self.native_width * self.scale, height=self.native_height * self.scale,
        )
        c.restoreState()


def figure(key, style, data):
    if key == "architecture":
        return architecture(), "Şekil 1. Özgün uygulama bileşenleri ve isteğe bağlı veri profili."
    if key == "er":
        table = grid(["Alan", "Çekirdek kayıt zinciri", "Iowa ek kayıt zinciri"], [
            ["Kaynak", "dataset → sale", "iowa_dataset → iowa_sale → iowa_month"],
            ["Model", "training_run → model_version → evaluation", "iowa_model + iowa_external_snapshot"],
            ["Sonuç", "forecast_run → forecast_point", "iowa_forecast → iowa_scenario"],
        ], [69, 214, WIDTH - 283], style)
        return table, "Tablo 1. ER ilişkilerinin uygulama şemasındaki özeti."
    if key == "sequence":
        return sequence(), "Şekil 2. Asenkron tahmin oluşturma ve saklanan sonucu okuma sırası."
    if key == "scores":
        actual = data["verified_reference_wape_percent"]
        rows = [
            ["2018 özgün, 12 ay", "%5,24", "%12,40", "%20,87", "%23,56"],
            ["2024 özgün, 12 ay", "%3,97", "%9,37", "%23,85", "%23,42"],
        ] + [[period, *(f"%{number(v[s])}" for s in LABELS)] for period, v in (
            ("2024 Aşama 5, 12 ay", actual["2024"]),
            ("2025 Ocak-Ağustos, 8 ay", actual["2025-01/08"]),
        )]
        return grid(["Iowa deney kaydı", *LABELS.values()], rows,
                    [169, 82, 82, 82, WIDTH - 415], style), (
            "Tablo 2. Ayrı protokol ve kohortlarla raporlanan WAPE. 2025 sekiz aydır."
        )
    if key == "stability":
        return stability(data), (
            "Şekil 3. Seasonal Naive WAPE eksi model WAPE. "
            "Pozitif değer seçilen yöntemin daha düşük hatasını gösterir."
        )
    if key == "sku":
        rows = []
        for period, scope in data["independent_test_historical"].items():
            for row in scope["product"]["selected_skus"]:
                rows.append([period, row["id"], number(row["wape_contribution_delta_pp"], 3),
                             number(row["bias_contribution_delta_pp"], 3),
                             number(row["delta_sse_usd2"] / 1e9)])
        return grid(
            ["Dönem", "SKU", "WAPE değişimine katkı (puan)", "Bias değişimine katkı (puan)",
             "SSE artışı (milyar USD²)"], rows, [88, 66, 115, 115, WIDTH - 384], style,
        ), "Tablo 3. Üç SKU'nun özgün kohort içindeki model eksi Seasonal Naive katkısı."
    if key in {"history", "forecast"}:
        viewport = (80, 565, 1200, 1370) if key == "history" else (75, 125, 1210, 960)
        image = Screenshot(HERE / "figures" / f"{key}.png", viewport)
        caption = (
            "Şekil 4. Canlı UC-03. Satış geçmişi filtreleri ve sonuç tablosu."
            if key == "history" else
            "Şekil 5. Canlı UC-05/10. PostgreSQL'den açılan şirket tahmini ve grafik."
        )
        return image, caption
    if key == "performance":
        transfer, runtime = (read_json(name) for name in ("multiyear-evidence.json", "runtime-evidence.json"))
        rows = [
            ["Doğrulanmış 2019 ve 2020 satırları", number(transfer["statistics"]["raw_rows"], 0)],
            ["Kabul edilen pozitif işlem", number(transfer["statistics"]["accepted_rows"], 0)],
            ["HTTP aktarımı / aylık toplulaştırma",
             number(transfer["import_http_seconds"]) + " sn / "
             + number(transfer["statistics"]["aggregation_seconds"]) + " sn"],
            ["Şirket aylık geçmiş sonucu", str(transfer["months_returned"]) + " ay"],
            ["Kayıtlı özgün tahmin GET p95, 100 çağrı",
             number(runtime["legacy_saved_get_p95_ms"]) + " ms"],
        ]
        return grid(["Native doğrulama", "Ölçüm"], rows, [300, WIDTH - 300], style), (
            "Tablo 4. Güncel çok yıllı ham aktarım ve aynı Windows ortamındaki ayrı saklı sonuç gecikmesi."
        )
    raise ValueError(key)


def page(canvas, document):
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.45)
    canvas.line(MARGIN, PAGE_H - 41, PAGE_W - MARGIN, PAGE_H - 41)
    canvas.line(MARGIN, 46, PAGE_W - MARGIN, 46)
    canvas.setFont("Text", 8.5)
    canvas.setFillColor(GRAY)
    canvas.drawString(MARGIN, PAGE_H - 32, "Çok Seviyeli Satış Tahmini")
    canvas.drawString(MARGIN, 31, "Işık Üniversitesi · Bitirme projesi · 30 Kasım 2026")
    canvas.drawRightString(PAGE_W - MARGIN, 31, str(document.page))


class Report(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name == "Chapter":
            title = flowable.getPlainText()
            key = "chapter-" + title.split(".", 1)[0]
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(title, key, level=0)


def build(output):
    fonts()
    style = styles()
    contents = (HERE / "ACADEMIC-FINAL-REPORT.md").read_text(encoding="utf-8")
    sections = re.findall(r"^## (.+)$", contents, re.M)
    if len(sections) != 32:
        raise ValueError("Expected 32 required numbered sections")
    data = read_json("scientific-evidence.json")
    report = Report(str(output), pagesize=A4, title="AI-Based Multi-Level Sales Forecasting Application",
                    author="Bitirme projesi ekibi", allowSplitting=True)
    frame = Frame(MARGIN, 59, WIDTH, PAGE_H - 114, leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0)
    report.addPageTemplates(PageTemplate(id="Report", frames=[frame], onPage=page))
    story = [
        Spacer(1, 105),
        Paragraph("IŞIK ÜNİVERSİTESİ · BİTİRME PROJESİ", style["cap"]),
        Paragraph("AI-Based Multi-Level<br/>Sales Forecasting<br/>Application", style["cover"]),
        Paragraph("Akademik final raporu ve bilimsel güvenilirlik denetimi", style["body"]),
        Spacer(1, 61),
        Paragraph("30 Kasım 2026", style["body"]),
        Paragraph("Finalizasyon kapanışı · Ekip ve danışman incelemesi", style["cap"]),
        PageBreak(),
        Paragraph("İçindekiler", style["cover"]),
    ]
    items = [[Paragraph(markdown(h), style["contents"]) for h in (a, b)]
             for a, b in zip(sections[:16], sections[16:], strict=True)]
    menu = Table(items, colWidths=[WIDTH / 2] * 2, hAlign="LEFT")
    menu.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    story.extend([menu, PageBreak()])
    report_start = contents.index("## 1. Abstract")
    for block in re.split(r"\n\s*\n", contents[report_start:].strip()):
        if block.startswith("## "):
            story.append(Paragraph(markdown(block[3:]), style["chapter"]))
        elif block.startswith("!FIGURE "):
            artwork, caption = figure(block.split()[1], style, data)
            story.append(KeepTogether([artwork, Paragraph(markdown(caption), style["cap"])]))
        else:
            story.append(Paragraph(markdown(block), style["body"]))
    if output.exists():
        raise FileExistsError(output)
    report.build(story)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.output)
