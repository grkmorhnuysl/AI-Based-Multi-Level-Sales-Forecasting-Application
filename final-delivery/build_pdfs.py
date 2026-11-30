"""Build the final Turkish report and A2 poster with ReportLab."""

import argparse
import os
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A2, A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


NAVY = HexColor("#112940")
TEAL = HexColor("#006E65")
GRAY = HexColor("#38566A")
LITE = HexColor("#D6E7EA")
HISTORY = (
    ("2018 özgün test", "5,24", "12,40", "20,87", "23,56"),
    ("2024 özgün test", "3,97", "9,37", "23,85", "23,42"),
    ("2024 aşama 5", "4,76", "10,86", "24,40", "23,21"),
    ("2025 Ocak–Ağustos", "5,98", "9,69", "25,06", "22,27"),
)
TITLE = "Çok Seviyeli Satış Tahmini"


def setup_fonts():
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    system = Path("/usr/share/fonts/truetype/dejavu")
    if (windows / "segoeui.ttf").is_file():
        regular, bold = windows / "segoeui.ttf", windows / "segoeuib.ttf"
    else:
        regular, bold = system / "DejaVuSans.ttf", system / "DejaVuSans-Bold.ttf"
    pdfmetrics.registerFont(TTFont("Text", str(regular)))
    pdfmetrics.registerFont(TTFont("Bold", str(bold)))


def line(pdf, x, y, text, size=11, font="Text", color=NAVY):
    pdf.setFont(font, size)
    pdf.setFillColor(color)
    pdf.drawString(x, y, text)


def wrap(pdf, x, y, width, text, size=11, color=GRAY):
    style = ParagraphStyle("body", fontName="Text", fontSize=size, leading=size * 1.47, textColor=color)
    par = Paragraph(text, style)
    _, height = par.wrap(width, 720)
    par.drawOn(pdf, x, y - height)
    return y - height - size * 0.85


def rules(pdf, x, y, width):
    pdf.setStrokeColor(LITE)
    pdf.setLineWidth(1)
    pdf.line(x, y, x + width, y)


def grid(pdf, x, y, width, size=10):
    height = size * 2.8
    starts = (0, 0.40, 0.55, 0.69, 0.83)
    for index, row in enumerate((("WAPE (%)", "Şirket", "Bölge", "Ürün", "Müşteri"), *HISTORY)):
        for start, value in zip(starts, row, strict=True):
            line(pdf, x + start * width, y, value, size, "Bold" if index == 0 else "Text", TEAL if index == 0 else NAVY)
        rules(pdf, x, y - size, width)
        y -= height
    return y


def report(path):
    pdf = canvas.Canvas(str(path), pagesize=A4)
    pdf.setTitle(TITLE + " | Final proje raporu")
    width, height = A4
    margin = 49
    content = width - 2 * margin

    def page(number, title, subtitle):
        line(pdf, margin, height - 53, TITLE, 10, "Bold", TEAL)
        rules(pdf, margin, height - 68, content)
        line(pdf, margin, height - 107, title, 24, "Bold")
        line(pdf, margin, height - 135, subtitle, 10, color=GRAY)
        rules(pdf, margin, 57, content)
        line(pdf, margin, 35, "Bitirme projesi · Ekip inceleme taslağı · 30 Kasım 2026", 8, color=GRAY)
        line(pdf, width - margin - 10, 35, str(number), 9, "Bold")
        return height - 169

    def section(y, title, paragraphs):
        line(pdf, margin, y, title, 13, "Bold", TEAL)
        for text in paragraphs:
            y = wrap(pdf, margin, y - 10, content, text)
        assert y > 75, f"Page overflow in {title}"
        return y - 15

    y = page(1, "Final proje raporu", "AI-Based Multi-Level Sales Forecasting Application")
    y = section(y, "Özet", [
        "Sistem tarihsel satışları doğrular, aylık satışları gösterir ve şirket, bölge, ürün ve müşteri düzeyinde kayıtlı ciro tahmini üretir. React arayüzü, FastAPI ve worker aynı PostgreSQL kayıtlarına dayanır.",
        "Online Retail II varsayılan e-ticaret profilidir. İsteğe bağlı Iowa profili Class E toptan satış için USD, Iowa ilçesi, SKU ve müşteri mağazası kullanır.",
    ])
    y = section(y, "Özgün akademik kapsam", [
        "İçe aktarma, temizleme, geçmiş ciro ve miktar, dört kapsamlı eğitim, baseline ve XGBoost değerlendirmesi, tahmin ve kalıcı kayıt özgün teslim işlevleridir. Geçmiş ekranında trend ve mevsimsellik özeti eklenmiştir.",
        "RAD ve SDD izleri teslim klasöründeki gereksinim matrisinde kaynak, kod, test ve açık noktalarla listelenir. Roller ve zamanlanmış yeniden eğitim ekip kararı bekleyen seçeneklerdir.",
    ])
    section(y, "Kapsam ve onay", [
        "Iowa, CatBoost, tahmin aralıkları, haricî veri ve senaryolar isteğe bağlı uzantıdır. Ekip ve danışman görüşü akademik kapsamın nihai biçimini belirler.",
    ])
    pdf.showPage()

    y = page(2, "Sistem ve veri akışı", "React → FastAPI → PostgreSQL ↔ Worker")
    y = section(y, "Veri profilleri ve giriş", [
        "Online Retail II para birimi GBP, coğrafyası ülkedir. Iowa para birimi USD, coğrafyası ilçe FIPS kodudur. Profil ve veri kayıtları kaynak, sürüm, hedef ve SHA-256 kökenini taşır.",
        "Iowa ZIP veya CSV girdisi geçici dosyaya akıtılır. Beklenen SHA-256, arşiv, şema, tarih ve işlem kimliği doğrulanır. PostgreSQL COPY ve işlem içi SQL toplulaştırma ile milyonlarca satır belleğe alınmadan işlenir.",
        "Çelişkili işlem kimliği ve 2025 Eylül–Aralık satırları tüm aktarımı geri alır. Pozitif hedef dışı işlemler ayrı sayılır. İlçe eşleşmesi bulunmayan işlemler şirket cirosunda kalır.",
    ])
    y = section(y, "Tahmin ve kalıcılık", [
        "Worker açık eğitim işini alır. Çıktı model kökeni, eğitim penceresi, özellik şeması ve içerik özetiyle saklanır. Kullanıcı tek bir sabit başlangıç için 1–12 aylık tahmini kaydeder. Güncelleme yeni başlangıç ve yeni çalışmadır.",
        "Geçmiş satış, kayıtlı tahmin, geliştirme metrikleri, model sürümü ve CSV dışa aktarımı arayüzde bulunur. Senaryolar temel tahmine bağlı ayrı kayıtlar üretir.",
    ])
    section(y, "Belirsizlik ve haricî kaynaklar", [
        "Yeterli tarihsel geliştirme penceresinde %80 ve %95 aralık kalibrasyonu yapılır. CPI gerçek zamanlı bilinirlik tarihiyle değerlendirilir. Uygun geçmiş bulunmadığında seasonal naive yedek yöntem olarak çalışabilir.",
    ])
    pdf.showPage()

    y = page(3, "Araştırma ve yöntemler", "Korunan bağımsız testlerin tarihsel kanıtı")
    y = grid(pdf, margin, y, content)
    y = section(y - 15, "Aşama 5 modelleri", [
        "Şirket için 24 aylık sönümlü reel düzey, ilçe ve ürün için 60 aylık takvimli CatBoost, müşteri için 60 aylık satış temelli CatBoost. Uygulama özgün yöntem işlevlerinden yararlanır.",
        "2025 Ocak–Ağustos veri kalitesi nedeniyle sınırlandırılmış sekiz aylık sabit başlangıç testidir. Ürün ciro kapsaması %93,35, müşteri ciro kapsaması %97,15. Müşteri WAPE’si seasonal naive karşısında yaklaşık %23,63 azalmıştır.",
    ])
    section(y, "Tekrar kullanım sınırları", [
        "2018, 2024 ve 2025’in ilk sekiz ayı görülmüş dönemlerdir. Yeni modellerin geliştirme metrikleri ayrı pencerelerden gelir. 2025’in son dört ayındaki 35.988 çelişkili fatura kimliği nedeniyle dönem karantinada kalır.",
        "Önceki araştırma raporu, deney sözleşmeleri ve mühürler korunur. Siyasi ve çevresel olaylar için senaryolar varsayımsaldır ve olaylara gerçekleşme olasılığı atanmaz.",
    ])
    pdf.showPage()

    y = page(4, "Doğrulama ve teslim", "Windows native · PostgreSQL 16 · Ayrı test veritabanı")
    y = section(y, "Gerçek veri testi", [
        "2024 Iowa arşivinin SHA-256 değeri doğrulandı. 2.590.975 satır okundu, 2.587.992 pozitif işlem aktarıldı. HTTP aktarımı 170,923 sn, aktarım içindeki aylık toplulaştırma 10,715 sn sürdü.",
        "Şirket seasonal naive modeli ve 12 aylık kayıtlı tahmin üretildi. Yerel kayıtlı sonuç API’si 40 çağrıda p95 102,54 ms, gerçek grafik açılışı 1.228 ms ölçüldü. Deney bir sistem performans ölçümüdür.",
        "2019–2023 geliştirme panelindeki 270.702 aylık gözlemle dört Aşama 5 yöntemi çalıştı. Ürün modeli 2.953 seriyi 3,13 saniyede eğitti.",
    ])
    y = section(y, "Ekip kurulumu", [
        "Final teslim klasöründe kurulum, kullanıcı ve demo kılavuzları, veri manifesti, test ve performans raporları, RAD ve SDD taslakları ve düzenlenebilir diyagramlar bulunur.",
        "Kilitler Python, Node.js ve isteğe bağlı araştırma bağımlılıklarını tanımlar. Ham arşivler Git dışında, manifestteki resmi ülke ve eyalet kaynaklarından sağlanır.",
    ])
    section(y, "Kalan doğrulamalar", [
        "Aynı arşivle ikinci koşuda API ve worker için 97,34 MiB, PostgreSQL süreç grubu için 373,73 MiB örneklenen tepe çalışma kümesi görüldü. Ölçüm yöntemleri performans raporundadır.",
        "Temiz Docker ve Linux çalıştırması ile çok yıllı ham arşivin tek yüklemesi açıktır. Akademik onay maddeleri final durum belgesindedir.",
    ])
    pdf.showPage()
    pdf.save()


def poster(path):
    width, height = landscape(A2)
    pdf = canvas.Canvas(str(path), pagesize=(width, height))
    pdf.setTitle(TITLE + " | Akademik poster")
    pdf.setFillColor(NAVY)
    pdf.rect(0, height - 155, width, 155, fill=1, stroke=0)
    line(pdf, 55, height - 79, TITLE, 53, "Bold", white)
    line(pdf, 59, height - 119, "Bitirme projesi · Dört düzeyde aylık ciro tahmini ve isteğe bağlı Iowa profili", 23, color=white)
    col = (width - 2 * 58 - 2 * 41) / 3
    xs = [58 + i * (col + 41) for i in range(3)]
    top = height - 215

    def block(x, y, title, paragraphs):
        line(pdf, x, y, title, 24, "Bold", TEAL)
        rules(pdf, x, y - 10, col)
        y -= 32
        for text in paragraphs:
            y = wrap(pdf, x, y, col, text, size=19)
        return y - 30

    y = block(xs[0], top, "Proje ve veri profilleri", [
        "Satış geçmişini doğrulayan, model eğiten ve bir başlangıçtan itibaren 1–12 aylık tahminleri saklayan uygulama.",
        "Online Retail II: GBP, ülke, ürün ve e-ticaret müşterisi.",
        "İsteğe bağlı Iowa: USD, ilçe FIPS, SKU ve Class E toptan satış mağazası.",
    ])
    block(xs[0], y, "Uygulama akışı", [
        "React → FastAPI → PostgreSQL",
        "Worker eğitim ve tahmini yürütür. Iowa verisi COPY ile alınır ve aylık toplulaştırılır.",
        "Metrikler, sürüm, %80 ve %95 aralıklar ve senaryo karşılaştırmaları arayüzden açılır.",
    ])
    line(pdf, xs[1], top, "Tarihsel bağımsız testler", 24, "Bold", TEAL)
    y = grid(pdf, xs[1], top - 52, col, size=14)
    block(xs[1], y - 34, "2025 Ocak–Ağustos", [
        "Sekiz aylık sınırlı testte ürün ciro kapsaması %93,35, mağaza kapsaması %97,15.",
        "2025 Eylül–Aralık karantinada. Araştırma çıktıları ve mühürleri korunur.",
    ])
    y = block(xs[2], top, "Gerçek Iowa doğrulaması", [
        "2024 arşivinden 2.587.992 kabul edilen pozitif satış işlemi.",
        "170,9 sn HTTP aktarımı, bunun içinde 10,7 sn aylık toplulaştırma.",
        "40 yerel sonuç isteğinde p95 102,5 ms. Chrome’da gerçek geçmiş grafiği 1,23 sn.",
    ])
    block(xs[2], y, "Yöntem ve sınırlar", [
        "Seasonal naive ve mevcut XGBoost yolları korunur. İsteğe bağlı CatBoost ve reel düzey yöntemleri uygun tarihlerle çalışır.",
        "Belirsizlik aralıkları geliştirme geçmişine bağlıdır. Senaryolar koşullu varsayımlardır.",
        "Gerçek 60 aylık geliştirme panelinde dört Aşama 5 modeli tamamlandı. Docker/Linux koşusu açık.",
    ])
    rules(pdf, 58, 65, width - 116)
    line(pdf, 58, 39, "Kaynaklar  ·  Proje gereksinimleri, Aşama 5 mühürlü sonuçları ve finalizasyon yerel performans kaydı", 15, color=GRAY)
    pdf.showPage()
    pdf.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    setup_fonts()
    report(args.output / "FINAL-PROJECT-REPORT.pdf")
    poster(args.output / "POSTER.pdf")
