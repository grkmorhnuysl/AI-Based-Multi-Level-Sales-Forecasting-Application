# Aylık ürün cirosunda alıcı ve sipariş hareketleri

[Aynı ayarlarla tekrarlanmayacak deneylerin kısa kaydı](denenmis-yontemler.md)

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

## Ürün payı, satış adedi ve haftalık satış düzeyi

Aynı 2.403 ürün ve aynı tahmin tarihlerinde geçen yılın ürün payı, ürün kodunun sayısal gövdesine göre gruplanmış varyantlar, sekiz haftalık satış düzeyi, dört haftalık ürün payı modeli ve satış adedi × geçmiş birim fiyat karşılaştırıldı. Katsayılar Aralık 2010–Mayıs 2011 döneminde belirlendi. Sonraki altı ayın sonuçları katsayı seçiminde kullanılmadı. Bu tarihsel dönem önceki araştırmalarda incelendiği için bağımsız yayın testi olarak kullanılamaz.

| Kalibre edilmiş aday | Seçim WAPE |
|---|---:|
| Önceki model | %54,08 |
| Ürünün geçen yılki ciro payıyla düzeltme | %53,30 |
| Son sekiz haftanın satış düzeyiyle birleştirme | %53,72 |
| Ürün kodu grubunun mevsimselliği | %54,99 |
| Dört haftalık ürün payı tahminiyle birleştirme | %55,28 |
| Satış adedi ve birim fiyatla birleştirme | %56,01 |

Seçilen ürün payı düzeltmesi Haziran–Kasım 2011 döneminde %45,86 WAPE ve −%3,56 sapma verdi. Önceki model aynı dönemde %45,82 WAPE verdi. Yeni adayı uygulamaya almayı destekleyen bir iyileşme görülmedi.

Önceki modelde eğitim cirosuyla belirlenen üst beşte birlik ürün grubunun WAPE değeri %42,22, diğer ürünlerin %62,91 oldu. Üst grubun toplam mutlak hatadaki payı %76,10. Sadece bu grubun hatası, tüm ürünlerin gerçekleşen cirosuna bölündüğünde %34,87 eder. Dolayısıyla diğer ürünler kusursuz tahmin edilse bile üst gruptaki hatayı da azaltmak gerekir.

## Büyük siparişler ve tekrar alışveriş

Eğitim cirosu en yüksek 481 ürün için her faturanın aynı ürüne ait satırları toplandı. Her ay başında, ürünün önceki altı ayındaki fatura tutarlarının yüzde 90 eşiği hesaplandı. Bu eşiği aşan tutar ayrı tahmin edildi. Haziran–Kasım 2011'de bu gruptaki ürün-fatura çiftlerinin %9,06'sı eşiği aştı. Yalnızca eşiği aşan kısım grup cirosunun %34,20'sini oluşturdu. Bu ölçüm tek başına hatanın nedenini göstermez.

Üç aday yalnızca yüksek cirolu ürünler arasındaki ciro dağılımını değiştirdi. Her adayda grup toplamı korundu. Tekrar alışveriş sinyali, önceki altı ayda aynı ürünü alan kimliği bilinen müşterilerin payıdır. Anonim işlemler tekrar alışveriş sayılmadı.

| Yöntem | Seçim WAPE | Tarihsel kontrol WAPE | Yüksek cirolu ürünlerde kontrol WAPE |
|---|---:|---:|---:|
| Önceki referans | %54,08 | %45,82 | %42,22 |
| Olağan ve eşiği aşan sipariş tutarları | %54,04 | %46,01 | %42,45 |
| Aynı ayrım, tekrar alışveriş ve günlük satış hareketleriyle | %53,92 | %45,77 | %42,16 |
| Geçmiş müşteri sepetine göre dağıtım | %55,29 | %46,69 | %43,28 |

Üç yeni aday içinde doğrulamada en düşük WAPE veren yöntem tarihsel kontrolde referansı yalnızca 0,05 yüzde puan geçti. Tüm adaylar arasındaki doğrulama seçimi önceki ürün payı düzeltmesi olarak kaldı ve kontrol WAPE'si %45,86 oldu. Yeni adayların üçünde de kontrol sapması yaklaşık −%3,56 idi. Bağımsız yayın değerlendirmesi ve %25 WAPE hedefi açık.

## Katalog benzerliği ve haftanın günleri

2.403 ürünün aynı 14.418 ürün-ay gözleminde iki yeni sinyal ölçüldü. Katalog eşleşmeleri yalnız Kasım 2010 sonuna kadar görülen açıklamalardan kuruldu. Takvim düzeltmesi her tahminde önceki 12 haftadan ürünün haftanın hangi günlerinde satış yaptığını öğrenir ve gelecek ayın takvimindeki gün sayılarını kullanır.

| Kalibre aday | Seçim WAPE | Kontrol WAPE | Kontrol sapması |
|---|---:|---:|---:|
| Referans | %54,08 | %45,82 | −%3,56 |
| Açıklaması benzer ürünlerin mevsimselliği | %54,44 | %46,77 | −%3,56 |
| Referansa haftanın günleri düzeltmesi | %53,80 | %45,79 | −%3,79 |
| Geçen yılın ürün payı ve haftanın günleri | %53,07 | %45,73 | −%3,80 |

Son satır doğrulamada seçildi. Haziran–Kasım 2011 kontrolünde yüksek cirolu ürünlerin WAPE değeri %42,22’den %41,80’e indi. Tüm ürünlerde hata önceki en iyi tarihsel sonuç olan %45,77’nin biraz altına indi. Bu dönem önceki araştırmalarda görüldü ve %25 kabul sınırı karşılanmadı.

## Satış arası ve ürün bazında geçmiş tahmin hatası

Yeni aday ürünün son satışından beri geçen işlem günü sayısını kendi geçmiş satış aralıklarıyla karşılaştırır. İşlem günü, kohortta en az bir ürünün satış yaptığı gündür. Olağandışı uzun aralarda tahmin aşağı çekilir. Ardından son üç kapanmış ayda ürünün tahmin edilen ve gerçekleşen ciro payları karşılaştırılır. Ürünün geçmiş hatası yeni tahmini sınırlı ölçüde düzeltir. Her adımda ürün tahminlerinin toplamı korunur.

| Yöntem | Seçim WAPE | Kontrol WAPE | Yüksek cirolu 481 ürünün kontrol WAPE’si |
|---|---:|---:|---:|
| Önceki seçilen model | %53,07 | %45,73 | %41,80 |
| Olağandışı satış arası düzeltmesi | %52,43 | %45,45 | %41,63 |
| Satış arası ve geçmiş ürün hatası | %51,91 | %44,76 | %40,86 |

Son yöntem Aralık 2010–Mayıs 2011 doğrulamasında seçildi. Haziran–Kasım 2011 tarihsel kontrolünde 2.403 ürün için altı ayın her birinde WAPE düştü. Ay sırasıyla kazanımlar 1,25, 1,74, 1,77, 0,86, 0,43 ve 0,39 yüzde puan oldu. Toplam sapma −%3,80. Bu aylarda elde edilen sonucun bağımsız doğrulaması açık.

## Ürün hatasının sürekliliği ve tahmini ciro dilimleri

Aynı 2.403 üründe eski tahminler ay ay saklandı. Hedef ay tahminini düzeltirken yalnız daha önce kapanmış aylardaki gerçekleşmeler kullanıldı. Hatanın yönü, yakın aylara verilen ağırlık, medyan hatanın tutar olarak eklenmesi ve üç veya altı aylık tam kuvvetli düzeltme karşılaştırıldı. Bir aday da geçmiş tahmini ciroya göre dört dilimde ağırlıklı medyan düzeltmesi öğrendi.

| Kalibre yöntem | Seçim WAPE | Kontrol WAPE | Kontrol sapması |
|---|---:|---:|---:|
| Önceki üç aylık ürün hatası düzeltmesi | %51,91 | %44,76 | −%3,80 |
| Yakın aylara ağırlıklı hata yönü | %52,27 | %44,75 | −%3,80 |
| Tahmini ciro dilimlerinde düzeltme | %51,85 | %44,81 | −%3,80 |

Doğrulamada seçilen ciro dilimi yöntemi kontrolde altı ayın ikisinde önceki yöntemi geçti. Yüksek cirolu 481 üründe hata %40,86’dan %41,04’e çıktı. Yakın aylara ağırlık veren adayın kontroldeki 0,016 yüzde puanlık farkı bağımsız bir dönemde doğrulanmadı. Yeni üretim modeli yayımlanmadı.
