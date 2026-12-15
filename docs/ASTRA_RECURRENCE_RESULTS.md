# Iowa · günlük tempo, şirket payı ve sıçramaların tekrarlanması

14 Aralık 2026. Yalnız geliştirme. Ön kayıtlar [12](ASTRA_PACE_PROTOCOL.md), [13](ASTRA_SHARE_PROTOCOL.md), [14](ASTRA_SHARE_CHECK_PROTOCOL.md), [15](ASTRA_RECURRENCE_PROTOCOL.md), [16](ASTRA_INTERVAL_PROTOCOL.md).

IA-RECURRENCE-15 birincil adayı repeat_tw önceki risk_mix modeline göre MAE’yi %5,19 ve RMSE’yi %2,90 düşürdü. Üç yılda da WAPE, MAE ve RMSE azaldı. Geniş katalogda 2020 WAPE %31,29, bias −%11,52. Güçlü kabul yok. Sabit grupta sayısal eşikler geçildi. 2018–2020 görülmüş yıllar, bağımsız test yok. 2021 kapalı.

## Kapsam

2012’den her Ocak öncesindeki Aralık sonuna kadar genişleyen geçmiş. Her başlangıçtan 12 ayrı aylık USD toptan sipariş tahmini, yıl içi güncelleme yok. İlk işlem tarihi geçmişte olan 7.497 / 8.244 / 8.991 ürün. 296.784 ürün-ay, sıfırlar dahil. Satır yoksa kayıtlı sipariş sıfır. 2012’de eksik tutarlı iki hücre bilinmiyor, şirket paydası gözlenen toplam. Satış yokluğu ile stok sorunu ayrıştırılamıyor. İlk kez hedef yılda görülen 747 / 747 / 914 kodun toplam tutarı 8,81 / 10,50 / 12,26 milyon USD. Bu kodlara sıfır yazılan duyarlılık analizinde WAPE %23,24 / %25,93 / %33,41.

Ana kıyas risk_mix, ilk 2.166 kodda IA-FWD-03, ek kodlarda önceki kısıtlı karışım. Ortalama WAPE yılların eşit ortalaması. Bias, MAE ve RMSE tüm ürün-aylar üzerinden. Bias pozitifse fazla tahmin.

| Bilinen tüm kodlar | Ort. WAPE % | Bias % | MAE USD | RMSE USD |
|---|---:|---:|---:|---:|
| Mevsimsel | 31,100 | −4,822 | 1111,69 | 8600,28 |
| risk_mix | 26,751 | −6,822 | 956,68 | 7989,78 |
| Global medyan | 27,57 | −7,96 | 985,08 | 8209,37 |
| Günlük özellikli medyan | 27,49 | −8,23 | 982,40 | 8208,51 |
| Tempo karışımı | 27,14 | −5,11 | 969,32 | 8001,69 |
| Tutar medyanı, düzenli kodlar değişti | 26,53 | −7,76 | 947,85 | 7968,44 |
| Pay medyanı × geçen yılın şirket cirosu | 27,18 | −12,23 | 971,51 | 8272,16 |
| Pay medyanı × takvim ve trend | 26,47 | −9,82 | 946,42 | 8123,83 |
| Tutar, kare kayıp | 25,871 | −3,591 | 924,47 | 7810,45 |
| Pay, kare kayıp | 25,517 | −6,201 | 912,70 | 7975,54 |
| Pay, Tweedie | 25,551 | −6,666 | 913,81 | 7930,56 |
| Tekrarlanma, kare kayıp | 25,349 | −6,054 | 906,48 | 7757,72 |
| **Tekrarlanma, Tweedie** | **25,362** | **−6,650** | **907,03** | **7758,10** |

Günlük sinyaller yeni kodlarda medyan WAPE’yi %89,32’den %87,53’e düşürdü. risk_mix %72,80 ile daha iyi. Yalnız yeni kodlarda tempo karışımı geniş grup WAPE’sini %27,18 yaptı. Daha dengeli toplam bias aylık hataları gidermedi.

IA-SHARE-13 ve devamında son yıl en az 9 pozitif aylı 1.821 / 1.943 / 1.915 kod değişti. Bilinen cironun %96,36 / %96,30 / %94,45’i. Kalan ürünler aynı risk_mix tahminleriyle değerlendirildi. Her ayın pay etiketi o ay kapandıktan sonra tüm defterden türetildi. Sorguda şirket toplamı geçmiş trend ve iş günlerinden tahmin edildi. Eksik kohort şirket toplamına zorlanmadı.

IA-CHECK-14’te aynı kare kayıpla tutar yerine pay öğrenmek WAPE’yi iyileştirdi fakat RMSE yükseldi. 2019’da 11296 kodu ekim gerçekleşmesi yaklaşık 542 bin USD, kare kayıplı pay tahmini 1,398 milyon USD. Bu kodun yıllık kare hata artışı 876 milyar USD², bütün kodların net artışı 705 milyar USD². Diğer kodlardaki azalma farkı kısmen dengeledi. Bu örnek IA-RECURRENCE-15 tasarımını etkiledi. Ürün veya yıl bazında istisna yok. Beş yıllık göreli aylık pay medyanı, oynaklık, komşu aylar ve sıçrama sıklığı eklendi. Aynı örnekte yeni Tweedie 809 bin USD, eski risk_mix 646 bin USD.

Kare kaybın WAPE’si 0,013 puan daha düşük fakat 2019 RMSE 6723,96 → 6726,60. Ön kayıtlı Tweedie birincil kaldı. Tohum 42, aynı ürünün bütün yılları birlikte, 2.000 eşleştirilmiş ürün yolu. Ortalama WAPE farkı risk_mix karşısında −1,389 puan, %95 örnekleme aralığı [−1,743, −1,045]. Yeni özelliklerin önceki Tweedie’ye göre fark aralığı [−0,333, −0,057]. Ortak zaman şokları, ürünler arası bağımlılık ve deney seçimi bu aralıklara dahil değil.

## İstikrar

| Ocak | WAPE önce → sonra % | Bias % | MAE USD | RMSE önce → sonra USD | MASE / RMSSE | 1–3 / 4–6 / 7–12 ay WAPE % |
|---|---:|---:|---:|---:|---:|---:|
| 2018 | 22,65 → 21,16 | −5,36 | 765,34 | 6387,97 → 5957,22 | 1,444 / 0,630 | 18,75 / 20,09 / 22,65 |
| 2019 | 24,54 → 23,64 | −2,37 | 809,33 | 6723,96 → 6593,47 | 1,257 / 0,574 | 20,65 / 23,81 / 24,76 |
| 2020 | 33,07 → 31,29 | −11,52 | 1114,75 | 10005,88 → 9803,53 | 3,458 / 0,933 | 22,86 / 37,45 / 31,68 |

Havuz WAPE %25,673, yıllık standart sapma 4,311 puan, medyan işaretli hata 0 USD. MASE ve RMSSE geçmiş 12 gecikmeli fark ölçeği pozitif serilerde ortalama. Yüksek hacimli ilk %20’de MAE %5,56 azaldı, seyrek grupta değişmedi. Geçmiş en büyük on kod hariç tanıda WAPE yine her yıl düştü (%23,67 → %22,15, %25,40 → %24,51, %32,96 → %31,23). Mevsimsele karşı MAE %18,41, RMSE %9,79 düştü.

Sabit 2.166 üründe ortalama WAPE %22,61 → %21,14. Yıllar %17,83 / %18,93 / %26,67. Bias −%3,91, MAE %6,50, RMSE %3,31 iyileşme. Ek ürünlerde WAPE %45,51 → %44,37, bias −%18,62. 2020’den önceki son yılda ilk kez görülenlerin 2020 WAPE’si %67,89.

En kötü ay Nisan 2020, %47,88. 2020’de %30 için 4,95 milyon USD daha az mutlak hata gerekirdi. Düzenli grubun WAPE katkısı 26,69 puan, diğerlerinin 4,60 puan. Yalnız puanlamada düzenli ürünlerin tahmini paylarını gerçekleşen tüm şirket tutarıyla çarpmak WAPE’yi %31,29’dan %31,27’ye indirdi. Bu profil için şirket toplamı bilgisi tek başına yetersiz. Genel alt sınır değil.

[D01](decisions/D01-evaluation-policy.md) sayısal kıyasları havuzda olumlu. [v2 taslağındaki](contracts/experiment-v2.json) GBP üretim sözleşmesi bu USD araştırmasından ayrı. Kullanıcının güçlü ölçütü geniş grupta 2/3 geçiş ve bağımsız doğrulama eksikliği nedeniyle sağlanmadı.

## Belirsizlik

Yalnız düzenli ürünler. 2015–2017 Ocak tahminlerinden geçmiş ortalamaya bölünmüş mutlak hatanın %80 ampirik kantili 2018 öncesinde sabitlendi. Yöntemler tek kantil ve ufuk ile geçmiş değişkenliğe göre altı grup. Düşük aralık skoru daha iyi.

| Yıl | Kapsama tek → grup % | Genişlik USD tek → grup | Aralık skoru tek → grup |
|---|---:|---:|---:|
| 2018 | 80,23 → 81,12 | 12465 → 11508 | 17300 → 16373 |
| 2019 | 75,23 → 77,10 | 12379 → 11510 | 17787 → 16520 |
| 2020 | 67,74 → 68,93 | 12999 → 11895 | 25026 → 24547 |

2020 ikinci çeyreğinde kapsama %63,32. 2020 ürün-aylarının %19,86’sı üst sınırı aştı. Aralıklar daraldı ve skorlar iyileşti ancak %80 güvenilir kapsama kanıtı yok.

## Tekrar üretim

[Koşu yolları](EXPERIMENT_REGISTRY.md). Önceki yerel Iowa katalog ve IA-RISK-07 çıktıları gerekli. Manifestlerde kaynak, kod, sürüm ve parametre özetleri var. Yıllık NPZ dosyaları atomik kaydedilir. Nokta tahminleri için board.csv, origins.csv ve products.csv. Her iç kesimde sonraki ürünleri kaldırıp üç yılı yeniden eğiten kontrol UBJ kaydını yükledi. Düzenli kodların tahminleri tolerans içinde eşleşti. Diğer kodların risk_mix ile aynı kaldığı doğrulandı. Kontrol aynı özellik işlevlerini kullanıyor, yedeği yeniden eğitmiyor. Tekrar üretim yeni test oluşturmaz.

~~~powershell
$py='backend/.venv/Scripts/python.exe'
$env:PYTHONPATH='backend;scripts'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='2'
& $py scripts/astra_pace.py
& $py scripts/astra_share.py
& $py scripts/astra_share_check.py
& $py scripts/astra_recurrence.py
& $py scripts/astra_recurrence_check.py
& $py scripts/astra_interval.py
& $py -m pytest -q scripts
~~~

IA-RECURRENCE-15 iki model için başlangıç başına 5,64 / 6,96 / 8,79 sn. Birincil model eğitim süreleri 2,39 / 3,02 / 4,12 sn, sorgu 10 / 11 / 17 ms. Ortak hazırlık ve yedek tahminlerin üretimi hariç. İki CPU iş parçacığı, tepe bellek ölçülmedi. Önceki koşu adı değişirse SOURCE yollarını manifestle karşılaştır. Yarım kalan ilk aralık koşusu ef20f0444491d763 sonuç içermiyor.
