# Gelecek ayların cirosu ve ay içi güncelleme

Online Retail II, GBP. Önceden incelenen tarihsel veride keşif sonuçlarıdır. Model ayarları bu dönemler incelenerek geliştirildi. Yeni bir bağımsız test gereklidir.

## Tek başlangıçtan ileri tahmin

Kasım 2010 sonunda sabitlenen kapsamlar. İlk karşılaştırma Aralık 2010–Kasım 2011 için tek başlangıçtan 12 ayı ölçüyor. İkincisi Mayıs 2011 sonunda tekrar eğitilen modelin Haziran–Kasım 2011 sonuçlarını gösteriyor. İki dönemin son altı ayı ortaktır.

| Kapsam | Ay | Mevsimsel WAPE | Aday WAPE | Aday sapma |
|---|---:|---:|---:|---:|
| Şirket | 12 | %11,46 | %11,46 | −%5,73 |
| 21 ülke | 12 | %18,91 | %18,91 | −%5,04 |
| 2.403 ürün | 12 | %93,55 | %69,89 | −%9,84 |
| 395 müşteri | 12 | %93,25 | %82,42 | −%13,65 |
| Şirket | 6 | %5,43 | %4,46 | −%1,73 |
| 21 ülke | 6 | %12,66 | %12,13 | −%1,55 |
| 2.403 ürün | 6 | %91,99 | %64,17 | +%12,24 |
| 395 müşteri | 6 | %88,78 | %72,30 | −%15,40 |

Şirket ve ülkelerde geçen yılın aynı ayı, ikinci yıl bilgisi varsa yıllık büyümenin yarısıyla düzeltilir. Ürün ve müşterilerde XGBoost son altı aylık normalize satışlardan farklı ufukları öğrenir. Grup cirosu geçmiş şirket payına göre ölçeklenir. İlk eğitimde yalnız altı aya kadar örnek olduğundan 7–12. aylar için doğrudan eğitim örneği yoktur. Deneysel aday uygulamanın varsayılan 12 aylık modelinin yerine geçirilmedi.

## Ay içi ürün güncellemesi

Aynı 2.403 ürün için her gün ve dönem başına 14.418 ürün-ay. Ay başı tahminleri selection-errors.csv ve control-errors.csv dosyalarından gelir. Yukarıdaki yıllık adaydan farklı başlangıç tahminleri kullanılır. Her gün o güne kadar gerçekleşen satışlara kalan ciro tahmini eklenir. Son 28 gün ile ay başı planı geometrik ortalamayla birleştirilir. Takvim ve tempo bütçesi %7 azaltılır. Bu oran deneysel bir tercihtir. Ölçütler dönem toplamlarıdır.

| Gün | Aralık–Mayıs WAPE | Sapma | Haziran–Kasım WAPE | Sapma |
|---:|---:|---:|---:|---:|
| 7 | 44,825% | 4,600% | 37,122% | -6,799% |
| 8 | 43,676% | 4,703% | 35,864% | -6,586% |
| 9 | 42,294% | 4,496% | 35,010% | -6,201% |
| 10 | 39,845% | 4,488% | 33,786% | -5,839% |
| 11 | 38,029% | 7,399% | 32,440% | -3,574% |
| 12 | 35,742% | 6,946% | 31,365% | -4,923% |
| 13 | 33,048% | 5,092% | 29,950% | -5,584% |
| 14 | 30,462% | 4,743% | 28,035% | -4,957% |
| 15 | 28,399% | 3,374% | 25,920% | -3,969% |
| 16 | 26,435% | 2,840% | 24,759% | -4,294% |
| 17 | 24,078% | 3,809% | 23,571% | -3,652% |
| 18 | 22,213% | 4,865% | 22,266% | -2,954% |
| 19 | 20,666% | 3,863% | 20,816% | -2,067% |
| 20 | 18,677% | 3,203% | 18,852% | -0,517% |
| 21 | 16,803% | 2,993% | 16,898% | -0,893% |
| 22 | 13,979% | 1,567% | 15,621% | -0,902% |
| 23 | 11,532% | 0,697% | 14,378% | -0,677% |
| 24 | 9,880% | 0,866% | 12,844% | 0,229% |
| 25 | 8,337% | 0,320% | 11,499% | -0,048% |
| 26 | 7,247% | 0,201% | 10,297% | -0,447% |
| 27 | 6,068% | 0,356% | 8,908% | -0,753% |
| 28 | 4,538% | 0,163% | 6,598% | -0,754% |

## Yeniden üretim

Proje kökünde PowerShell ile çalıştırılır.

```powershell
$env:PYTHONPATH='backend'
backend/.venv/Scripts/python.exe scripts/forward_gbp.py
backend/.venv/Scripts/python.exe scripts/daily_robust.py
```

artifacts/evaluations altında forward-gbp.csv tüm başlangıçları, product-plan.csv Aralık 2011–Kasım 2012 demo ürün tahminlerini, daily-robust.csv gün bazında hata toplamlarını içerir. Para alanları GBP’nin on binde biri cinsindendir. Demo döneminin tam gerçekleşmeleri bulunmuyor.
