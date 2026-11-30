# GBP ağırlıklı doğrudan kantil tahmini

**29 Kasım 2026 · Online Retail II · Geriye dönük araştırma**

Aynı 2.403 ürün ve 395 müşteri, tam takvim ayları ve pozitif brüt GBP cirosu kullanıldı. Kasım 2010 sonunda dondurulan kapsamda sabit 6 ve 12 ay, Mayıs 2011 sonundan sabit 6 ay ve aylık güncellenen bir adım ölçüldü. Dönemler önceki çalışmalarda kullanılmıştı. [Deney sözleşmesi](../contracts/experiment-v1.json) · [Görülmüş dönemler](../contracts/seen-periods-v2.json)

## Yöntem

Önceki pooled medyan daha kısa bir özellik seti, aylık geçmiş ve ölçeğin kareköküne bağlı ağırlık kullanmıştı. Yeni XGBoost modelinde her seri, kapanmış son 364 günün ortalama aylık cirosuyla ölçeklendi. Satışa başlama yaşı, son satıştan beri geçen süre, son dört hafta ve 14 ile 182 gün arasındaki pencerelerde ciro, satışlı gün oranı ve tek gün yoğunlaşması kullanıldı. Her örneğin özellikleri kendi başlangıcında kapanmış günlerden üretildi. Etiket olarak yalnızca modelin eğitim kesiminde tamamlanmış hedef aylar alındı. Başlangıcı bilinen seri için en az iki satışlı geçmiş ay arandı.

Ölçeklenmiş mutlak hata, seri ölçeğiyle çarpıldığında GBP mutlak hatasına eşittir. Bu nedenle belirli bir tahmin uzaklığında ölçek ağırlığı, aynı gerçekleşmeler üzerinde WAPE'nin payını hedefler. Ortak model, uzak tahmin etiketlerinin ağırlığını ayrıca uzaklığın kareköküyle azalttı. İki kantil denendi. Medyan mutlak hatayı hedefler. Yüzde 65 kantili, toplam ciro eksik tahmininin ne kadar azaltılabildiğini ölçer. Her iki tahmin ayrı ayrı önceki referansla %75–%25 ve tekil haftalık mevsim tahminiyle %50–%50 birleştirildi. Eğitimde gözlenenden uzak bir ay için uzaklık girdisi desteklenen en uzun değerde tutuldu. [Önceki pooled araştırma](pooled-absolute-revenue.md) · [Haftalık mevsim modeli](weekly-factor-revenue.md) · [WAPE ve medyan](https://robjhyndman.com/hyndsight/wape.html) · [Seriler arası ortak öğrenme](https://doi.org/10.1016/j.ijforecast.2021.03.004) · [XGBoost kantil uygulaması](https://xgboost.readthedocs.io/en/release_3.1.0/python/examples/quantile_regression.html)

İlk deneyde Kasım 2010 başlangıcındaki 12 aylık ürün medyanı %104,69 WAPE ve +%67,94 bias, müşteri medyanı %99,28 WAPE ve +%47,25 bias verdi. Aynı aylarda ay başında yeniden eğitilen modelin toplam sapması yön değiştirdi. Takvim etkileri ve daha uzun ufuklar için az sayıda bağımsız eğitim ayı var. İlk koşudaki iki gözlem, tutar ve dağılım hatasını ayrı incelemeyi gerektirdi.

İkinci deneyde medyanın tahmin ettiği göreli seri payları, iki ayrı aylık tahmin toplamıyla ölçeklendi. Toplam önceki etkinlik referansından veya tekil haftalık mevsim adayından alındı. Her toplam, %50 medyan dağılımı ve %50 kendi dağılımıyla bölüştürüldü. Aylık toplamlar yalnızca tahminlerden hesaplandı. Yöntemler geriye dönük inceleme niteliğinde. [Ay başı ürün referansının üretimi](ay-basi-kayan-pencere.md)

## Sabit 6 ve 12 ay

| Kapsam | Eğitim kesimi ve ufuk | Yöntem | WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Ürün | Kasım 2010, 6 ay | Tekil haftalık mevsim | 66,38 | 119,36 | 475,11 | +5,34 |
| Ürün | Kasım 2010, 6 ay | Medyan, haftalık mevsim toplamı | 66,16 | 118,97 | 475,78 | +5,34 |
| Ürün | Mayıs 2011, 6 ay | Önceki dört faktör karışımı | 53,24 | 97,95 | 476,19 | −19,70 |
| Ürün | Mayıs 2011, 6 ay | Medyan ve haftalık mevsim | 53,29 | 98,03 | 508,28 | −27,02 |
| Ürün | Mayıs 2011, 6 ay | Medyan, etkinlik referansı toplamı | 58,46 | 107,54 | 492,86 | −0,86 |
| Ürün | Kasım 2010, 12 ay | Önceki pooled medyan | 70,07 | 127,46 | 538,19 | +1,66 |
| Ürün | Kasım 2010, 12 ay | Medyan, haftalık mevsim toplamı | 71,00 | 129,15 | 492,48 | +15,04 |
| Müşteri | Kasım 2010, 6 ay | Önceki 12 faktör karışımı | 74,08 | 458,01 | 1.488,60 | −23,46 |
| Müşteri | Kasım 2010, 6 ay | Medyan, etkinlik referansı toplamı | 79,75 | 493,08 | 1.493,12 | +7,80 |
| Müşteri | Mayıs 2011, 6 ay | Etkinlik referansı | 66,69 | 507,72 | 1.907,88 | −20,12 |
| Müşteri | Mayıs 2011, 6 ay | Medyan, etkinlik referansı toplamı | 65,41 | 497,95 | 1.868,17 | −20,12 |
| Müşteri | Kasım 2010, 12 ay | Önceki 12 faktör karışımı | 72,51 | 500,19 | 1.780,35 | −26,05 |
| Müşteri | Kasım 2010, 12 ay | Medyan, haftalık mevsim toplamı | 74,66 | 514,97 | 1.786,01 | −33,20 |

Müşteriye dağıtılan ciro paylarını değiştirmek Haziran–Kasım 2011 için 6 aylık WAPE’yi 1,28 yüzde puan düşürdü. Aynı yöntemin WAPE’si önceki 6 aylık başlangıçta kendi etkinlik referansından 0,47 yüzde puan yüksekti. Üründe Kasım 2010 başlangıcındaki %66,16 sonucu, önceki tekil haftalık modelden 0,22 puan düşük WAPE ve 0,67 GBP daha yüksek RMSE verdi. Önceki çalışmalardan alınan satırlarda kapsam ve gerçekleşmeler aynıdır. [Pooled medyan](pooled-absolute-revenue.md) · [Haftalık sonuçlar](weekly-factor-revenue.md)

## Ay başı tahmini

| Kapsam | Dönem | Yöntem | WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Ürün | Seçim | Ay başı referansı | 51,19 | 92,06 | 414,89 | −0,00 |
| Ürün | Seçim | Medyan, ay başı referansı toplamı | 51,42 | 92,48 | 399,36 | −0,00 |
| Ürün | Tarihsel kontrol | Ay başı referansı | 43,08 | 79,26 | 336,33 | −3,80 |
| Ürün | Tarihsel kontrol | Medyan, ay başı referansı toplamı | 43,57 | 80,16 | 350,36 | −3,80 |
| Müşteri | Seçim | Ay başı referansı | 75,67 | 467,83 | 1.517,58 | +0,40 |
| Müşteri | Seçim | Medyan, ay başı referansı toplamı | 74,78 | 462,32 | 1.487,75 | +0,40 |
| Müşteri | Tarihsel kontrol | Ay başı referansı | 66,18 | 503,88 | 1.924,78 | −22,40 |
| Müşteri | Tarihsel kontrol | Medyan, ay başı referansı toplamı | 66,11 | 503,28 | 1.927,31 | −22,40 |

Seçim Aralık 2010–Mayıs 2011, tarihsel kontrol Haziran–Kasım 2011. WAPE ve RMSE kapısı ürün için mevcut referansı, müşteri için referans toplamıyla karışımı seçti. Müşteri kontrolünde küçük WAPE kazancına daha yüksek RMSE eşlik etti. %25 WAPE hedefi açık. Bu sonuçlar canlı model seçimine taşınmadı.

## Doğrulama

Kapanmış ay etiketleri ve GBP ağırlıkları örneklerle doğrulandı. Kesimden sonraki tüm satışlar değiştirildiğinde tahminler aynı kaldı. İki dağıtım adayının aylık toplamları kendi referanslarıyla eşleşti. İlk ve ikinci deney arasında ortak olan 880 metrik ve kapsam alanı birebir aynı. Pozitif brüt GBP, dondurulmuş kapsam, veri dönemi ve dört seviyenin canlı tahmin akışı korunuyor. Deney yalnızca mevcut çevrimdışı karşılaştırıcı üzerinden çalışıyor. [Deney kodu](../../backend/app/weighted_quantile_revenue.py) · [Kesim ve toplam testleri](../../backend/tests/test_weighted_quantile_revenue.py) · [RAD/SDD izlenebilirliği](rad-sdd-izlenebilirlik.md)

PostgreSQL 16.16 üzerinde 158 backend testi, canlı API ve worker ile 9 Chrome uçtan uca testi ve 6 veri sözleşmesi testi geçti. Backend koşusu Starlette TestClient için mevcut kullanımdan kaldırma uyarısını verdi.

## Yeniden üretim

```powershell
$dir = 'artifacts/evaluations'
uv run --project backend --locked --extra forecasting python -m app.weighted_quantile_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json "$dir/selection-repeat-reference.csv" "$dir/control-repeat-reference.csv" "$dir/weighted-quantile-revenue.json"
```

Yerel karşılaştırma `artifacts/evaluations/goal-academic/weighted-quantile-comparison.json` dosyasında. SHA-256 `7e76acabf8571937fdf1914d426e679a35062e1bcd13ed002d01401eaa4d612c`. Çıktıda tüm adaylar, gözlem ve sıfır sayıları, WAPE, MAE, RMSE ve bias bulunuyor.
