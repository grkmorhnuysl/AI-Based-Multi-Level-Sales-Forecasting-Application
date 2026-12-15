# Sabit ürün listesinin dışına çıkınca ne değişti?

14 Aralık 2026 · Iowa, aylık toptan USD. [Katalog protokolü](ASTRA_CATALOG_PROTOCOL.md) ve [mağaza protokolü](ASTRA_STORE_PROTOCOL.md). 2018–2020 artık görülmüş geliştirme dönemleridir. Yıllar ayrı Ocak başlangıçlı, her birinde tek seferde 12 aylık tahmin var. Yıl içinde yeni gerçekleşmeler kullanılmadı.

**Sonuç.** Sadece ilk 2.166 üründe ortalama %22,61 olan WAPE, o tarihe kadar en az bir hareketi kaydedilmiş tüm ürünlerde %27,15. Kayıtlı cironun yaklaşık %97'sini kapsayan ikinci hesapta 2020 yılı hem WAPE hem bias sınırını aşıyor. Kapsam genişlediğinde güçlü kabul ölçütü sağlanmadı. 2021 satışları kapalı kaldı.

| Yıl | Tahmin edilen kod | Ciro kapsamı | Mevsimsel WAPE | Yaşam döngüsü WAPE | Bias | 1–3 / 4–6 / 7–12 WAPE |
|---|---:|---:|---:|---:|---:|---|
| 2018 | 7.497 | %97,36 | %26,05 | %22,99 | −%6,10 | %20,15 / %21,83 / %24,70 |
| 2019 | 8.244 | %96,99 | %29,23 | %24,89 | −%3,95 | %22,09 / %25,10 / %25,92 |
| 2020 | 8.991 | %96,91 | %38,02 | %33,57 | −%11,43 | %25,39 / %40,27 / %33,61 |

Yaşam döngüsü satırlarında çekirdek ürünler önceki kilitli IA-FWD-03 tahminlerini kullanıyor. Her başlangıçta ek ürünler, o tarihe kadar bilinen ve çekirdek dışında kalan bütün kodlardır. Satışı kesilenler korunur. Son 12 ayda ilk kez kaydedilenler ek grubun alt kümesidir. Mağaza sipariş defterinde satır yoksa sıfır kayıtlı sipariş kabul edilir. Bu varsayım stok ve gizli talep hakkında bilgi vermez.

## Hedef yılda ilk kez görülen ürünler

| Yıl | Yeni kod | Ciro USD | Yeni kodlara sıfır varsayılırsa tüm ciro WAPE | Her ay işlemli mağazaların ciro payı |
|---|---:|---:|---:|---:|
| 2018 | 747 | 8.813.312 | %25,02 | %94,77 |
| 2019 | 747 | 10.502.075 | %27,15 | %95,10 |
| 2020 | 914 | 12.259.765 | %35,62 | %92,94 |

Bu kodlar için önceden bilinen bir liste yok. Sıfır varsayımı yalnız kapsam duyarlılığıdır. Yılın tamamında işlem yapan mağazalar sadece veri kalitesi hesabında kullanıldı. Kapsama oranı her bir ürünün o mağazada stokta olduğunu veya işlemlerin eksiksiz olduğunu göstermez.

## IA-CATALOG-04

| Tüm bilinen ürünler | Ortalama WAPE | Havuz bias | MAE USD | RMSE USD |
|---|---:|---:|---:|---:|
| Her üründe geçen yıl | %31,10 | −%4,82 | 1.111,68 | 8.600,28 |
| Çekirdek model ve eklerde geçen yıl | %29,34 | −%5,67 | 1.049,02 | 8.085,19 |
| Çekirdek model ve eklerde doğrudan store50 | %27,81 | −%7,21 | 994,56 | 8.074,91 |
| Çekirdek model ve eklerde yaşam döngüsü | %27,15 | −%7,36 | 970,96 | 7.989,78 |

296.784 tahminde yaşam döngüsü ile havuz WAPE %27,48. Başlangıçlar arası standart sapma 4,60 puan. Mevsimsele göre MAE %12,66, RMSE %7,10 düştü. Yüksek hacim ve seyrek grup MAE azalması %11,28 ve %23,71. Geçmiş 12 ay hacmine göre ilk %20 ve en az altı sıfır ay kullanıldı. 2.000 eşleştirilmiş ürün yolu örneğinde ortalama WAPE farkı aralığı [−4,53, −3,43] puan. Bu aralık ortak zaman şoklarını ve seçim belirsizliğini ölçmüyor.

Ek ürünlerde ortalama WAPE mevsimsel %59,78, doğrudan aktarım %51,34, yaşam döngüsü %47,70. Son yıl ilk kez görülenlerde yaşam döngüsü %77,39, diğer eklerde %41,69. Son 12 aya ait ölçekte ilk kayıttan önceki ayları saymamak ve yaş bilgisi eklemek birlikte sınandı. Ayrı katkıları bu kıyastan çıkarılamaz.

## IA-REPEAT-05

| Yalnız ek ürünler | Ortalama WAPE | Havuz bias | MAE USD | RMSE USD |
|---|---:|---:|---:|---:|
| Yaşam döngüsü | %47,70 | −%21,70 | 430,37 | 3.985,94 |
| Mağaza tekrarı ekli medyan | %47,67 | −%21,55 | 430,68 | 4.051,97 |
| Mağaza tekrarı ekli Tweedie | %49,90 | −%5,03 | 448,31 | 3.802,79 |
| Eşit karışım | %48,13 | −%13,29 | 433,99 | 3.898,56 |

Tüm başlangıçlar eşit ağırlıklı WAPE'de mağaza tekrarı 0,03 puan kazandırdı. Ürün bootstrap aralığı [−0,48, +0,37]. Havuz MAE %0,07 arttı. Tweedie sapmayı azalttı ancak seyrek ürün MAE'si %17,41 yükseldi. Hiçbiri seçim ölçütlerini geçmedi. Tekrar özellikleri geçmiş mağaza kodları üzerinden hesaplandı, fiziksel mağazaların kimlik sürekliliği doğrulanamadı.

## Yıllık tutarı düzeltmek yeterli mi?

2020'de çekirdek tahminleri sabit tutulduğunda ek ürünlerin WAPE bütçesi %34,47. Hesap, bilinen ciro toplamının %30'undan çekirdek mutlak hatasını çıkarıp ek ürün cirosuna bölüyor. Yaşam döngüsü tahminleri ek ürünlerde %50,05 verdi. Her ürünün gerçek yıllık tutarını tahmin edilen ay paylarına dağıtmak %40,61 veriyor. Sıfır profiller sıfır kalıyor.

Ürün başına her ay aynı olacak en iyi katsayıyı gerçekleşmeleri kullanarak seçmek bile %36,04 verdi. Bu değer, pozitif aylık tahminlerle ağırlıklandırılan gerçek/tahmin oranlarının medyanından elde edildi. Tahmini sıfır olan bir ayın hatası çarpandan bağımsızdır. Denenen dört aylık profilin ayrı ayrı en iyi çarpan sonuçları %35,38–36,04. Bu sınır yalnız sabit profil ve her ürün için tek katsayı ailesini kapsıyor. Başka zamanlama modelleri veya çekirdek tahminler için alt sınır oluşturmaz. Gerçekleşme kullanan bu hesapların hiçbiri model girdisi olmadı.

Sonraki hipotez, lansman öncesinde yayımlanmış dağıtım planı ve planlı fiyat değişimlerinin aylık satış profilini ne kadar iyileştirdiği. Geriye dönük fatura tarihi bu bilgilerin önceden bilindiğini göstermiyor. Aynı üç yılda çarpan taraması yapmak bilimsel olarak gerekçelendirilemiyor.

