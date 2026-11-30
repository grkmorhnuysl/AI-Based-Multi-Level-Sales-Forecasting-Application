# Satış günündeki ciro ve aylar arası değişkenlik

**29 Kasım 2026 · Online Retail II · Geriye dönük araştırma**

Önceki deneylerdeki 2.403 ürün, 395 müşteri ve aynı tam takvim ayları kullanıldı. Aralık 2010–Mayıs 2011 ay başı seçim dönemi, Haziran–Kasım 2011 tarihsel kontrol dönemi. Sabit tahminler Kasım 2010 sonundan 6/12 ay ve Mayıs 2011 sonundan 6 ay için üretildi. Daha önce görülen dönemler modelin bağımsız yayın testi olarak kullanılmadı. [Önceki deney ve referanslar](renewal-revenue.md) · [SDD deney sözleşmesi](../contracts/experiment-v1.json)

## Tutar modeli

Satış günlerinin sayısını üreten önceki yenileme modeli sabit tutuldu. Sınanan bileşen, satış gerçekleşen bir günün ortalama GBP cirosu. XGBoost adayları 28 günlük hedeflerde pozitif gün başına cirosu olan örneklerden öğrendi. Örnekler başlangıç tarihinden önce kapanmış pencerelerden geldi. Girdiler önceki 28, 56 ve 112 günlük satış sıklığı, ortalama, tepe ve uzun dönem ortalamasının iki katını aşan tutarların payı. Hedefi doğrudan koşullu ortalamayla modelleyen Gamma adayı ve koşullu medyan adayı aynı özellikleri kullandı. Geçmiş ilk yılın desteklemediği uzun vadede en büyük desteklenen süre girdi olarak kullanıldı. [İşlem sayısı ve tutarını ayıran modelleme](https://www.sciencedirect.com/science/article/pii/S0169207019302055) · [Satış başına değer literatürü](https://doi.org/10.1509/jmkr.2005.42.4.415)

İlk iki adayda tutar, beklenen satış günü sayısıyla çarpıldı. Tutar değişimi ayrıca var olan referansa sınırlı çarpan olarak uygulandı. Çarpanın etkisi hem adayın kendi toplamıyla hem referansın aylık toplamı sabitken ölçüldü. Ürün ay başı referansı arşivdeki tekrar siparişi modelidir. Müşteri ay başı ve iki sabit tahmin referansı aktif medyan karışımıdır.

## Ay başı sonuçları

| Kapsam | Yöntem | Dönem | WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Ürün | Referans | Seçim | 51,19 | 92,06 | 414,89 | 0,00 |
| Ürün | Toplamı koruyan Gamma tutar düzeltmesi | Seçim | 53,44 | 96,09 | 460,82 | 0,00 |
| Ürün | Referans | Kontrol | 43,08 | 79,26 | 336,33 | −3,80 |
| Ürün | Toplamı koruyan Gamma tutar düzeltmesi | Kontrol | 45,65 | 83,99 | 370,50 | −3,80 |
| Müşteri | Referans | Seçim | 75,67 | 467,83 | 1.517,58 | +0,40 |
| Müşteri | Toplamı koruyan Gamma tutar düzeltmesi | Seçim | 77,96 | 482,03 | 1.658,49 | +0,40 |
| Müşteri | Referans | Kontrol | 66,18 | 503,88 | 1.924,78 | −22,40 |
| Müşteri | Toplamı koruyan Gamma tutar düzeltmesi | Kontrol | 67,32 | 512,49 | 2.002,67 | −22,40 |

Ay başı seçiminde iki kapsamda da referans kaldı. Müşteri için değiştirilen ortalama tutarı beklenen satış günüyle çarpan aday, tarihsel kontrolde bias’ı aynı sıklıkla çalışan eski tutar modeline göre −%18,63’ten −%11,00’a çekti. WAPE %69,92’den %70,16’ya ve RMSE £1.976,52’den £2.048,86’ya yükseldi. Azalan toplam eksik tahmin, tekil müşteri-ay dağılımındaki hatayı azaltmadı. Ürün kontrolünde aynı kıyaslamada WAPE %58,53’ten %55,93’e indi. Daha güçlü ay başı referansının %43,08’i geçilemedi.

## Sabit ufuk sonuçları

| Başlangıç | Ufuk | Kapsam | Aktif medyan WAPE % | Toplamı koruyan Gamma düzeltmesi WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| Kasım 2010 | 6 | Ürün | 72,91 | 71,73 | 128,99 | 530,98 | +12,94 |
| Kasım 2010 | 12 | Ürün | 73,69 | 71,97 | 130,91 | 533,48 | +13,83 |
| Kasım 2010 | 6 | Müşteri | 79,28 | 80,47 | 497,51 | 1.490,11 | +7,80 |
| Kasım 2010 | 12 | Müşteri | 75,57 | 77,41 | 533,99 | 1.743,56 | −1,78 |
| Mayıs 2011 | 6 | Ürün | 60,57 | 60,28 | 110,90 | 488,59 | −0,86 |
| Mayıs 2011 | 6 | Müşteri | 66,69 | 66,87 | 509,07 | 1.950,60 | −20,12 |

Ürün düzeltmesi, aktif medyana göre iki başlangıçta da WAPE ve RMSE’yi düşürdü. Daha önce ölçülen 12 aylık %70,07 pooled medyan ve Mayıs başlangıçlı 6 aylık %58,69 fatura karışımı daha düşük WAPE verdi. Müşteri için tutar düzeltmesinde aynı kazanım görülmedi. Adaylar araştırma kapsamında kaldı. [Önceki güçlü sabit ufuk sonuçları](invoice-revenue-research.md)

## Aylık değişkenlik tanısı

Yalnız tanı amaçlı hesapta her seri için aynı tahminin kullanıldığı ardışık ay grupları belirlendi. Bir grup içinde mutlak hatayı en aza indiren tek değer, grubun gerçekleşmelerinin medyanıdır. Bu alt sınır yalnız belirtilen sabit değer sınıfı için geçerlidir. Gerçekleşmeler deney sonrası matematiksel tanıda kullanıldı ve eğitim veya tahmin girdisine alınmadı. [Mutlak hata ve medyan ilişkisi](https://robjhyndman.com/hyndsight/wape.html)

| 12 aylık tarihsel pencere | Ürün en düşük WAPE % | Müşteri en düşük WAPE % |
| --- | ---: | ---: |
| Her seri için yıl boyunca tek değer | 49,10 | 62,27 |
| Her seri için her üç aylık grupta tek değer | 33,49 | 48,65 |
| Her seri için her iki aylık grupta tek değer | 33,08 | 50,00 |

İkişer ve üçer aylık gruplar birbirinin alt bölümü olmadığı için sonuçların birbirine göre sırası değişebilir. İki kapsamda da %25 hedefi, uzun dönem seviyesini ayarlamanın ötesinde aylar arası değişimi öngörmeyi gerektiriyor. Tanı, aydan aya değişen modellerin ulaşabileceği hataya bir alt sınır koymaz.

## Doğrulama ve yeniden üretim

Hedef tarihten sonraki satışlı gün ve tutar değişiklikleri model girdisini veya tahmini değiştirmedi. Günlük seri toplamları aynı canonical aylık gerçekleşmelerle eşleştirildi. RAD FR-06/08 ve SDD §4.5 kapsamındaki ortak zaman sınırları ve metrikler uygulanır. Bu çevrimdışı deneyde eğitim, API, worker, veritabanı ve frontend arayüzleri aynı sözleşmelerle çalışır. [Deney kodu](../../backend/app/sale_day_value_research.py) · [Zaman sınırı testleri](../../backend/tests/test_sale_day_value_research.py) · [RAD/SDD izlenebilirliği](rad-sdd-izlenebilirlik.md)

```powershell
$dir = 'artifacts/evaluations'
uv run --project backend --locked --extra forecasting python -m app.sale_day_value_research data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json "$dir/selection-repeat-reference.csv" "$dir/control-repeat-reference.csv" "$dir/sale-day-value.json"
```

Tüm aday metrikleri `artifacts/evaluations/goal-academic/sale-day-value.json` içinde. SHA-256 `c620beda17f32c7500540c00f41e2bdf9618abca05c29bbcd5531295449a08e0`. Grup içi değişkenlik tanısı `artifacts/evaluations/goal-academic/within-block-variation.json` içinde. SHA-256 `b9e5ae7d6492d8f09df6d14cb9a48c400df8ed53d56a83376a99bc2eee52dbf0`.

Önceki deneyin referansı ve satış günü sayısı × eski tutar kontrolü bütün pencerelerde aynı sonuçları verdi. PostgreSQL 16.16 ile 148 backend testi, canlı API, worker ve Vite ile 9 Chrome testi geçti. Ruff ve değişen Python dosyalarının biçim kontrolü geçti. Yeni model yayınlanmadı.
