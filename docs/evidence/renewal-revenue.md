# Satış günleri arasındaki süreyle ciro tahmini

**29 Kasım 2026 · Online Retail II · Geriye dönük araştırma**

Aynı 2.403 ürün ve 395 müşteri serisi, tam takvim ayları ve pozitif brüt GBP cirosu korundu. Sabit tahminde Kasım 2010 sonundan ilk 6 ve 12 ay, Mayıs 2011 sonundan 6 ay ölçüldü. Ay başı tahminlerinde altı ay boyunca her ay başında bir aylık tahmin üretildi. Aralık 2010–Mayıs 2011 seçim, Haziran–Kasım 2011 tarihsel kontrol dönemi. İki dönem de önceden görülmüş. Ürün için mevcut tekrar siparişi referansı aynı gerçekleşme satırlarıyla yeniden okundu. Müşteri için önceki aktif medyan her ay başında güncellendi. [Ay başı ürün referansı](ay-basi-kayan-pencere.md) · [SDD deney sözleşmesi](../contracts/experiment-v1.json)

## Yöntem

Bir ürün veya müşteri için aynı gündeki pozitif ciro, tek satış günü olarak kaydedildi. Son 365 gün içinde satış günleri arasındaki süreler, her gün için yeniden satış gerçekleşme olasılığını tahmin etmekte kullanıldı. Son satıştan başlangıca kadar kapanmamış aralık, olay sayısını artırmadan gözlem süresine eklendi. Az gözlem bulunan süre aralıkları, serinin genel günlük sıklığına yaklaştırıldı. Tahminde her olası satış günü için süre sıfırlanıyor, satışsız gün için yaş bir gün artıyor. Beklenen satış günleri, hedef ayın bilinen takvimine göre toplandı. Bu, sipariş zaman aralıklarını modelleyen literatürden uyarlanmış bir yöntem. [Türkmen ve diğerleri](https://doi.org/10.1371/journal.pone.0259764)

Beklenen satış günü sayısı geçmiş satış günlerindeki ortalama ve medyan GBP tutarının ortalamasıyla çarpıldı. Bu ciro düzeyi, referansın aylık toplamını koruyan tam veya yarım dağıtım olarak da ölçüldü. İki ek aday, beklenen satış günü sayısının sabit günlük sıklığa oranıyla referansın seri ağırlıklarını değiştirdi. Yeni oran 0,4–1,6 ile sınırlandı. Sabit tahminde bu süreç hedef aylar kapanmadan ileriye taşındı. Aylık tahminde sadece bir önceki ay sonuna kadar gerçekleşmiş satışlar özelliklerde kullanıldı.

## Ay başı sonuçları

Seçim döneminde WAPE ve RMSE birlikte referansı geçebilen adaylar arasından WAPE en düşük yöntem alındı. Eş metriklerde referans korundu. Sonraki altı ayda aday seçimi değiştirilmedi.

| Kapsam | Yöntem | Dönem | WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Ürün | Önceki tekrar siparişi referansı | Seçim | 51,19 | 92,06 | 414,89 | 0,00 |
| Ürün | Yarı ağırlıklı süre düzeltmesi | Seçim | 51,36 | 92,37 | 427,98 | 0,00 |
| Ürün | Önceki tekrar siparişi referansı | Kontrol | 43,08 | 79,26 | 336,33 | −3,80 |
| Ürün | Yarı ağırlıklı süre düzeltmesi | Kontrol | 43,08 | 79,25 | 336,45 | −3,80 |
| Müşteri | Önceki aktif medyan | Seçim | 75,67 | 467,83 | 1.517,58 | +0,40 |
| Müşteri | Seçilen %50 ciro düzeyi karışımı | Seçim | 74,93 | 463,27 | 1.474,73 | +0,40 |
| Müşteri | Önceki aktif medyan | Kontrol | 66,18 | 503,88 | 1.924,78 | −22,40 |
| Müşteri | Seçilen %50 ciro düzeyi karışımı | Kontrol | 66,47 | 506,05 | 1.934,72 | −22,40 |
| Müşteri | Tam süre düzeltmesi | Kontrol | 65,15 | 495,98 | 1.929,97 | −22,40 |

Üründe seçimde referans korundu. Müşterinin seçim kazancı tarihsel kontrolde tekrarlanmadı. Tam süre düzeltmesi müşteri kontrolünde WAPE’yi düşürdü, RMSE’yi artırdı ve seçim kuralını geçemedi. Aylık toplamı sabit tutan adayların müşteri kontrol dönemindeki −%22,40 sapmayı düzeltmesi mümkün değildi. Doğrudan günlük olasılık × işlem tutarı adayı bu dönemde −%18,63 sapma ile toplamı biraz daha iyi tahmin etti; WAPE’si %69,92’ye yükseldi.

Satış yapılan gün sayısını ayrı ölçen tanıda, tarihsel kontrolde süre modeli sabit günlük sıklığa göre ürün WAPE’sini %50,24’ten %48,25’e ve müşteri WAPE’sini %67,00’den %65,12’ye indirdi. Seçim döneminde gün sayısı WAPE’si üründe %60,98’den %61,45’e yükseldi, müşteride %79,17’den %78,63’e indi. Müşteride kontrol döneminin toplam satış günü sayısında süre modelinin sapması +%0,28, aynı modelin doğrudan ciro tahmininde sapma −%18,63. Bu bulgu, toplam satış sıklığından ciroya geçişteki tutar hatasını gösteriyor. Seri ve ay düzeyindeki satış günü hatası da yüksek kalıyor. Satış günü metriği ciro kabul hesabına dahil edilmedi. Tanı çıktısı `artifacts/evaluations/goal-academic/renewal-active-days.json`.

## Sabit ufuk sonuçları

| Başlangıç | Ay | Kapsam | Aktif medyan WAPE % | Süre düzeltmesi WAPE % | Süre düzeltmesi MAE GBP | Süre düzeltmesi RMSE GBP | Bias % |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| Kasım 2010 | 6 | Ürün | 72,91 | 72,64 | 130,63 | 532,55 | +12,94 |
| Kasım 2010 | 12 | Ürün | 73,69 | 73,27 | 133,27 | 537,60 | +13,83 |
| Kasım 2010 | 6 | Müşteri | 79,28 | 79,23 | 489,85 | 1.489,16 | +7,80 |
| Kasım 2010 | 12 | Müşteri | 75,57 | 75,69 | 522,10 | 1.722,48 | −1,78 |
| Mayıs 2011 | 6 | Ürün | 60,57 | 60,36 | 111,04 | 493,37 | −0,86 |
| Mayıs 2011 | 6 | Müşteri | 66,69 | 66,55 | 506,66 | 1.923,30 | −20,12 |

Sabit başlangıçtaki en güçlü önceki 12 aylık adaylar ürün için %70,07 ve müşteri için %74,26. Satış günü aralıkları bu adayları geçmedi. [Önceki sabit ufuk sonuçları](pooled-absolute-revenue.md)

## Yeniden üretim ve uyumluluk

Günlük panelden toplanan her seri ve ay, canonical ciroyla birebir eşleştirildi. Ürün referansındaki gerçekleşmeler de aynı satırlarla eşleşti. Tahmin penceresindeki günlük satışlar değiştirilince sabit başlangıçlı beklentiler değişmedi. Süresi kapanmamış risk aralığı ve tahmin içindeki olasılık geçişleri ayrı örneklerle kontrol edildi. Uygulamanın eğitim, API, işçi, PostgreSQL, UI ve dört kapsam sözleşmeleri bu çevrimdışı deneyde kullanıma açık kaldı. [RAD/SDD izlenebilirliği](rad-sdd-izlenebilirlik.md) · [Deney kodu](../../backend/app/renewal_revenue.py) · [Kesim testleri](../../backend/tests/test_renewal_revenue.py)

```powershell
$dir = 'artifacts/evaluations'
uv run --project backend --locked --extra forecasting python -m app.renewal_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json "$dir/selection-repeat-reference.csv" "$dir/control-repeat-reference.csv" "$dir/renewal-revenue.json"
```

Ürün referanslarının SHA-256 değerleri seçim için `92b09a9653d35a32b8c20dce7baf967bcf4e306ef47fbc60681155674e07bafc`, kontrol için `b34bbe7ff284d3fb6ed58f962ca6aae0885f068317667c54261ff04234aadad3`. Tüm aday metrikleri `artifacts/evaluations/goal-academic/renewal-revenue.json` içinde. SHA-256 `ac04c2e1a70fbbd3b3488289d01c568fc7401a74ccc3f46df26ec729a91ad687`.

PostgreSQL 16.16 ile 146 backend testi ve canlı API, worker ve Vite üzerinden 9 Chrome testi geçti. Ruff ve değişen Python dosyalarının biçim kontrolü geçti. Yeni adaylar yayınlanmadı.
