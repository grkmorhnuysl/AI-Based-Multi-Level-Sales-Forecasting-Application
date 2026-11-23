# D06 — Tahmin aralığı araştırması

`app.backtest_intervals.evaluate_intervals` önceki, örtüşmeyen fold
artıklarından ufuk başına %80 ve %95 aralık yarıçapı öğrenir. Sonraki
skor satırlarında gözlenen kapsama ve ortalama genişlik üretilir.
Örnek yetersizse gerekçeli null döner. Alt sınır GBP için sıfıra kırpılır.
Örtüşen kalibrasyon ayları reddedilir. Aynı yöntem ve hedefin satırlarını
verme sorumluluğu çağırandadır. Dağılım değişimi veya bağımlı gözlemler
nedeniyle nominal kapsama garanti edilemez.

İlk regresyon sentetik veri üzerindedir. Gerçek veri kalibrasyonu açık.
