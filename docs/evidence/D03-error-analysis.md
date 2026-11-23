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

### 23 Kasım — Yerel araştırma koşusu

Repo kökünden:

```powershell
backend/.venv/Scripts/python.exe -m app.simple_backtest canonical.csv profile.json fold.json research-v2 run-01
```

`fold.json` örneği (seri listesi geliştirme cutoff'unda sabitlenir):

```json
{
  "scope": "product",
  "entities": ["example"],
  "fit": {"start": "2023-01", "end": "2023-12"},
  "scoring": {"start": "2024-01", "end": "2024-12", "horizon": 12}
}
```

CLI doğrulanmış snapshot üzerinde `observations.jsonl` ve `report.json`
üretir. İkisi de kimlik içerebilir ve Git dışında tutulur. Tekrar koşmak
için yeni run ID gerekir. Segment sınırları eğitim penceresinden çıkarılır;
seri yaşı origin'e kadar görülen ilk kayıttan hesaplanır. En büyük hatalar
tutar ve toplam mutlak hata payıyla raporlanır. İşlem düzeyinde neden
analizi için gerçek sipariş ve fiyat kayıtları gerekir.

23 Kasım ikinci oturumu. Terfi, rolling, recency ve pooled yolları aynı
eğitim-kohortu doğrulayıcısını kullanıyor. Kısmi aylar eğitim ve skor
pencerelerinden çıkarılır. Rolling/recency her origin'de yalnız o ana
kadar bitmiş ayları alır. Eski rapor alanları korunur. D03.01 için ortak
metrik ve ham satır arayüzüne kalan uyarlamalar devam ediyor.
