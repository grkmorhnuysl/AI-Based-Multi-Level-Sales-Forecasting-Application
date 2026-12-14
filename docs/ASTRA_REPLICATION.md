# IA-FWD-03 · Ham kayıtlardan bağımsız puanlama

13 Aralık 2026 · Iowa toptan siparişleri, sabit 2.166 ürün, aylık net USD. [Önceden belirlenen üç yıllık değerlendirme](ASTRA_FORWARD_PROTOCOL.md) için ham arşivlerden yeniden hesaplanan değerler kayıtlı sonuçlarla yuvarlama hassasiyetinde eşleşti. **Ortalama WAPE %22,61, üç yılın üçünde de %30 sınırı sağlandı.** Burada dondurulmuş tahminleri bağımsız olarak puanladım. Modeli yeniden eğitmedim veya yeni test yılı açmadım.

## Hesap denetimi

Kaynak olarak yalnız `data/raw/iowa/{2018,2019,2020}.zip` dosyalarını kullandım. Projenin okuma ve ölçüm fonksiyonlarını çağırmadan pandas ile CSV parçalarını birleştirdim. Ürün, mağaza ve fatura kodlarını metin olarak korudum. Bu üç kimlikte, sipariş tarihi, şişe sayısı veya satış tutarında boş alan bulmadım. Tüm tarihler dosya yılına ait. Yılların her birinde 12 ay, ayda 19–24 farklı sipariş günü gözlendi.

| Yıl | Ham satır | Tekil invoice_id | Kayıtsız ürün-ay | Sabit ürünlerin ciro payı |
|---|---:|---:|---:|---:|
| 2018 | 2.355.558 | 2.355.558 | 12.139 | %83,35 |
| 2019 | 2.380.345 | 2.380.345 | 12.583 | %79,69 |
| 2020 | 3.030.775 | 2.614.365 | 12.992 | %74,70 |

2020’de tekrarlanan kimliklerin altı alanı da eşleşti. Yalnız bu yıl için aynı `invoice_id` başına ilk kaydı tutarak 416.410 fazla satırı çıkardım. Bağımsız hesapta türetilmiş ZIP kullanılmadı. [Asıl temizleme betiği](../scripts/astra_verify_export.py) ayrıca tüm ham satırın SHA-256 değerini karşılaştırıyor. Tekilleştirme tahminler dondurulduktan sonra uygulandığı için veri düzeltmesi olarak kayda geçmelidir.

Tutarların cent hassasiyetini kontrol edip tamsayı cent toplamlarını ürün ve ay bazında hesapladım. Her yılı kilitli ürün sırasına getirip satırsız ürün-ayları önceden belirlenmiş sipariş defteri varsayımıyla sıfır aldım. Sonuçlar üç kayıtlı gerçekleşme matrisiyle 0,0000001 USD toleransında eşleşti. Her yıl 25.992, toplam 77.976 ürün-ayın tamamını kullandım.

## Sonuçlar

Her Ocak önceki Aralık sonuna kadar olan verilerle 12 aylık tek tahmin üretilmiş. Karşılaştırıcı geçen yılın aynı ayı. MAE ve RMSE birimi ürün-ay başına USD. Bias pozitifse fazla tahmin anlamına gelir.

| Yıl | Model | WAPE % | Bias % | MAE | RMSE | MASE | RMSSE |
|---|---|---:|---:|---:|---:|---:|---:|
| 2018 | Mevsimsel | 20,683 | −2,918 | 2.216,82 | 11.416,63 | 0,647 | 0,621 |
| 2018 | local | 19,268 | −3,899 | 2.065,17 | 11.277,04 | 0,563 | 0,528 |
| 2019 | Mevsimsel | 22,449 | +0,109 | 2.403,51 | 13.642,98 | 0,639 | 0,610 |
| 2019 | local | 19,893 | −0,959 | 2.129,88 | 11.926,60 | 0,556 | 0,524 |
| 2020 | Mevsimsel | 31,218 | −6,088 | 3.558,98 | 19.411,85 | 0,878 | 0,804 |
| 2020 | local | 28,671 | −7,160 | 3.268,68 | 18.048,28 | 0,800 | 0,726 |

MASE ve RMSSE için yalnız her başlangıçtan önceki 12 gecikmeli aylık farklardan ürün bazlı ölçek hesapladım. Her yıl tüm ürünlerde ölçek pozitif. RMSSE ürün başına karekök alındıktan sonra ortalandı.

| Ölçüt | Mevsimsel | local |
|---|---:|---:|
| Eşit ağırlıklı yıllık WAPE ortalaması | %24,783 | %22,611 |
| Yıllık WAPE standart sapması (ddof=0) | 4,607 puan | 4,293 puan |
| Birleşik WAPE | %24,918 | %22,738 |
| Birleşik bias | −%3,032 | −%4,073 |
| Birleşik MAE | 2.726,43 | 2.487,91 |
| Birleşik RMSE | 15.201,87 | 14.084,93 |
| 1–3 / 4–6 / 7–12. aylar birleşik WAPE % | 21,18 / 27,98 / 24,95 | 18,82 / 25,38 / 23,05 |

MAE yıllara göre %6,84, %11,38 ve %8,16, birleşik olarak **%8,75 azaldı**. Birleşik RMSE 1.116,93 USD düştü. Önceki 12 aylık cirosu en yüksek 434 ürünün MAE’si %8,10, aynı geçmişte en fazla altı pozitif ayı olan ürünlerin MAE’si %28,93 azaldı. Mutlak bias her yıl arttı. 2020’de ideal %25 WAPE ve %5 mutlak bias sınırları aşıldı.

Üç yılı birlikte tutarak 2.166 ürün yolundan iadeli ve iki model için eşleştirilmiş 2.000 örnek aldım (NumPy, tohum 42). Örnek başına üç yıllık WAPE farkı ortalamasının %2,5 ve %97,5 yüzdelikleri **−2,495 ve −1,895 puan**. Bu aralık ürün bileşimine duyarlılığı ölçer. Ortak zaman şoklarını veya ürünler arası bağımlılığı kapsamaz. Üç ayrık yıl zamansal genelleme için sınırlı kanıt sunar.

## Kilit ve ufuk

Yerel kayıt yolu `artifacts/evaluations/astra/iowa/fd75c880df1b6004/forward/`. Yıllık kilitlerdeki sırasıyla 35, 36 ve 37 dosya girdisinin SHA-256 değerleri doğrulandı. Önceki yılların paylaşılan dosyaları bu sayılara tekrar giriyor. Her tahmin 2.166 × 12 sonlu değerden oluşuyor. Geçmiş sırasıyla 72, 84 ve 96 aydan oluştu. Mevsimsel tahmin geçmişin son 12 ayına birebir eşit. 2019 ve 2020 geçmişleri önceki geçmiş ile yeniden hesaplanan önceki yıl gerçekleşmelerinin birleşimine eşit. [Tahmin kodunda](../scripts/astra_forward.py) hedef yıl eğitim girdileri arasında yok. Kilitler yerel bütünlük kanıtı sağlar. İmzalı dış zaman damgası bulunmadığından veriye daha önce erişilmediğini tek başına kanıtlamaz.

| Yıl | Dosya | SHA-256 |
|---|---|---|
| 2018 | Ham ZIP | `becb25af5a517f0122210d8b802d58a60bb26ae382014f7aec66e5989bd6dcf2` |
| 2018 | issue-2018.npz | `8d4344bc4f6a041fbbab095fbbe3aaeff093338d66e6267f1df42a86a13c013c` |
| 2018 | lock-2018.json | `87d19159a0bdf1888541e01e582e403eacac3c53e78d93acab82c53daf3ca4ab` |
| 2019 | Ham ZIP | `9218d6afaeb675af101d01101dd9ad1b6cd18a7d418c6a2f327fc0bf979355d4` |
| 2019 | issue-2019.npz | `0b80daeac5a3abe47f7ab56521c1484d592fc93712d7439729d40ca01fbe4617` |
| 2019 | lock-2019.json | `8d1536da22a3544f72b98fcc3c9da056d0cdb23127535d7ae37a3c641f2c1a0c` |
| 2020 | Ham ZIP | `592a63a06313020a99a750a0ee66a9bf72d31f16f90d8f4ce3e61e1c3e29c0e0` |
| 2020 | issue-2020.npz | `fa36865101e2090b4de08c33c09f0c2c28e770a789f9891a94c8f5a0fa9362ee` |
| 2020 | lock-2020.json | `0f117fbbf3e6150d94397b62604b9939fc19b565c4c4aa187deaeca89f98c730` |

## Yorum sınırları

- Kayıtsız ürün-ayların sıfır kabulü stok yokluğu, ürünün piyasadan çekilmesi ve kayıt kaybını ayıramıyor. Sıfırların tamamı satırsız aylardan geliyor. Bu hücrelerin local WAPE’ye katkısı sırasıyla 0,62, 0,32 ve 0,54 puan. Her üç yılda da iyileşmenin büyük bölümü pozitif satışlı hücrelerden geliyor.
- Sabit kohort 2020’de cironun yaklaşık dörtte üçünü temsil etti. Yeni ürünler, farklı işletmeler ve müşteri tahminleri bu kanıtın dışında. 2017’deki başarısız sonuç tasarımı etkiledi. 2018–2020 dönemleri artık görülmüş sayılmalı. Bu değerlendirme Iowa araştırma protokolünü destekliyor. GBP uygulamasının yayın kararı ayrıca ele alınmalı.
