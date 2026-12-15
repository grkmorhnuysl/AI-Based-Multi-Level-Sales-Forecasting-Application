# Ürün cirosundaki sıçramalar ne kadar öngörülebilir?

Dominick’s gevrek kategorisi, 194 ürün, USD. Önceki [karma model](cereal-residual.md) her başlangıçta yeniden eğitildi. 29 yıllık tahmin penceresi örtüşüyor ve daha önce incelendi. Her başlangıcın ağırlığı eşit. Kasım 1996’dan başlayan altı aylık pencere ayrı tutuldu. Bu sonuçlar GBP modeline genellenemez.

## Hatanın kaynağı

Geçmişte gözlenmiş son 26 haftanın ciro medyanı pozitif olan ve hedef ayı tam gözlenen serilerde aylık haftalık ortalama cironun bu medyanın 1,5 katını aşması sıçrama sayıldı. Kampanya işaretli satışların aylık ciro payı en az %25 olduğunda ay kampanya yoğun kabul edildi. Bu sınıflandırma yalnızca hata analizi içindir. Hedef ayın kampanya bilgisi modele verilmedi.

- Sıçramalar değerlendirilebilir ürün-ayların ortalama %12,73’ünde görüldü. Bunlar mutlak hatanın %54,99’unu ve eksik tahmin edilen toplam tutarın %80,98’ini oluşturdu.
- Kampanya yoğun ayların mutlak hata payı %53,04. Sıçrama ile kampanya yoğunluğunun birlikte görüldüğü ayların payı %47,15. Bu ilişki nedensellik göstermez.
- XGBoost geçmiş fiyat, ciro, aktif mağaza ve kampanya özellikleriyle sıçrama olasılığını tahmin etti. Ortalama Brier skoru 0,1045 oldu. Eğitimdeki genel sıçrama oranını kullanan sabit tahmin 0,1113 verdi. Düşük skor daha iyidir. Model 29 başlangıcın 25’inde sabit tahmini geçti.

## Ciroya etkisi

Sabit olasılığı aşan tahminlerde farkın yarısı oranında, en çok %20 artış denendi. İkinci aday aynı artışı uygulayıp ürün tahminlerini her ayın önceki toplamına ölçekledi. Tüm modellerin ciro skorları aynı ürün-aylarda, medyanı sıfır olanlar dahil hesaplandı.

| Model | Ortalama WAPE | Ortalama sapma | Ortalama RMSE | Daha düşük WAPE |
|---|---:|---:|---:|---:|
| Karma | %32,421 | −%11,77 | 12.989 | — |
| Sıçrama olasılığıyla artış | %32,456 | −%10,97 | 12.927 | 12/29 |
| Aylık toplam korunarak dağıtım | %32,425 | −%11,77 | 12.963 | 16/29 |

Sonraki sekiz yıllık başlangıçta toplamı koruyan aday %34,18’den %34,08’e iyileşti. İlk 21 başlangıçta %31,75’ten %31,80’e geriledi. Ayrı altı aylık karşılaştırmada %33,45 yerine %33,48 verdi. Yıllık başlangıçlarda %30 WAPE ve ±%10 sapma birlikte sağlanmadı. Olasılık sinyalini doğrudan ciro artışına çeviren iki yöntem de varsayılan modele eklenmedi.

## Tekrar çalıştırma

```powershell
$env:PYTHONPATH='backend;scripts'
backend/.venv/Scripts/python.exe scripts/cereal_spikes.py
backend/.venv/Scripts/python.exe -m pytest -q scripts -k 'cereal or hurdle_gbp or repeat_gbp'
```

[Deney](../../scripts/cereal_spikes.py) ve [testler](../../scripts/test_cereal_spikes.py). Başlangıç bazlı çıktılar artifacts/evaluations/repeat-gbp içinde cereal-spikes.csv ve cereal-spike-diagnostics.csv dosyalarındadır.
