# D01 — V2 protokol uygulaması

17 Kasım 2026. [Karar ve alan sözleşmesi](../decisions/D01-evaluation-policy.md).

## Yapılan

- Yıllık sabit origin ve aylık h=1 için ayrı deney kimlikleri oluşturuldu.
- Kullanıcının sınır belirleme yetkisiyle ürün/yıllık WAPE %30, mutlak bias
  %10; ürün/aylık WAPE %25, mutlak bias %5 sınırları kaydedildi. Her ikisinde
  yüksek hacimli/seyrek segment göreli MAE kötüleşme sınırları %5/%10.
- Hedef/birim, aday bütçesi, zaman pencereleri, origin'ler, coverage,
  kohort cutoff'u ve görülmüş dönemler için çevrimdışı doğrulayıcı eklendi.
- Model seçimi/kalibrasyon parametrelerini protokol, validation, kaynak
  ve bağımlılık hash'lerine bağlayan seçim mühürü eklendi. Mevcut dosyanın
  üzerine yazma ve sonradan parametre/eşik değişikliği reddedilir.
- V1 çalışma zamanı korunarak v2 yayın/tek kullanımlık test işi D07'ye ayrıldı.

## Doğrulama

```powershell
backend/.venv/Scripts/python.exe -m pytest --noconftest backend/tests/test_experiment_v2.py backend/tests/test_baselines.py -q
backend/.venv/Scripts/ruff.exe check backend/app/experiment_v2.py backend/tests/test_experiment_v2.py
backend/.venv/Scripts/ruff.exe format --check backend/app/experiment_v2.py backend/tests/test_experiment_v2.py
```

**25 test geçti**: 20 v2 protokol testi ve 5 mevcut baseline testi. Ruff
lint/format ve Git whitespace kontrolü geçti. Normal Pytest başlatıcısı
ortak `conftest.py` içindeki `psycopg_binary` yüklenirken Windows Uygulama
Denetimi tarafından engellendi. Bu yüzden DB fixture'ı gerektirmeyen bu
testler `--noconftest` ile çalıştırıldı; DB/API/worker entegrasyonlarının
geçtiği iddia edilmiyor. Paket veya sistem güvenlik ayarı değiştirilmedi.

Testler; yanlış birim/ufuk, aday bütçesi aşımı, NaN/sonsuz/negatif eşikler,
eksik iş kararı, çakışan dönem, cutoff/origin sızıntısı, eksik/kısmi ay,
son 12 ay koşulu, yeni hash verilmesine rağmen görülmüş testin reddi,
parametre mutasyonu, protokol değişikliği ve üzerine yazma reddini kapsar.
Sentetik fixture gerçek tahmin başarısı kanıtı değildir.

CLI kontrolü iki deney için veri kimliği, kohort hash'i, bağımsız test
beyanı ve dönemler eksik gerekçeleriyle beklenen **çıkış 2** döndürür.
İş eşikleri artık eksik değildir.

## Açık kalan

D01.02'nin gerçek validation seçimini kilitleme adımı D03/D04 sonrasında
uygulanacak; altyapı hazır. D01.03 için görülmemiş en az 36 tam aylık ciro
verisi henüz yok. D02 yerel veri kalite raporu ve kaynak manifestiyle
devam edebilir. Model eğitilmedi, bağımsız test açılmadı, varsayılan yöntem
değişmedi. Oturum başında mevcut olan `forecast_metrics.py` ve testine
dokunulmadı; bunların D03 kabulü bu kanıtın kapsamında değil.
