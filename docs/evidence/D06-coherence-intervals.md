# D06 — Tahmin aralığı araştırması

`app.backtest_intervals.evaluate_intervals` önceki, örtüşmeyen fold
artıklarından ufuk başına %80 ve %95 aralık yarıçapı öğrenir. Sonraki
skor satırlarında gözlenen kapsama ve ortalama genişlik üretilir.
Örnek yetersizse gerekçeli null döner. Alt sınır GBP için sıfıra kırpılır.
Örtüşen kalibrasyon ayları reddedilir. Aynı yöntem ve hedefin satırlarını
verme sorumluluğu çağırandadır. Dağılım değişimi veya bağımlı gözlemler
nedeniyle nominal kapsama garanti edilemez.

İlk regresyon sentetik veri üzerindedir. Gerçek veri kalibrasyonu açık.

23 Kasım ikinci oturumu. Şirket ve ülke artı bakiye satırları aynı
origin, hedef ve birimde eşleştirilir. Gerçek toplamı tutmayan kohort
reddedilir. Bottom-up ile şirket tahmini, geçmiş pay dağıtımıyla ülke
tahminleri kendi referanslarına karşı ölçülür. Sentetik örnekte toplam
tutarlılığı ve hata ölçümü doğrulandı. MinT için kovaryans kanıtı yok.
