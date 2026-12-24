# ASTRA · Önceki deneyler ve sayısal doğrulama

13 Aralık 2026 · Git HEAD `95d89ca` ve çalışma ağacındaki kaydedilmemiş betikler. Bu inceleme daha önce görülen sonuçlarla sınırlıdır. Yeni test dönemi açılmadı. Aşağıda “başlangıç” ilk tahmin ayını ifade eder.

## Gevrek kategorisi · 12 ay sabit başlangıç · USD

**29 başlangıcın 17’sinde bir hedef ayın tamamı ölçülemiyor.** Her seferinde 194 × 12 tahmin veriliyor. 67.512 tahminin 52.938’i ölçülebiliyor (%78,41). Aynı ürün ve hedef ay farklı başlangıçlarda tekrarlanıyor. 29 bağımsız örnek yok. Haftalar bitiş ayına atanıyor. Ayda bir hafta bile eksikse o ürünün o ayı bilinmiyor. Kayıtlı sıfırlar korunuyor. Yalnızca en az bir geçerli mağaza kaydının bulunması bütün mağazaların eksiksiz raporlandığını göstermez.

| Başlangıçlar | Sayı | Tüm ürünler için eksik hedef | Ölçülebilir ay sayısı |
|---|---:|---|---:|
| 1992-01 – 1992-11 | 11 | Yok | 12 |
| 1992-12 – 1993-09 | 10 | 1993-11, hafta 219 | 11 |
| 1995-10 | 1 | Yok | 12 |
| 1995-11 – 1996-05 | 7 | 1996-10, haftalar 370–371 | 11 |

İlk 21 başlangıçta ortalama ürün-ay kapsamı %84,69, son 8’de %61,93. Tüm hedef aylarında en az bir ürünün ölçülebildiği 12 başlangıçta karma WAPE %32,47, ortalama sapma −%5,81. Kalan 17’sinde %32,38 ve −%15,97. Tarih ve eksiklik birlikte değiştiğinden fark nedensel yorumlanamaz. Hiçbir başlangıç ana sonuçtan çıkarılmadı. 1996-11’de başlayan altı aylık deney bu tabloların dışında.

### Eşit başlangıç ağırlıklı karşılaştırma

Başlangıç başına WAPE ve işaretli toplam sapma yüzde, MAE ve RMSE ürün-ay başına USD. Son sütun aynı başlangıçta WAPE ≤ %30 ve mutlak sapma ≤ %10 sayısı. D01’in tam kabul değerlendirmesi ayrıca gerekir.

| Yöntem | WAPE | Sapma | MAE | RMSE | İki sınır / 29 |
|---|---:|---:|---:|---:|---:|
| Hafta sayısına göre medyan | 36,253 | −7,98 | 5.585 | 13.245 | 0 |
| Geçmiş kampanya payı (promo) | 34,302 | −4,14 | 5.279 | 12.638 | 0 |
| Yakın geçmiş (recency) | 33,064 | −9,65 | 5.087 | 13.000 | 0 |
| Aktif mağaza × kırpılmış tutar (trim) | 32,550 | −15,40 | 5.011 | 13.159 | 2 |
| XGBoost q50 | 32,325 | −14,16 | 4.975 | 13.097 | 2 |
| XGBoost q60 | 32,753 | −9,38 | 5.038 | 12.897 | 0 |
| Karma (middle) | 32,421 | −11,77 | 4.988 | 12.989 | 0 |
| Birleşik mevsimsellik (partial) | 32,245 | −14,09 | 4.962 | 13.043 | 2 |
| Mevsimsellik ve yarım asimetri (skew_half) | 32,223 | −13,24 | 4.958 | 12.976 | 2 |
| Ürün ağırlıklı düzeltme (pooled) | 34,637 | −2,02 | 5.333 | 12.618 | 0 |
| Sınırlı düzeltme (targeted) | 33,131 | −6,89 | 5.100 | 12.646 | 0 |
| Önceki kapanmış hatalardan öğrenme (learned) | 32,423 | −13,43 | 4.989 | 13.077 | 1 |
| Sıçrama artışı (risk) | 32,456 | −10,97 | 4.993 | 12.927 | 0 |
| Sıçrama payı (share) | 32,425 | −11,77 | 4.989 | 12.963 | 0 |

Karma 29/29 kez promo WAPE’sini geçti. Ortalama MAE %5,50 azaldı, ortalama RMSE %2,78 arttı. Gözlemler havuzlanırsa karma WAPE %32,343 ve toplam sapma −%11,050, promo %34,221 ve −%3,731. Havuzlanmış RMSE 12.921 ve 12.591 USD. İki özet aynı karara götürüyor. Promo tarihsel deney karşılaştırıcısıdır. D01 ayrıca seasonal naive ve yürürlükteki yöntemle kıyas ister.

1993-01’e ait %46,38 mevsimsel, %33,82 medyan ve %31,83 promo tek penceredeki sonuçlardır. %29,56 başka bir başlangıca (1992-07, trim) aittir. %31,57 ilk 21 başlangıcın birleşik mevsimsellik ortalamasıdır. Karma aynı ilk grupta %31,75 ve −%8,95 sapma, son grupta %34,18 ve −%19,15 sapma verdi.

### Ham veriden yeniden hesaplama

1. `data/raw/dominicks/wcer-csv.zip` SHA-256 değeri `2d4a59f88e4b97257c566f7c62fcccfdf9d5971891a617316ab21ea61c8d24c2` olarak doğrulandı. [store_panel](../scripts/cereal_stores.py) geçerli mağaza kayıtlarından PRICE × MOVE / QTY ile 6 × 490 × 399 panel üretti. [Kohort](../scripts/cereal_pace.py) 1990–1991’de 24 tam ay ve en az 6 pozitif ay ile sabit 194 UPC seçti. Eski `store-panel.npy` 7 × 194 × 399 olduğundan güncel 6 kanallı fonksiyona doğrudan verilemez.
2. [starts](../scripts/cereal_stability.py) içindeki 12 ay ufuklu 29 başlangıçta [predict ve diagnose](../scripts/cereal_spikes.py) yeniden çalıştırıldı. Yeni eğitimde aynı model kodu kullanıldı. Nokta tahminlerinden n, WAPE, bias, MAE ve RMSE ayrı NumPy formülleriyle yeniden hesaplandı. Üç modelin ölçümleri ve tüm tanı sütunları için eski CSV’lerden en büyük mutlak fark 4,59 × 10⁻⁹’dan küçük çıktı. Bu bir yeniden üretim kontrolüdür.
3. `artifacts/evaluations/repeat-gbp/stability/errors.npy` içindeki ürün toplamları ve mutlak hata toplamlarıyla 540 satırın WAPE’si yeniden hesaplandı. `origins.csv` ile fark 2 × 10⁻¹⁴ puanın altında. `cereal-bias.csv`, `cereal-residual.csv`, `cereal-spikes.csv` ve `origins.csv` ortak model-başlangıç satırlarında WAPE eşleşti. Tekrarlı satırlar bir kez sayıldı. Diğer modeller için kayıtlar özetlendi, tamamı yeniden eğitilmedi.

Sıçrama hesabı yalnız son 26 gözlenen haftanın medyanı pozitif ve hedefi bilinen ürün-ayları kapsıyor. Hedef haftalık ortalaması medyanın 1,5 katını aştığında sıçrama, kampanyalı ciro payı en az %25 olduğunda yoğun kampanya sayıldı. Başlangıç ortalamaları aşağıda.

| Tanı | Sonuç |
|---|---:|
| Sıçrama sıklığı | %12,726 |
| Sıçramaların mutlak hata payı | %54,991 |
| Sıçramaların eksik tahmin tutarındaki payı | %80,975 |
| Yoğun kampanyanın mutlak hata payı | %53,038 |
| İki olayın kesişiminin mutlak hata payı | %47,151 |
| Brier, XGBoost / sabit | 0,104507 / 0,111267 |
| Brier iyileşmesi | 25/29 |

Bu paylar üst üste biner. Gerçekleşen kampanyanın tahmin anında bilindiği varsayılamaz. [Mevsimsel tanıda](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/evidence/cereal-seasonal.md) ilk 21 başlangıçta geleceği gören ortak ay çarpanı %30,48, ürüne özgü çarpan %24,83 verdi. Bunlar sabit dağılım varsayımına bağlı tanı hesaplarıdır. Doğrudan olasılık artışı, ortak bütçe, geçmiş hatadan sabit artış seçimi ve basit takvim düzeltmesini aynı bilgiyle tekrarlamak için yeterli gerekçe yok.

## Online Retail II · GBP ve diğer araştırmalar

| Deney ailesi | Doğrulanan kapsam ve yorum |
|---|---|
| [İleri tahmin](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/evidence/forward-gbp.md) | 2010-11 kapanışı için `forward-gbp.csv` satırlarından WAPE yeniden hesaplandı. Şirket %11,459, 21 ülke %18,907. Mevsimsel → XGBoost 2.403 üründe %93,552 → %69,891, 395 müşteride %93,252 → %82,416. |
| [Tekrar sipariş](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/evidence/repeat-gbp.md) | `repeat-gbp/scores.csv` 12 ay, lead=0. Calendar ürün %66,205, müşteri %76,080. Alış aralığı, büyük fatura, yoğunlaşma, frekans ve takvim karışımları aynı deneysel toplamları kullandı. Ürün ve müşteri kohortları şirketin yalnız bir bölümünü kapsıyor. |
| [İki aşama ve aktarım](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/evidence/hurdle-gbp.md) | Satış olasılığı ve pozitif tutar, yerel 85 ağaç ve diş fırçasından aktarımla 25+60 ağaç karşılaştırıldı. Aylık toplamı eşitlenen GBP ürün modellerinde fark 0,01 puanın altında. Sabun ve diş fırçasındaki dört haftalık USD blokları ayrı tutulmalı. |
| [Ay başı](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/evidence/aylik-urun-yeni-adaylar.md) | Haftalık örnekleme, adet × fiyat, alıcı bileşimi, ürün grubu, ortak faktör, Chronos ve kantil karışımı betikleri mevcut. Her ay yeniden eğitilen deneylerin ufku farklı. |
| [Ay içi](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/evidence/denenmis-yontemler.md) | Sepet, alıcı zamanı, tekrar satış, fiyat, stok hareketi, Huber, CatBoost, Chronos, uzman ağırlıkları, günlük tempo ve takvim araştırılmış. `daily-robust.csv` toplamlarından 15. gün WAPE %27,145 ve 10/12 ay eşikte. 18–28. günlerin her birinde 12/12 ay eşikte. |
| [Olist](https://github.com/grkmorhnuysl/AI-Based-Multi-Level-Sales-Forecasting-Application/blob/33381e36738f4377fdcaf1cdbcb6a56db3b53175/docs/evidence/olist-acik-siparis-aktarimi.md) ve DataCo | Sipariş ve sevkiyat farkı, açık sipariş, aktarım. Olist aktarımı GBP kontrolünde eş modele göre 0,08 puan kötüleşmiş. DataCo için yerelde sipariş satırları ve iki ay başı çıktı dosyası var. |
| [M5](evidence/m5-annual-quantity.md) ve [Dominick’s ccount](evidence/dominicks-usd-holdout.md) | M5 ürün adedi ve ccount departman cirosu ayrı hedefler. M5 sonuç belgeleri mevcut, incelenen `data/raw` altında ham M5 bulunmadı. |

[V1](contracts/experiment-v1.json) altı aylık doğrulama ile [V2](contracts/experiment-v2.json) yıllık taslak farklıdır. [D01](decisions/D01-evaluation-policy.md) ayrık geliştirme, doğrulama ve görülmemiş test ile seçim kilidi ister. [Görülmüş dönemler](contracts/seen-periods-v2.json) üç kaynak içerir ve tarihsel deneylerin tümünü kapsamaz. Bu listedeki eksiklikler bağımsızlık kanıtı oluşturmaz. [Özellik sözleşmesinde](contracts/feature-availability-v1.json) GBP için stok, promosyon planı, planlanmış fiyat ve ürün yaşam döngüsü verileri mevcut görünmüyor.
