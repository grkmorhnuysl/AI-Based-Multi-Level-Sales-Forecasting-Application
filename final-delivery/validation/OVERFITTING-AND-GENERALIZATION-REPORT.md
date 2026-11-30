# Overfitting ve genelleme

2020–2023 için takvim yılı hedefleri ayrık, geçmiş eğitim pencereleri ortak. Ocak başlangıçları 12 ay kapalı ufuk kullanıyor. Temmuz başlangıçları bu karşılaştırmadan çıkarıldı. Önceden seçilen yöntemler ve referans aynı seri-ay kohortunda karşılaştırıldı. Yıl bazında WAPE, MAE, RMSE ve bias makine kaydındadır. [Yıllık kanıt](scientific-evidence.json)

| Kapsam | Geliştirme WAPE kazanılan yıllar | Tarihsel dış sinyal | Overfitting yorumu |
| --- | --- | --- | --- |
| Şirket | 2020, 2021 ve 2023. 2022'de %4,74 → %8,26 | 2024'te +0,40 puan, 2025 sekiz ayda −0,27 puan. Dönem çıkarma kazananı değiştiriyor. | Dönem duyarlılığı güçlü. Trend varsayımı, rejim farkı ve seçim etkisi ayrılamıyor. |
| İlçe | Üç yıl. 2022'de %11,13 → %11,86 | Aynı 99 ilçe ve Ocak–Ağustos ile 2024 −0,16, 2025 +1,64 puan. En yüksek cirolu on ilçenin çıkarılması 2024 tam yılın işaretini değiştiriyor. | Dönem ve ciro yoğunlaşması belirgin. Geliştirmeye aşırı uyum olasılığı açık. |
| Ürün | Dört yıl, 4,05–6,57 puan | 2.440 ortak SKU ile Ocak–Ağustos kazanımı 2024'te 4,88 ve 2025'te 3,09 puan. Üç yılda RMSE ayrıştı. | Yaygın mutlak hata kazanımı destekleniyor. Az sayıdaki yüksek cirolu SKU'da kuyruk riski güçlü. |
| Mağaza | Dört yıl, 4,35–6,06 puan. RMSE de dört yıl iyileşti. | 1.819 ortak mağazada 2024 5,58 ve 2025 6,29 puan. En çok iyileşen on mağaza çıkarılınca 2025 avantajı 6,66 puan. | Bu dört kapsamda aşırı uyum konusunda kaygı en düşük. Gelecek dönem ve yeni mağaza belirsizliği sürüyor. |

Pozitif fark Seasonal Naive eksi model WAPE'sidir. Önceki analizde kullanılan bir yıl/ay veya yüksek cirolu seri çıkarma kontrolleri geriye dönük bir duyarlılık incelemesidir. Korunan resmî sonuçlar tam özgün kohort üzerinden sunulur.

## Eğitim ve doğrulama kanıtı

`development-scores.json` zaman sıralı hedef dönem hatalarını, `development-summary.json` adayların birleştirilmiş geliştirme hatalarını saklıyor. Katman başına eğitim hata geçmişi, CatBoost öğrenme eğrisi veya aynı seçili modelin eğitim içi seri-ay hataları bu kanıt setinde bulunamadı. Uygulama model kökeni ve geliştirme skorunu saklıyor. Bu alanlardan güvenilir bir eğitim-doğrulama farkı üretilemez. Dönem duyarlılığı ve hata yoğunlaşması gözlendi. Klasik overfitting'in derecesi kesin ölçülemedi.

Bir sonraki araştırmada performansın sezona ve ciro grubuna göre izlenmesi önceden tanımlanabilir. Kullanılmış dönemlerle aday ayarlamak ve aynı sonuçları yeni bağımsız kanıt gibi sunmak seçim yanlılığını artırır. [Ana doğrulama](FINAL-SCIENTIFIC-VALIDATION.md) · [Ürünler](PRODUCT-ERROR-ANALYSIS.md)
