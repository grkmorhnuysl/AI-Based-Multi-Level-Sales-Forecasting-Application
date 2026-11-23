# D03 — Ortak backtest altyapısı

23 Kasım 2026. Sabit origin motoru eğitim ve skor pencerelerini tam aylarla
doğrular. Adaylara origin'e kadar olan seri verilir. Terfi karşılaştırması
ortak satır üreticisini kullanır ve önceki metrik alanlarını korur. Ham
satırlar yöntem adıyla, yeni bir yerel JSONL dosyasına yazılabilir.
Kimlik içeren çıktılar Git tarafından yok sayılan
`artifacts/evaluations/v2/<experiment-id>/` altında tutulmalıdır.

Sentetik 24 aylık örnekte seasonal naive ve medyan aynı satırlarda
karşılaştırıldı. Elle hesaplanan MAE ve bias eşleşti. Gelecek actual değerleri
değiştiğinde 12 adımlık tahminler değişmedi. Kısmi ay ve sıfır payda
durumları doğrulandı. Python 3.12 ile 7 hedefli test ve Ruff geçti.

Rolling, recency ve pooled entegrasyonu ile gerçek veri segment analizi açık.
