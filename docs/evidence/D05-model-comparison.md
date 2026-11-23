# D05 — Origin sınırı ve özellikler

23 Kasım 2026. Aylık özellik deneyinde 1/2/3/6/12 lag, 3/6/12 ay
ortalama, medyan, dağılım ve sıfır oranı, son satıştan geçen ay sayısı
üretilir. Arada ay eksikse satır uygun sayılmaz. Lag-12 nedeniyle eğitim
satırı kalmayan seri sayısı raporlanır. Model karşılaştırması açık.

Günlük recency adayının 7/14/28/56 günlük pencereleri origin sonuna
sabitlendi. Yıllık özellik araştırması aynı yordamı origin için çağırabilir.
Sentetik regresyon hedef ayda eklenen aktivitenin feature değerlerini
değiştirmediğini doğruladı. Mevcut recency skorları yeni deney kanıtı değildir.

23 Kasım güncellemesi. `app.backtest_strategies.compare_strategies`
aynı fold ve aday kapsamıyla seasonal naive, recursive ve doğrudan
tahmini karşılaştırır. Doğrudan modellerin hedefleri origin'i aşmaz.
Recursive adımlar önceki tahmini kullanır. Adaylar lag, seviye, dağılım
ve seyreklik gruplarından birini çıkararak tekrar skorlanır. Test bir
sabit estimator arayüzüyle zaman sınırını ve aday eşleşmesini doğrular.
XGBoost gerçek veri koşusu ve log dönüşümü sapma deneyi açık.
