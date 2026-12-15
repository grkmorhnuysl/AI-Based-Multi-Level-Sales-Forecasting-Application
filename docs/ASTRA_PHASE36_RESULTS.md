# Kampanya döngüleri, uyarılar ve tutarlar · 14 Aralık 2026

Kaynak Kilts Center for Marketing at the University of Chicago Booth School of Business, Dominick’s wcer, akademik araştırma. [Önceki deney](ASTRA_RIVAL_RESULTS.md) ile aynı 29 örtüşen ve görülmüş başlangıç, 194 UPC, USD. Her başlangıçta 12 ay birlikte tahmin edildi. 67.512 hücrenin 52.938'i ölçülebilir. Tam haftası olmayan ürün-ay bilinmiyor. WAPE başlangıçların eşit ağırlıklı ortalaması, diğer parasal ölçüler ve yönlü toplam bias ölçülebilir hücreler üzerinden hesaplandı. Zaman bilgili bağımsız perakende doğrulaması sağlanmadı. Uygulamanın GBP varsayılanı korunuyor.

## [CER-PHASE-36](ASTRA_PHASE36_PROTOCOL.md)

Son 104 haftada hedef haftasıyla aynı fazdaki geçmiş 4, 6, 8, 13, 26 ve 52 haftalık döngülerin kampanya yoğunluğu ve sıçrama sıklığı kullanıldı. Birincil aday family ayrıca aynı UPC önekli diğer kodların kampanya oranını kullanır. Kod öneki marka kanıtı değildir. Yalnız sıçrama olasılığına yeni bilgi verildi. Eski local olasılıkları, tahminleri, eşikleri ve ürün sırası her başlangıçta birebir yeniden üretildi.

| Yöntem | WAPE % | Bias % | MAE USD | RMSE USD | Brier |
|---|---:|---:|---:|---:|---:|
| middle | 32,421 | −11,05 | 4.950,45 | 12.921,35 | — |
| local | 32,127 | −11,62 | 4.907,12 | 12.887,40 | 0,10167 |
| family | 32,015 | −11,30 | 4.889,48 | 12.832,31 | 0,09959 |
| own, yalnız ürünün kendi geçmişi | 31,992 | −11,20 | 4.886,05 | 12.822,71 | 0,09938 |

family 24, own 28 başlangıçta local karşısında hem WAPE hem Brier iyileştirdi. Her dört modelde WAPE ≤ %30 geçişi **0/29**. En iyi görünen own, önceden kaydedilmiş ablasyondur. middle karşısında %1,30 MAE kazancı yetersiz. own standart sapma 1,58 puan, en kötü %36,52. İlk 21 başlangıç %31,39, son 8 başlangıç %33,58. İlk üç ay %28,66, sonraki dokuz %33,15. local karşısında ortalama WAPE farkı için 2.000 eşleşmiş UPC yolu bootstrap %95 aralığı own [−0,191, −0,076], family [−0,174, −0,052] puan. Ürün yolları birlikte çekildi, zaman şokları ve model seçimi belirsizliği kapsanmadı.

## [CER-ALERT-37](ASTRA_ALERT_PROTOCOL.md)

Sadece tanı. Gerçekleşmiş olay sınıfı bilindiğinde, local tahminini uyarı gelen hücrelerde sıçrama medyanıyla değiştirme kuralının beklenen kaybı hesaplandı. Olay sınıfı içinde her hücrenin eşit uyarı olasılığı olduğu varsayıldı. Her başlangıç için beklenen mutlak hata, başlangıç hatası artı duyarlılık çarpı olaylardaki toplam hata değişimi artı yanlış pozitif oranı çarpı olay dışındaki toplam hata değişimidir. Beklenen WAPE değeri %30 altında olan en az 24 başlangıç için gereken duyarlılık cebirsel hesaplandı.

| Olay olmayanlarda yanlış alarm | Gereken duyarlılık | %50 duyarlılıkta beklenen WAPE | %50 duyarlılıkta geçen |
|---|---:|---:|---:|
| %0 | %43,2 | %28,04 | 25 |
| %1 | %48,5 | %28,64 | 24 |
| %5 | %84,4 | %31,02 | 7 |
| %10 | Olanaksız | %34,00 | 0 |

Ayrı bir sıralama tanısında, her başlangıcın gerçek etiketlerinden hesaplanan ROC eğrisinde eşit puanları bölmeden %1 yanlış pozitif sınırında local %7,51, own %8,35, family %8,18 duyarlılık verdi. %5 sınırında sırasıyla %16,33, %19,32 ve %19,52. 5.927 olay tekrarlı hücreler içeriyor. Bu tanıda üretim eşiği seçilmedi. Olayların parasal etkileri farklı olduğundan yukarıdaki homojen uyarı varsayımı gerçek model için zorunlu alt sınır sayılamaz. Daha değerli olayları yakalayabilen bir tahmin ayrı incelenmeli.

## [CER-SIZE-38](ASTRA_SIZE_PROTOCOL.md)

own seçimi önceki sonuçlar görüldükten sonra yapıldı. Olasılık tahminleri sabitken aynı döngü özelliklerini sadece sıçrama, sadece normal veya her iki tutar modeline vermek sırasıyla %31,9943, %31,9948 ve %31,9966 WAPE verdi. Her iki tutara eklenen ana adayın own karşısındaki fark aralığı [−0,0035, +0,0118] puan. Sıçrama medyanı MAE 12.727,16 → 12.727,36 USD. Tekrar bilgisi koşullu tutarı iyileştirmedi. Bu adaylar elendi.

## Denetim ve tekrar üretim

Yerel başlık incelemesinde wcer SALE ve PRICE için önceden kayıt zamanı yok. DataCo ve Olist siparişleri başka işletmelerin kayıtları. Online Retail II için [özellik sözleşmesi](contracts/feature-availability-v1.json) geçerli. Gelecek satış, fiyat ve kampanya alanlarını değiştirme, boş haftalar, kod grubu, yanlış alarm maliyeti ve olasılık eşitlikleri test edildi. 150 test geçti, bir bağımlılık uyarısı. MMO 2025 ve Iowa 2022+ kapalı.

Önceki 33. deney dosyaları ile proje kökünde backend sanal ortamından çalıştır. Model süreleri 94 ve 99 saniye. Her başlangıç ayrı NPZ dosyasında saklanır. phase36 altındaki products.csv ürün toplamlarını, origins.csv başlangıç sonuçlarını, size38 altındaki roc_diagnostic.csv sıralama tanısını, alert37/expected.csv tüm varsayımsal sonuçları içerir.

    python scripts/astra_phase36.py
    python scripts/astra_phase36_report.py artifacts/evaluations/astra/phase36/101ef3804fbd1610
    python scripts/astra_alert37.py
    python scripts/astra_size38.py
    python scripts/astra_size38_report.py artifacts/evaluations/astra/size38/a09b77d15d4be750

## [CER-COST-39](ASTRA_COST_PROTOCOL.md)

own ile koşullu sıçrama medyanı arasındaki mutlak kayıp farkı, sadece 12 aylık hedefi kapanmış geçmiş tahminler üzerinden öğrenildi. Tekrarlanan ürün-ay hedefleri eğitimde ters tekrar sayısıyla ağırlıklandırıldı. Önceki 12 başlangıçta eğitim mümkün değildi. Sonraki 17 başlangıçta karar kuralı sıfır değişiklik yaptı. Bu alt kümede own ve cost eşit WAPE %32,279 ve birleşik bias −%15,65. 29 başlangıçta her ikisi de %31,992. Ek kazanç yok. Sıfır değişiklik, hiçbir hücrede kazanç olamayacağını göstermez.

Sonradan yapılan hata incelemesinde eğitim mümkün olan 17 başlangıçta 25.157 uygun ve ölçülebilir hücrenin 3.578'inde koşullu sıçrama medyanına geçmek hatayı azaltırdı. Olasılığı en az %50 olan 305 hücrenin 154'ünde iyileşme görülüyor. Bu alt grubun toplam mutlak hata düşüşü tüm örtüşen pencerelerde yalnızca 9.717 USD. Bu gözlemden eşik seçilmedi. Kontrollü testte geçmişte alternatifin kazancı belirgin olduğunda karar kuralının değişiklik yapabildiği ve kapanmamış yolları yok saydığı doğrulandı. Tamamlanan deneyler sonrasında 151 test geçti.

    python scripts/astra_cost39.py

Çıktı artifacts/evaluations/astra/cost39/02d24d53bb848c4f. Aynı olasılık eşiğini tarama. Yeni girdi için ilk tercih, tahmin tarihinde bilindiği doğrulanabilen perakende promosyon planı ve sipariş kayıtları. Aynı kaynaktan başka dönem kullanılırsa görülen başlangıçları bağımsız sayma.
