# Ürün ilişkileri ve sıçrama zamanlaması · 14 Aralık 2026

Kilts Center for Marketing at the University of Chicago Booth School of Business, [Dominick’s](https://www.chicagobooth.edu/research/kilts/research-data/dominicks). Yalnız akademik kullanım. Buğday gevreğiyle sınırlı olmayan gevrek kategorisi, wcer, USD. İlgili yöntem incelemesi [Fildes, Ma ve Kolassa](https://www.sciencedirect.com/science/article/pii/S016920701930192X). Tüm sonuçlar daha önce görülmüş [29 başlangıç](ASTRA_INVENTORY.md) içindir. Her başlangıçta 194 UPC × 12 ay, toplam 67.512 tahmin, 52.938 ölçülebilir hücre. Eksik haftası olan aylar bilinmiyor. Gerçek sıfır satışlar korunuyor. WAPE başlangıç ortalaması, bias, MAE ve RMSE ölçülen hücrelerden birleşik hesaplandı.

## [CER-RIVAL-33](ASTRA_RIVAL_PROTOCOL.md)

Rakip ağı sadece geçmiş 52 haftadan kuruldu. Kendi kampanyası olmayan en az 13 ortak hafta, satış ile diğer ürünün kampanyalı mağaza oranı arasında negatif korelasyon, fiyat yakınlığı ve mağaza örtüşmesi kullanıldı. Örtüşme, aynı mağazalarda eşzamanlı raf mevcudiyetini kanıtlamaz. Etki nedensel yorumlanamaz. Model 26 gözlenen hafta medyanının 1,5 katını aşan haftalık ortalama için olay olasılığı ve iki ayrı koşullu tutar dağılımı öğreniyor. Üçer kantil arasında doğrusal enterpolasyon sınırlı bir dağılım yaklaşımıdır.

| Yöntem | WAPE % | Bias % | MAE | RMSE | middle karşısında WAPE kazanımı olan başlangıç |
|---|---:|---:|---:|---:|---:|
| middle | 32,421 | −11,05 | 4.950,45 | 12.921,35 | — |
| Önceki plansız q55 | 32,320 | −11,55 | 4.934,14 | 12.933,86 | 19 |
| Doğrudan q55, rakipli | 32,248 | −11,64 | 4.922,95 | 12.927,74 | 22 |
| İki dağılım, rakipsiz | 32,127 | −11,62 | 4.907,12 | 12.887,40 | 24 |
| İki dağılım, rakipli | 32,129 | −11,59 | 4.907,41 | 12.885,92 | 23 |

Hiçbiri %30 WAPE sınırını tek başlangıçta bile geçemedi. Birincil rakipli adayın MAE kazancı %0,87. Brier 0,1017 → 0,1015, koşullu sıçrama medyanı MAE 12.727,16 → 12.727,68 USD. Rakip bilgisi nokta tahminine belirgin fayda sağlamadı. Rakipsiz sürümün WAPE standart sapması 1,55 puan, en kötü %36,45. İlk 21 başlangıçta %31,55 ve son sekizde %33,64. 1–3, 4–6 ve 7–12 ay ortalamaları %28,78, %31,77, %34,08. Üst 39 üründe %32,23, ilk on dışında %30,37. 2.000 eşleşmiş ürün yolu örneklemesinde middle farkı rakipsiz [−0,423, −0,169], rakipli [−0,419, −0,168] puan. Başlangıçlar birlikte tutuldu. Ortak zaman şokları, model seçimi ve dış veri belirsizliği bu aralıkta yok.

## [CER-CHOICE-34](ASTRA_CHOICE_PROTOCOL.md) ve [CER-TIMING-35](ASTRA_TIMING35_PROTOCOL.md)

Aşağıdaki satırlar gerçekleşmeleri kullanan tanılardır. Üretim tahmini veya genel tahmin edilebilirlik sınırı olarak kullanılamaz.

| Varsayılan kusursuz bilgi | WAPE % | ≤ %30 |
|---|---:|---:|
| Her ürün için beş modelden en iyi yıllık seçimi bilmek | 31,585 | 3/29 |
| Her ürün-ayda en iyi konveks karışımı bilmek | 30,986 | 7/29 |
| Sıçrama sayısını bilerek en yüksek olasılıklara koşullu medyan atamak | 36,589 | 0/29 |
| Sıçrama olan ürün-ayları bilip tahmin edilmiş koşullu medyanı kullanmak | 23,955 | 29/29 |
| Ayrıca sıçrama tutarını bilmek | 14,475 | 29/29 |

İlk iki sonuç beş tahminle sınırlı matematiksel alt sınırlar. En yüksek tahmini aşan satışlar 21,636 WAPE puanı oluşturdu. Son üç satırda rakipsiz adayın diğer tahminleri aynı tutuldu. Yalnız pozitif geçmiş medyanı olan ölçülebilir hücreler olay için uygundu. Her başlangıçta doğru sayıda hücre seçilse bile olasılık sırası 5.927 olayın 1.605'ini (%27,08) yakaladı. Örtüşme nedeniyle bunlar tekil olay sayıları değildir. Zaman kusursuz bilinirse birleşik bias −%1,06. Bu sonuç bir kampanya planının aynı kazancı sağlayacağını göstermez. Gerçek sıçrama bilgisi doğrudan hedeften türetilmiştir.

## Karar ve tekrar üretim

Aday reddedildi. Aynı beş tahmini yeniden ağırlıklandırmak hedefe yetmez. Bir sonraki deneyde tahmin anında arşivlenmiş kampanya ve ön sipariş verisinin olasılık sıralamasını iyileştirip iyileştirmediği araştırılmalı. MMO 2025 ve Iowa 2022+ kullanılmadı. GBP varsayılanı değişmedi.

Proje kökünde backend sanal ortamıyla, [31. deney](ASTRA_PLAN_RESULTS.md) ve d11003f6388fed78 çıktıları mevcutken çalıştır. Eğitim ve tahmin toplam 120 saniye, iki XGBoost iş parçacığı. Her başlangıç NPZ dosyasında saklanır. Tamamlananlar tekrar kullanılır. audit.json giriş özetlerini, products.csv ürün sonuçlarını, origins.csv başlangıç sonuçlarını tutar.

    python scripts/astra_rival33.py
    $dest = "artifacts/evaluations/astra/rival33/2e903861a9c8b539"
    python scripts/astra_rival_report.py $dest
    python scripts/astra_choice34.py $dest
    python scripts/astra_timing35.py $dest
