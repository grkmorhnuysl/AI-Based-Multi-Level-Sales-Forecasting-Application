# Alıcı–ürün bağlantılarından ciro tahmini

**29 Kasım 2026 · Online Retail II · Geriye dönük araştırma**

Kohort Kasım 2010 sonunda dondurulan 2.403 ürün ve 395 müşteri. Canonical pozitif brüt GBP, tam takvim ayları ve önceki deneyin gözlem satırları korundu. Aralık 2010–Mayıs 2011 ay başı seçim dönemi, Haziran–Kasım 2011 tarihsel kontrol. Sabit tahmin, Kasım 2010 sonundan ilk 6/12 ayı ve Mayıs 2011 sonundan 6 ayı ölçtü. Ürün ay başı referansı arşivdeki tekrar siparişi modeli. Müşteri ve sabit ufuk referansları etkinlik düzeltmeli mevsimsel medyan. [Önceki referans ve hesaplar](renewal-revenue.md) · [SDD deney sözleşmesi](../contracts/experiment-v1.json)

## Hipotez ve özelliklerin üretimi

Bir ürünün müşterilerinin başka ürünlerdeki ödeme hareketi ve bir müşterinin sepetindeki ürünlerin başka müşterilerdeki satış hareketi, ilgili serinin kendi tarihçesine ek sinyal verebilir. Bu hipotez sepet bağlantılarını kullanan talep tahmini çalışmalarından uyarlandı. [Alıcı–ürün ağları](https://www.sciencedirect.com/science/article/pii/S0957417418301568) · [Sepet verisiyle tahmin](https://www.sciencedirect.com/science/article/pii/S0925527322003309)

Bir bağlantının değişim oranını hesaplarken o bağlantının kendi cirosu, karşı tarafın iki dönem toplamından çıkarıldı. Örneğin P ürününü alan müşterinin yakın dönem etkinliğinde yalnız diğer ürünlerdeki harcama kaldı. Hareket son üç ay ile önceki üç ayı karşılaştırır. Mevsim göstergesi, hedef ayın bir önceki yıldaki karşılığını son 12 aylık ortalamayla karşılaştırır. Üç ve altı aylık bağlantı hacimleri, karşı taraf oranlarının ağırlıklarını belirler. Az cirodaki büyüme oranı £50 tabanla yumuşatılır. Uzun ufukta yakın dönem hareketinin etkisi azalır. Üründeki kimliği bilinmeyen alıcıların cirosu gözlem ve referansta kalır. Bağlantı etkisi, bu durumlarda daha düşük ağırlık alır.

Kıyaslanan dört aday yakın dönem bağlantı hareketi, aylık toplamı koruyan hareket, toplamı koruyan mevsim ve toplamı koruyan hareket/mevsim karışımıdır. Ay başı seçiminde adayın WAPE ve RMSE’de aynı anda referansı geçmesi gerekiyordu. Seçim ve kontrolün bütün girdileri ilgili tahmin tarihinden önce geldi.

## Ay başı sonuçları

| Kapsam | Dönem | Yöntem | WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Ürün | Seçim | Referans | 51,19 | 92,06 | 414,89 | 0,00 |
| Ürün | Seçim | Hareket/mevsim karışımı | 51,27 | 92,21 | 426,68 | 0,00 |
| Ürün | Kontrol | Referans | 43,08 | 79,26 | 336,33 | −3,80 |
| Ürün | Kontrol | Hareket/mevsim karışımı | 43,19 | 79,46 | 336,25 | −3,80 |
| Müşteri | Seçim | Referans | 75,67 | 467,83 | 1.517,58 | +0,40 |
| Müşteri | Seçim | Mevsim düzeltmesi | 75,29 | 465,52 | 1.528,05 | +0,40 |
| Müşteri | Kontrol | Referans | 66,18 | 503,88 | 1.924,78 | −22,40 |
| Müşteri | Kontrol | Mevsim düzeltmesi | 67,67 | 515,18 | 1.945,94 | −22,40 |
| Müşteri | Kontrol | Toplamı değiştiren hareket | 67,56 | 514,34 | 1.931,46 | −12,37 |

Ay başında iki kapsamda da referans seçildi. Müşteri seçiminde mevsim düzeltmesi WAPE’yi biraz düşürse de RMSE büyüdü. Toplamı değiştiren hareket, sonraki dönemde müşteri cirosundaki eksik tahmini azalttı. Mutlak müşteri-ay hatası ve RMSE arttı. Diğer alımlardaki hareket bu dağılımı düzeltmeye yetmedi.

## Sabit ufuk sonuçları

| Başlangıç | Ufuk | Kapsam | Yöntem | Önceki referans WAPE % | Aday WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Kasım 2010 | 6 | Ürün | Toplamı koruyan hareket | 72,91 | 72,58 | 130,51 | 531,31 | +12,94 |
| Kasım 2010 | 12 | Ürün | Toplamı koruyan hareket | 73,69 | 73,41 | 133,52 | 538,29 | +13,83 |
| Kasım 2010 | 12 | Ürün | Hareket/mevsim karışımı | 73,69 | 73,01 | 132,81 | 542,71 | +13,83 |
| Kasım 2010 | 6 | Müşteri | Hareket/mevsim karışımı | 79,28 | 79,10 | 489,05 | 1.508,52 | +7,80 |
| Kasım 2010 | 12 | Müşteri | Hareket/mevsim karışımı | 75,57 | 75,39 | 520,01 | 1.734,10 | −1,78 |
| Mayıs 2011 | 6 | Ürün | Mevsim düzeltmesi | 60,57 | 59,83 | 110,08 | 483,07 | −0,86 |
| Mayıs 2011 | 6 | Müşteri | Hareket/mevsim karışımı | 66,69 | 67,08 | 510,69 | 1.933,25 | −20,12 |

İki kapsamda da araştırmadaki önceki en düşük 12 aylık WAPE değerleri daha düşük kaldı. Ürün %70,07 ve müşteri %74,26. Üründe Mayıs başlangıcının önceki en düşük WAPE’si %58,69; bu adayın RMSE’si ise £508,44. Bağlantıyla mevsim düzeltmesi aynı pencerede daha yüksek WAPE ve daha düşük RMSE verdi. Yayın eşiği geçilmedi. [Önceki sabit ufuk araştırması](invoice-revenue-research.md)

## Bağımsız dönem ve yeniden üretim

UCI, Online Retail II’nin 1 Aralık 2009–9 Aralık 2011 dönemini, diğer Online Retail dosyasının 1 Aralık 2010–9 Aralık 2011 dönemini kapsadığını belirtiyor. İkinci dosya daha sonraki tam ay sağlamıyor. Taradığım kaynaklarda bu perakendeciye ait doğrulanmış ilave tam ay veya ileri tarihli stok ve açık sipariş arşivi bulunmadı. Kaynağın işlemin fatura tarihini kaydettiği, giriş/yayın anını veya planlanan siparişi kaydetmediği sınırlama devam ediyor. [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) · [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) · [Özellik erişim sözleşmesi](../contracts/feature-availability-v1.json)

Günlük panelin bütün aylık toplamları canonical seriyle ve ürün referansı gerçekleşmeleriyle doğrulandı. İleri tarihli sepetler veya satışlar değiştirildiğinde tahmin değişmedi. Bağlantının kendi satışının karşı taraf oranından çıkarılması ve toplamı koruyan adayların bütün seri tahminlerinin toplamı ayrı örneklerle sınandı. Deney RAD FR-06/08 ve SDD §4.5 ile eşlenen çevrimdışı çalıştırıcıda kalıyor. [Deney kodu](../../backend/app/counterpart_revenue.py) · [Kesim testleri](../../backend/tests/test_counterpart_revenue.py) · [RAD/SDD izlenebilirliği](rad-sdd-izlenebilirlik.md)

```powershell
$dir = 'artifacts/evaluations'
uv run --project backend --locked --extra forecasting python -m app.counterpart_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json "$dir/selection-repeat-reference.csv" "$dir/control-repeat-reference.csv" "$dir/counterpart-revenue.json"
```

Yerel sonuç `artifacts/evaluations/goal-academic/counterpart-revenue.json`. SHA-256 `fee3962180c493d38703069af15aea82faa1980a1f9058a9f407ec2913127ff3`. Bütün modeller için WAPE, MAE, RMSE, bias ve gözlem sayısı yer alıyor.

Önceki ay başı ve sabit ufuk deneylerinin referans metrikleri ve gözlem sayıları aynı çıktı. PostgreSQL 16.16 ile 153 backend testi ve canlı FastAPI, worker ve Vite ile 9 Chrome testi geçti. Ruff ve değişen Python dosyalarının biçim kontrolü geçti. Yeni aday yayınlanmadı.
