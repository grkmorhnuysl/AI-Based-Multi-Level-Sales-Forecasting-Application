# D02 veri kalitesi — 21 Kasım 2026

## D02.01

`backend/app/data_quality.py` kaynak profilinin canonical SHA-256 değerini,
satır ve dışlama toplamlarını doğrular. Kimliksiz, deterministik özet:
[D02-quality-summary.json](D02-quality-summary.json). Ham kimlikler yayımlanmaz.

Mevcut Online Retail II verisinde 1.041.670 pozitif satış satırı ve
20.972.594,5680 GBP toplamı bulundu (kısmi son ay dahil; model skoru değildir).
Tutar çarpımı, iptal faturası ve mükerrer kaynak anahtarı ihlali yok.
33.759 aynı içerikli ek satır şüphesi var; işlem anahtarı kanıtı olmadığından
hiçbiri silinmedi. Eksik müşteri kimliği 236.121 satır (%22,6675), cironun
%15,3971'i; ürün, fatura ve ülke kimliklerinde boş değer yok.

Kaynak profilinde 19.494 iptal, 3.457 pozitif olmayan miktar ve 2.750
pozitif olmayan fiyat dışlaması var. Bunlar sırayla uygulanan, birbirini
dışlayan nedenlerdir; bağımsız iade/iptal sayımı olarak toplanıp yorumlanmaz.
GBP kaynak politikasından gelir; CSV'de satır bazlı döviz sütunu yoktur.
24 tam ay ve kısmi Aralık 2011 kayıtlı. Tamlığı bildirilmemiş boş ay
`unknown`, tam olduğu bildirilmiş boş ay sıfır satış sayılır. Stok kanıtı
olmadan sıfır satış sıfır talep olarak yorumlanmaz.

Tekrar üretim (backend dizini):
```powershell
.venv/Scripts/python.exe -m app.data_quality ../data/canonical/online_retail_II.csv ../data/canonical/online_retail_II.profile.json
.venv/Scripts/python.exe -m pytest tests/test_data_quality.py tests/test_retail_workbook.py tests/test_canonical_csv.py -q
```

15 test geçti; Ruff kontrolü ve format geçti. `uv` önbellek yazımı ortam
izni nedeniyle başarısız oldu; kurulu `.venv` araçlarıyla doğrulandı.
Yeni bağımsız veri/test yok; D02.03 ve D01.03 açık kalır.

## D02.02

Pozitif brüt satış hedefi korunuyor. Kalite aracı farklı/net ciro politikasını reddeder; GBP alanlarına farklı hedef yazamaz. İptal faturası, negatif miktar/fiyat/tutar, sıfır fiyat ve tutar çarpımı uyumsuzluğu regresyonları eklendi. 22 test ve Ruff geçti. Net ciro istenirse ayrı sözleşme/model hedefi gereklidir; bu çalışmada açılmadı.
