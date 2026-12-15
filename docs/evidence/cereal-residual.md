# Karma tahminin geçmiş hatalardan düzeltilmesi

[Önceki deney](cereal-bias.md) · [Kod](../../scripts/cereal_residual.py) · [Testler](../../scripts/test_cereal_residual.py)

Dominick’s gevrek satışları, 194 ürün, USD. İlk 21 ve sonraki 8 yıllık tahmin başlangıcı aynı ağırlıkta. Kapanışları örtüşen bu pencereler daha önce incelendi. Kasım 1996 başlangıçlı altı aylık deneme yıllık tabloya dahil edilmedi.

| Yöntem | Ortalama WAPE | Ortalama sapma | Sapma ±%10 içinde | WAPE ≤ %30 ve sapma ±%10 içinde |
|---|---:|---:|---:|---:|
| Önceki karma model | %32,421 | −%11,77 | 9/29 | 0/29 |
| Önceki sınırlı düzeltme | %33,131 | −%6,89 | 22/29 | 0/29 |
| Öğrenilen düzeltme | %32,423 | −%13,43 | 7/29 | 1/29 |
| Öğrenilen paylar ve önceki sınırlı toplam | %33,175 | −%6,89 | 22/29 | 0/29 |
| Seçici %10 artış | %32,435 | −%11,75 | 9/29 | 0/29 |
| Seçici ve sınırlı artış | %32,422 | −%11,77 | 9/29 | 0/29 |

Her başlangıçta önceki tahminler arşivinden yalnızca hedef ayı kapanmış, gerçekleşmesi bilinen ve tahmini pozitif olan kayıtlar eğitime alındı. En az 1.000 örnek oluşana kadar karma tahmin korundu. 55. yüzdeliği öğrenen XGBoost gerçekleşen cironun tahmine oranını tahmin etti. Düzeltme ±%20 ile sınırlandı. İkinci model, %10 artışın geçmiş mutlak hatayı ne kadar azalttığını öğrendi. Artış yalnızca beklenen kazanç pozitifken uygulandı.

Öğrenilen düzeltme karma modeli 14 başlangıçta geçti. Temmuz 1992 tek başarılı başlangıçtı. Sonraki 8 başlangıçta WAPE %34,18’den %34,16’ya inerken sapma −%19,15’ten −%20,55’e çıktı. Seçici artış bu grupta sonucu değiştirmedi. Aynı toplam altında öğrenilen paylar önceki sınırlı düzeltmeyi yalnızca 11/29 kez geçti.

**Karar.** Yeni adaylar varsayılan model olmaya uygun bulunmadı. Bu çalışma GBP sonuçlarını değiştirmez. Bir sonraki incelemede büyük hataların hangi kısmının önceden duyurulmuş kampanya bilgisiyle açıklanabileceği araştırılabilir. Gerçekleşmiş kampanya bilgileri ileri tahmin girdisi olarak kullanılmamalı.

```powershell
$env:PYTHONPATH='backend;scripts'
backend/.venv/Scripts/python.exe scripts/cereal_residual.py
backend/.venv/Scripts/python.exe -m pytest -q scripts -k 'cereal or hurdle_gbp or repeat_gbp'
```

Çıktı artifacts/evaluations/repeat-gbp/cereal-residual.csv dosyasına yazılır.
