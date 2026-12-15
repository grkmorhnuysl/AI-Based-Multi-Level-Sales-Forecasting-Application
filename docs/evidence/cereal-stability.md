# Tahmin iyileştirmeleri ne kadar istikrarlı?

**Karar:** Gevrek satışlarında iki XGBoost tahmininin ortalaması, kampanya modelinin WAPE’sini her başlangıçta düşürdü. Toplam ciroyu sistematik olarak eksik tahmin ediyor. Yıllık %30 WAPE ve ±%10 sapma sınırları düzenli sağlanmadığından varsayılan modeli değiştirmeyi önermiyorum.

## 194 ürün ve 18 yöntem · USD

Aynı 194 ürünün haftalık satışlarından her başlangıçta 12 ay ileri tahmin yapıldı. Modeller aynı gözlenebilir ürün-aylarla puanlandı. İlk 21 başlangıç Ocak 1992–Eylül 1993, sonraki 8 başlangıç Ekim 1995–Mayıs 1996 döneminde. Her başlangıç eşit ağırlıkta. Ürün-ay kapsamı ilk grupta %75,73–94,07, ikinci grupta %60,05–67,87. Eksik haftalar sıfıra çevrilmedi. Dönemler kendi gruplarında örtüşür. Sonraki grupta satış kapsamı değiştiği için bozulmanın nedenini yalnızca modele bağlayamayız.

| Model | İlk grup WAPE | Sonraki grup WAPE | En kötü WAPE | Kampanya modelini geçtiği başlangıç | İki sınırı sağladığı başlangıç |
|---|---:|---:|---:|---:|---:|
| Kampanya modeli | %33,38 | %36,71 | %42,98 | — | 0/29 |
| Mağaza başına kırpılmış ortalama | %31,74 | %34,69 | %38,31 | 24/29 | 2/29 |
| XGBoost medyan | %31,58 | %34,29 | %37,08 | 26/29 | 2/29 |
| XGBoost 50. ve 60. yüzdelik ortalaması | %31,75 | %34,18 | %37,42 | 29/29 | 0/29 |
| Medyan ve birleşik mevsimsellik | %31,57 | %34,02 | %36,79 | 28/29 | 2/29 |
| Mevsimsellik ve yarım sıçrama düzeltmesi | %31,57 | %33,94 | %36,92 | 28/29 | 2/29 |

- Tüm adaylarda %30 WAPE ve ±%10 sapma birlikte yalnızca Haziran ve Temmuz 1992 başlangıçlarında sağlanabildi. Bu iki pencere 11 ayı paylaşıyor. ±%5 sapmayla birlikte hiçbir geçiş yok.
- İki yüzdeliğin ortalamasında WAPE’nin başlangıçlar arası standart sapması ilk grupta 1,05, sonrakinde 1,85 puan. Kampanya modelinde 1,50 ve 3,37 puan. Son 52 gözlem haftasındaki cirosuna göre en büyük 10 ürünü her başlangıçta puanlamadan çıkarınca da 27/29 kez daha iyi. Bu duyarlılık analizi hedef hesabına dahil edilmedi.
- Aynı ortalama modelin sapması ilk grupta −%8,95, sonraki grupta −%19,15. ±%10 sapma sınırını yalnızca 9/29 kez korudu. Kampanya modeli 27/29 kez korudu. Ortalama RMSE de iki grupta kampanya modelinden daha kötü. Büyük hatalar ve sistematik eksik tahmin hâlâ sorun.
- Çakışmayan üç örnek olarak Ocak 1992, Ocak 1993 ve Ekim 1995’te bu ortalamanın WAPE’si %32,60, %31,58 ve %37,42. Kampanya modeli %33,11, %31,83 ve %42,98 verdi.
- Kasım 1996’dan başlayan ayrı altı aylık karşılaştırmada ortalamanın WAPE’si %33,45, sapması −%18,51. Kampanya modeli %37,70 ve −%7,34 verdi. Bu sonuç yıllık sayımlara katılmadı.

## Hangi iyileştirme tekrarlanıyor?

Her ürünün tüm dönemlerdeki hatalarını birlikte tutarak 2.000 kez ürünleri iadeli örnekledik. Aynı örnekler iki modelde de kullanıldı. Aşağıdaki aralıklar ortalama WAPE farkının 2,5 ve 97,5 yüzdelikleridir. Negatif değer ilk yöntemin lehine. Bunlar ürün seçimine duyarlılığı anlatır. Gelecek dönem garantisi vermez.

| Karşılaştırma | İlk grup, puan | Sonraki grup, puan |
|---|---:|---:|
| İki yüzdeliğin ortalaması − kampanya modeli | −2,30 ile −1,09 | −3,63 ile −1,61 |
| XGBoost medyan − kırpılmış ortalama | −0,31 ile −0,03 | −0,67 ile −0,19 |
| Birleşik mevsimsellik − XGBoost medyan | −0,13 ile +0,11 | −0,41 ile −0,13 |

Mevsimsellik eki ilk grupta 11/21, sonraki grupta 6/8 kez medyanı geçti. İlk gruptaki ortalama fark yalnızca 0,009 puan. Kampanya modeline kıyasla görülen kazancın tamamı mevsimsellikten gelmiyor.

## Online Retail II · GBP

Ayrı bir kontrol olarak önceki [altı aylık karşılaştırmadaki](repeat-gbp.md) yedi başlangıcın kayıtları incelendi. Müşteri karma modeli 7/7 kez XGBoost’u geçti. Ortalama WAPE %77,79’dan %76,00’a indi. Ürün takvim modeli 1/7 kez geçti, ortalama WAPE %63,22’den %64,96’ya çıktı. Bu verilerde yıllık bağımsız test yok.

Önceki günlük güncelleme kayıtlarında 15. gün WAPE ≤ %30 koşulunu 10/12 ay, ±%5 sapma ile birlikte 4/12 ay sağladı. 18–28. günlerde WAPE bütün aylarda %30’un altında. İki sınır birlikte en çok 25. ve 26. günlerde 11/12 ay sağlandı. Bunlar ay içinde gerçekleşen satışların bilindiği tahminlerdir.

## Tekrar çalıştırma

Proje kökünde, yerel data/raw/dominicks/wcer-csv.zip dosyasıyla çalışır.

```powershell
$env:PYTHONPATH='backend;scripts'
backend/.venv/Scripts/python.exe scripts/cereal_stability.py
backend/.venv/Scripts/python.exe -m pytest -q scripts/test_cereal_stability.py scripts/test_cereal_seasonal.py scripts/test_cereal_signals.py scripts/test_cereal_stores.py scripts/test_cereal_gap.py scripts/test_cereal_pace.py scripts/test_repeat_gbp.py scripts/test_hurdle_gbp.py
```

[Betik](../../scripts/cereal_stability.py) artifacts/evaluations/repeat-gbp/stability içinde origins.csv, summary.csv ve errors.npy üretir. Önceki mağaza, fiyat ve mevsimsellik deneylerindeki 414 satırın WAPE değerleri birebir yeniden üretildi. GBP kontrolleri artifacts/evaluations/repeat-gbp/stability.csv ve artifacts/evaluations/daily-robust.csv üzerinden yapıldı. Bu dönemler artık görülmüştür.
