# Gevrek satışlarında aktif mağaza sayısı ve satış tutarı

[Önceki yöntem](cereal-pace.md) · [Eksik geçmiş deneyi](cereal-gap.md) · [Kod](../../scripts/cereal_stores.py)

Dominick’s gevrek kategorisi, mağazalar toplamında ürün başına aylık USD cirosu. 1990–1991 döneminde belirlenen 194 ürün korundu. Ocak 1992–Eylül 1993 arasında 21 ayrı başlangıçtan sonraki 12 ay tahmin edildi. Pencereler örtüşür ve daha önce görülmüş dönemleri içerir. Aşağıdaki ortalamalarda her başlangıca eşit ağırlık verildi.

| Yöntem | Ortalama WAPE | Ortalama sapma | Kampanya modelinden iyi | WAPE ≤ %30 ve mutlak sapma ≤ %10 |
|---|---:|---:|---:|---:|
| Önceki kampanya modeli | %33,38 | −%2,53 | — | 0/21 |
| Mağaza başına medyan | %31,83 | −%12,45 | 18/21 | 1/21 |
| Kırpılmış ortalama | %31,74 | −%13,16 | 17/21 | 2/21 |
| Kampanyasız tutar ve kampanya payı | %32,37 | −%6,82 | 20/21 | 0/21 |
| Geçmiş hatalarla düzeltilmiş ortalama | %32,02 | −%6,59 | 20/21 | 0/21 |

Aktif mağaza haftada ilgili üründen pozitif ciro kaydedilen mağazadır. Beklenen aktif mağaza sayısında son altı gözlenen haftanın ortalaması %75, son 26 gözlenen haftanın medyanı %25 ağırlık alır. Kırpılmış ortalama, 26 haftalık mağaza başına gelir serisinden en düşük iki ve en yüksek dört değeri çıkarır. Düzeltme sürümü, önceki 12 aydaki bir ay ileri tahminlerin sapmasını kullanır. Gözlenmeyen haftalar sıfır sayılmaz. Ürün-ay gerçekleşmesinin tüm haftaları biliniyorsa o satır tüm modeller için puanlanır.

## Sonuçların sınırları

Kırpılmış ortalama Haziran 1992 başlangıcında 2.100 satırda %29,68 WAPE ve −%8,76 sapma, Temmuz 1992 başlangıcında 2.088 satırda %29,56 WAPE ve −%9,99 sapma verdi. Bu iki pencerenin 11 ayı ortaktır. İkisinde de RMSE önceki kampanya modelinin üzerindeydi. Daha sıkı ±%5 sapma hedefi de sağlanmadı.

Ekim 1995 başlangıcında 12 aylık kırpılmış ortalama %38,31 WAPE ve −%16,97 sapma, düzeltmeli sürüm %38,49 WAPE ve −%13,92 sapma verdi. Kasım 1996 başlangıcında altı aylık düzeltmeli sürüm %36,52 WAPE ve −%8,59 sapma verdi. Ekim 1995 başlangıcındaki veri boşluğunda 26 gözlem toplamak için takvimde daha geriye gidildi. Hiçbir aday sürekli başarı göstermedi. Uygulamanın varsayılan modeli değiştirilmedi. Bu sonuçlar GBP verisine genellenemez.

## Tekrar çalıştırma

Yerel data/raw/dominicks/wcer-csv.zip dosyasıyla proje kökünde çalıştırılır. Çıktı artifacts/evaluations/repeat-gbp/cereal-stores.csv dosyasına yazılır.

```powershell
$env:PYTHONPATH='backend;scripts'
backend/.venv/Scripts/python.exe scripts/cereal_stores.py
backend/.venv/Scripts/python.exe -m pytest -q scripts/test_cereal_stores.py scripts/test_cereal_gap.py scripts/test_cereal_pace.py scripts/test_repeat_gbp.py scripts/test_hurdle_gbp.py
```
