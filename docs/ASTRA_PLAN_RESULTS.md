# Kampanya takviminin bilgi değeri · 14 Aralık 2026

[Senaryo protokolü](ASTRA_PLAN31_PROTOCOL.md) · [Tekrar protokolü](ASTRA_CYCLE32_PROTOCOL.md). Kilts Center for Marketing at the University of Chicago Booth School of Business, [Dominick’s](https://www.chicagobooth.edu/research/kilts/research-data/dominicks), yalnız akademik kullanım. Yulaf ve dondurulmuş meyve suyu arşivleri bağlantı zaman aşımı nedeniyle indirilemedi. Burada yalnız yerel gevrek arşivi kullanıldı.

Her başlangıçta 194 UPC × 12 ay. [Önceki kapsam denetimi](ASTRA_INVENTORY.md) ile aynı 52.938 ölçülebilir hücre, 67.512 tahmin. Başlangıçlar örtüşür ve daha önce görülmüştür. Eksik hedefler ölçülmez, gerçek sıfırlar korunur. WAPE başlangıçların eşit ağırlıklı ortalaması, bias ile USD cinsinden MAE ve RMSE ölçülebilir hücreler üzerinden hesaplandı. Bu nedenle middle birleşik biası, başlangıç ortalaması −%11,77 ile farklıdır.

| Yöntem | WAPE % | ≤30 | Bias % | MAE | RMSE |
|---|---:|---:|---:|---:|---:|
| promo | 34,302 | 0 | −3,73 | 5.238 | 12.591 |
| middle | 32,421 | 0 | −11,05 | 4.950 | 12.921 |
| Plansız q55 | 32,320 | 0 | −11,55 | 4.934 | 12.934 |
| Geçmiş ay senaryoları | 33,471 | 0 | −8,13 | 5.101 | 12.752 |
| 52 hafta kaydırılmış takvim | 32,319 | 0 | −11,47 | 4.934 | 12.925 |

Senaryo ortalaması özellikle son sekiz başlangıçta kötüleşti (%36,64, middle %34,18). Koşullu kantillerin ortalaması karışımın kantilini garanti etmez. 52 haftalık tekrarın middle karşısındaki MAE kazancı %0,33. 2.000 eşlenmiş UPC yolu üzerinden ortalama WAPE farkının %95 aralığı [−0,162, −0,049] puan. Takvimsiz q55 de benzer kazanç sağlıyor. Ek takvim katkısı yaklaşık 0,001 puan. Geçmiş dönemlere koşullu bu aralık ortak takvim şoklarını kapsamaz. Her iki aday da elendi.

## Yalnız bilgi değeri tanısı

Aşağıdaki hesaplar gelecekte gerçekleşen mağaza fiyatı ve kampanya işaretlerine erişir. Hiçbiri üretime, aday sıralamasına veya başarı iddiasına girmez. Fiyat ve kampanya verisi bulunan mağaza kümesi de sonradan bilinir. Gerçek bir planın katkısı farklı olabilir. Yalnız SALE oranı ile 12 ay %30,516 WAPE ve 16 geçiş. İki bilgi birlikte ilk k ay kullanılıp kalan aylar middle ile bırakıldığında sonuçlar aşağıda.

| k | WAPE % | ≤30 | Bias % | MAE kazancı % |
|---:|---:|---:|---:|---:|
| 1 | 32,169 | 0 | −10,79 | 0,70 |
| 3 | 31,576 | 0 | −10,40 | 2,41 |
| 6 | 30,547 | 11 | −10,09 | 5,48 |
| 9 | 29,385 | 21 | −10,13 | 9,03 |
| 12 | 27,928 | 25 | −10,71 | 13,57 |

Tam bilgi bile bias kapısını geçemedi. Gelecek çalışma için aranan veri, tahmin öncesi sürüm tarihi taşıyan SKU ve mağaza bazlı kampanya takvimi ile liste fiyatı. Kısa vadeli planın yıllık hedefi tek başına çözeceğine dair kanıt yok.

## Tekrar üretim

Proje kökünde backend sanal ortamında scripts/astra_cereal.py ile üretilmiş d11003f6388fed78 referansı gerekir. Sırasıyla python scripts/astra_plan31.py ve python scripts/astra_cycle32.py çalıştır. Çıktılar artifacts/evaluations/astra altında plan31/5e1b1754d5e5acfc ve cycle32/30a5f6d3e995e1ef. Her başlangıç ayrı NPZ, tanılar diagnostic- önekli. Adayların eğitim ve tahmini toplam yaklaşık 46 ve 21 saniye. Kesim kontrolü eğitim önüne taşındıktan sonra ikinci deney yeniden çalıştırıldı. Önceki 1fb4ebca038f0174 ile board.csv ve origins.csv özetleri birebir aynı. 53 haftalık pencerede son hafta bir yıl kaydırıldığında hâlâ gelecekteyse boş kalır. 138 test geçti, bir FastAPI bağımlılık uyarısı.
