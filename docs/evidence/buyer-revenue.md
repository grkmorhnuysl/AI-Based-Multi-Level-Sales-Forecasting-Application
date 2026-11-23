# Aylık ürün cirosunda alıcı ve sipariş hareketleri

Online Retail II üzerinde Kasım 2010 sonunda belirlenen 2.403 ürün için her ay kapandıktan sonra bir sonraki ayın cirosu tahmin edildi. Her altı aylık pencere 14.418 ürün-ay içerir. Eğitimde yalnız tahmin başlangıcına kadar bilinen alıcı, fatura, satış günü ve ciro değerleri kullanıldı. Denenen aileler günlük satış hızı, mevsimsel düzeltme, haftalık kayan eğitim pencereleri, kantil regresyonu ve logaritmik hedefli XGBoost oldu.

Aralık 2010–Mayıs 2011 döneminde çarpanlar tahmin toplamını gerçekleşen ciroya eşitleyecek şekilde öğrenildi. Adaylar aynı dönemde mutlak sapması en fazla %5 olanlar arasından en düşük WAPE ile seçildi. Kalibrasyon döneminde sıfıra yakın sapma beklenir. Seçilen aday ürün tahminlerini, önceki 56 günün cirosu ve geçen yılın mevsimselliğinden kestirilen kohort toplamına kısmen yaklaştırır. Haziran–Kasım 2011 karşılaştırmasında çarpan ve yöntem sabit tutuldu.

| Yöntem | Seçim WAPE | Sonraki altı ay WAPE | Sonraki altı ay toplam sapma |
|---|---:|---:|---:|
| Son 12 ay medyanı | %66,82 | %56,02 | −%15,89 |
| Seçilen model | %54,08 | %45,82 | −%3,56 |

Her iki dönemde de %25 WAPE hedefi kaçırıldı. Sonraki altı ay daha önceki araştırmalarda görülmüştü. Bu sonuç yeni ve bağımsız bir yayın testi değildir. Yedi ilgili test geçti; bunların ikisi tahmin anından sonraki veri değişikliklerinin özelliklere veya haftalık pencere tahminine sızmasını kontrol eder.

Tekrar çalıştırmak için depo kökünde forecasting bağımlılıklarını içeren backend ortamını kullanın.

```powershell
$env:PYTHONPATH='backend'
backend/.venv/Scripts/python.exe -m app.buyer_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json backend/app/experiment-v1.json --rolling
```
