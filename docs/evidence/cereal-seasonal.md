# Gevrek satışlarında mevsimsellik ve satış sıçramaları

[Önceki model](cereal-signals.md) · [Kod](../../scripts/cereal_seasonal.py) · [Testler](../../scripts/test_cereal_seasonal.py)

Dominick’s, 194 sabit ürün, USD. Ocak 1992–Eylül 1993 arasındaki her kapanış öncesinde sonraki 12 ay tahmin edildi. 21 başlangıcın sonuçları eşit ağırlıkla özetlendi. Pencereler örtüşüyor ve daha önce incelendi. Bu sonuçlar bağımsız test veya GBP modeli doğrulaması değildir.

## Sonuç

| Yöntem | Ortalama WAPE | Ortalama sapma | %30 WAPE ve ±%10 sapmayı geçen başlangıç |
|---|---:|---:|---:|
| XGBoost medyan | %31,576 | −%11,31 | 2/21 |
| Kategori takvimi | %31,851 | −%11,21 | 1/21 |
| Ürün takvimi | %31,754 | −%11,27 | 2/21 |
| Kategori ve ürün takvimi | %31,567 | −%11,23 | 2/21 |
| Birleşik takvim ve satış sıçraması düzeltmesi | %31,631 | −%9,58 | 0/21 |
| Birleşik takvim ve yarım düzeltme | %31,568 | −%10,40 | 2/21 |
| Birleşik takvim ve iki kantilin ortalaması | %31,751 | −%8,87 | 0/21 |

Birleşik takvim ile iyileşme 0,009 puandan az. Haziran ve Temmuz 1992 başlangıçları sırasıyla %29,66 ve %29,74 WAPE verdi. İki pencere 11 ayı paylaşıyor. Yeni yöntem hiçbir ek başlangıçta iki eşiği birden geçmedi. Uygulama varsayılanı korundu.

## Deney tasarımı

Önceki iki yılın her birinde en az dokuz tam ayı bulunan ürünlerin haftalık satış hızını kendi medyanlarına böldük. Uç değer etkisini sınırlayıp mevsimsel oranları kategori ve ürün düzeyinde hesapladık. Birleşik takvimde logaritmik ağırlıklar %75 kategori ve %25 ürün. Yeniden dağıtım ürünün dönem toplamını koruyor. Eksik gerçekleşmeli aylar skor dışında kaldığından ölçülen sapma az da olsa değişebilir.

Ek deney son 52 gözlenen haftanın 10., 50. ve 90. yüzdelikleriyle pozitif asimetriyi hesaplıyor. Düzeltme en çok %20. Tüm adaylarda tahmin sonrası satışlar girdi dışında tutuluyor. İleri dönem verilerini silen test yedi çıktının değişmediğini doğruluyor.

Ekim 1995 başlangıcında birleşik takvim 12 aylık WAPE’yi %37,08’den %36,79’a düşürdü. Sapma −%17,23 ve kapsam %67,87. Kasım 1996 başlangıcında altı aylık WAPE %33,19’dan %32,98’e indi. Sapma −%21,09 ve kapsam %63,75. Bu iki dönem de daha önce görüldü.

## Hata sınırı

Yalnızca tanı amacıyla gerçekleşen tutarların tahmine oranını, tahmin tutarıyla ağırlıklandırılmış medyan üzerinden hesapladık. Medyan modelin ürün payları aynı kaldığında ay başına en iyi ortak çarpanla bile ortalama WAPE %30,48 oldu. 16 başlangıçta %30 aşıldı. Her ürüne ayrı bir çarpan verip o ürünün aylık dağılımını koruyunca sınır %24,83 oldu. İki hesap da gelecekteki gerçek değerleri kullanır. Tahmin başarısı olarak yorumlanamaz. Sonraki deney için ürünlerin birbirine göre ciro payını açıklayan bilgilere öncelik verilmeli.

## Çalıştırma

Proje kökünde data/raw/dominicks/wcer-csv.zip arşiviyle çalışır. Çıktı artifacts/evaluations/repeat-gbp/cereal-seasonal.csv dosyasına yazılır.

```powershell
$env:PYTHONPATH='backend;scripts'
backend/.venv/Scripts/python.exe scripts/cereal_seasonal.py
backend/.venv/Scripts/python.exe -m pytest -q scripts/test_cereal_seasonal.py scripts/test_cereal_signals.py scripts/test_cereal_stores.py scripts/test_cereal_gap.py scripts/test_cereal_pace.py scripts/test_repeat_gbp.py scripts/test_hurdle_gbp.py
```
