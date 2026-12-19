# Aylık ürün cirosu · seçim dönemi hata incelemesi

24 Kasım 2026. Online Retail II üzerinde aylık XGBoost eğitimi ve kayıtlı satış arası / üç aylık ürün hatası düzeltmesi yeniden çalıştırıldı. Aralık 2010–Mayıs 2011 için 2.403 ürün × 6 ay = 14.418 benzersiz tahmin var. Sıfır satışlı ürün-aylar dahil. Seçim WAPE’si %51,9072; kayıtlı %51,91 yeniden üretildi. Toplam sapma yuvarlandığında %0,00. Ölçek katsayısı bu altı ayın toplamından öğrenildiği için bu sapma gelecekteki performansı ölçmez.

## Hatanın dağılımı

Katkı, grubun mutlak GBP hatasının altı ayın tüm gerçekleşen cirosuna oranıdır. Bir grubun hatası kusursuz giderilse kazanılabilecek en fazla WAPE puanını verir. Hacim ve satış düzeni aynı ürünleri iki farklı açıdan gösterir.

| Tahmin tarihinde bilinen satış düzeni | Ürün-ay | Katkı (puan) |
|---|---:|---:|
| Son üç ayın her birinde satış | 9.152 | 48,96 |
| Son iki ayda satış var, üç ayın tamamında yok | 2.509 | 2,24 |
| En az iki aydır satış yok | 2.757 | 0,70 |
| İlk gözlenen satış üç aydan daha yakın | 0 | 0,00 |

Kohort belirlenirken cirosu üst beşte birlik dilimdeki 481 ürün toplam 975.322 GBP mutlak hata üretti (37,62 puan). Diğer 1.922 ürünün katkısı 14,29 puan. %25 hedefine kalan 26,91 puanı kapatmak için yüksek hacimli ürünlerde de iyileşme gerekiyor.

| Ay | Mutlak hata (GBP) | Ay içi WAPE |
|---|---:|---:|
| Aralık 2010 | 392.857 | %53,36 |
| Ocak 2011 | 239.809 | %61,01 |
| Şubat 2011 | 150.673 | %48,63 |
| Mart 2011 | 188.377 | %44,59 |
| Nisan 2011 | 186.437 | %57,69 |
| Mayıs 2011 | 187.667 | %46,00 |

## Faturalarda görülen örnekler ve veri talebi

En büyük mutlak hatada DOT kodunun Aralık cirosu 37.475 GBP idi. Tahmin 19.125 GBP eksik kaldı. Ciro 54 faturaya yayıldı, en büyük fatura 1.902 GBP idi. Aynı ay 22086 kodunda tahmin 12.516 GBP fazla çıktı. Nisan ayında 21108 kodunun 6.626 GBP cirosunun 6.539 GBP’si tek faturadaydı ve tahmin 6.455 GBP eksik kaldı. Tüm dönemde tek faturanın ürünün aylık cirosunun en az yarısını oluşturduğu eksik tahminlerin katkısı yalnızca 6,25 puandı. Bu sonuçlar geçmiş faturaların dağılımını gösterir; siparişlerin önceden bilinebildiğini göstermez.

**Öncelikli veri talebi:** Veri sahibinden, özellikle düzenli satılan yüksek cirolu ürünler için, her ay başında açık olan siparişlerin tarihsel dökümü istenecek. Ürün kodu, sipariş oluşturma zamanı, o tarihte beklenen faturalama ayı, kalan adet ve GBP tutarı ile tarih damgalı iptal/değişiklikler gerekli. Müşteri kimliği gerekmiyor. Aynı teslimde, seçim ve önceki kontrollerle örtüşmeyen ayların gerçekleşen pozitif satış cirosu ayrı tutulmalı. Çalışma alanındaki satış dosyasında fatura tarihi var; siparişin tahmin tarihinde açık olduğunu gösterecek kayıt yok.

**Deney kararı:** Döküm geldiğinde önce ay başında bilinen siparişlerin sonraki cironun ne kadarını kapsadığını ölç. Yeterli kapsama sahip ürünlerde açık tutarı ve kalan satış tahminini birleştiren adayı, aynı aylarda sipariş özelliği kapalı sürüm ve mevcut referansla karşılaştır. Bu deney için sipariş geçmişi, bağımsız kabul için yeni ürün/GBP dönemi bekleniyor.

## Tekrar üretim

Depo kökünde, çıktı yolu henüz mevcut değilken:

~~~powershell
$env:PYTHONPATH='backend'
backend/.venv/Scripts/python.exe -m app.buyer_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json backend/app/experiment-v1.json --rolling --selection-errors artifacts/evaluations/selection-errors.csv
backend/.venv/Scripts/python.exe scripts/summarize_selection_errors.py artifacts/evaluations/selection-errors.csv data/canonical/online_retail_II.csv
~~~

CSV en büyük mutlak hatadan en küçüğe sıralıdır. Tutar alanlarında 10.000 birim = 1 GBP; işaretli hata tahmin eksi gerçekleşendir. [Uygulama planı](../AYLIK_URUN_HATA_AZALTMA_PLANI.md)
