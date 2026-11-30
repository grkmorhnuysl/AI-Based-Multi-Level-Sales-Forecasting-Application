# Nihai bilimsel doğrulama

30 Kasım 2026. Denetim tabanı `912e37c`. Tarihsel skorlar sabit tahminler üzerinde salt okunur biçimde yeniden hesaplandı. Test kohortları ve yöntemler sözleşmelerindeki haliyle kullanıldı.

| Iowa kapsamı | Aşama 5 2024 WAPE | 2025 Ocak–Ağustos WAPE |
| --- | ---: | ---: |
| Şirket | %4,76 | %5,98 |
| İlçe | %10,86 | %9,69 |
| Ürün | %24,40 | %25,06 |
| Müşteri mağazası | %23,21 | %22,27 |

Sekiz referans değerin tamamı iki ondalıkta eşleşti. WAPE, MAE, RMSE ve bias Seasonal Naive ve seçilen yöntem için özgün kayıtlarla eşleşti. 2025'te yalnız 1.627.818 ham satırlık doğrulanmış sekiz ay kullanıldı. Tahmin dosyasının tamamı bütünlük için özetlendi. Eylül–Aralık gerçekleşmeleri karantinada kaldı. [Sayısal kanıt](scientific-evidence.json)

## Deney kapsamı

- **Özgün uygulama:** Online Retail II, GBP, ülke, SKU ve e-ticaret müşterisi. Kronolojik geliştirme eğitimi 2009-12–2010-11, doğrulama 2010-12–2011-05, kilitli test 2011-06–2011-11. Daha sonraki demo eğitimi ayrı işlem. [Özgün teknik rapor](../../docs/delivery/rapor.pdf)
- **Iowa tarihsel kanıt:** Özgün 2018 ve özgün 2024 ayrı sözleşme, seri seçimi ve başlangıçlara dayanır. Beşinci aşama 2024 ayrı mühürdür. 2025 model parametreleri için eğitim geçmişi 2024'ü içerdi. Yöntem seçimi aynı geliştirme araştırmasından geldi. Bu dönemlerin tamamı bugün görülmüş sonuçlardır. [Deney sözleşmesi](../../docs/contracts/iowa-phase-five-v1.json)
- **Genelleme:** 2020–2023 ocak başlangıçları ayrı 12 aylık hedeflerdir. Eğitim kümeleri örtüşür ve model seçimi bu yılları içerir. Geliştirme içi sağlamlık sonuçları ikinci bir bağımsız test oluşturmaz. [Genelleme raporu](OVERFITTING-AND-GENERALIZATION-REPORT.md)

WAPE, toplam mutlak ciro hatasının toplam gerçekleşen ciroya oranıdır. Seri-ay düzeyinde hesaplanır ve teorik olarak %100'ü aşabilir. Yüksek ciro ağırlığına sahiptir. MAE ve RMSE USD/GBP birimindedir. Bias bu denetimde tahmin eksi gerçek değer toplamının toplam ciroya oranıdır. [Sızıntı denetimi](DATA-LEAKAGE-AUDIT.md) · [Ürün hata analizi](PRODUCT-ERROR-ANALYSIS.md)

Arşiv `test-scores.json` dosyalarında doğrulanan özgün 12 aylık WAPE'ler şirket, ilçe, ürün ve mağaza sırasıyla 2018'de **%5,24 / %12,40 / %20,87 / %23,56**, özgün 2024'te **%3,97 / %9,37 / %23,85 / %23,42**. Bu iki dizi üstteki Aşama 5 sonuçlarının koşullarını paylaşmaz. [Özgün protokol](../../docs/contracts/iowa-long-history-v1.json)
