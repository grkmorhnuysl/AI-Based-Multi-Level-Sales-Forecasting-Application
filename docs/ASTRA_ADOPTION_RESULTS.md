# Iowa · Yeni ürün kodlarında mağaza siparişleri

14 Aralık 2026 · [IA-ADOPTION-21](ASTRA_ADOPTION_PROTOCOL.md) ve [IA-REACH-22](ASTRA_REACH_PROTOCOL.md) elendi. 2012–2020 Iowa USD. Ocak 2018/19/20 başlangıçlarından ayrı 12 aylık tahminler. Görülmüş geliştirme dönemleri. 2021 kullanılmadı, 2022+ kapalı. Resmi GBP kararı değişmedi.

Son 12 ayda ilk kaydı olan 889, 747 ve 747 kod. Gerçek lansman bilinmiyor. Diğer kodlarda risk_mix sabit. WAPE başlangıç ortalaması, bias ve USD hataları birleşik. Aralıklar referansa göre WAPE farkı için 2.000 eşleştirilmiş ürün yolu bootstrap. Ortak şoklar ve seçim etkisi dahil değil.

| Yeni kodlar | WAPE % | Bias % | MAE | RMSE | Fark %95 aralığı, puan |
|---|---:|---:|---:|---:|---|
| risk_mix | 72,80 | −29,72 | 839,84 | 6880,99 | — |
| Yalnız ürün geçmişi, medyan | 76,94 | −37,77 | 891,48 | 6588,01 | +1,31 … +7,35 |
| Tekrar özellikli medyan | 76,86 | −36,28 | 886,67 | 6864,28 | +1,53 … +6,80 |
| Tekrar özellikli Tweedie | 82,33 | −12,86 | 943,65 | 6612,69 | +6,65 … +13,74 |
| Mağaza sayısı × geçmiş birim tutar | 91,81 | +1,50 | 1036,34 | 6902,71 | +13,54 … +26,80 |
| Mağaza sayısı × öğrenilen birim tutar | 82,60 | −19,24 | 945,17 | 6828,91 | +6,71 … +14,00 |

İlk pozitif mağaza alımından sonra tamamlanmış 1 ve 3 aylık izleme kullanıldı. Süre yetersizse eksik, uygun mağaza dönmediyse sıfır. Mağaza kod değişimi yeni mağaza gibi görünebilir. Tekrar bilgisi aynı uzman içinde MAE'yi %0,54 azalttı ama risk_mix karşısında %5,58 artırdı. Öğrenilen mağaza başına ciro sabit tutardan iyi, referans karşısında MAE %12,54 arttı. Ortalama mağaza sayısı ve koşullu medyan çarpımı ciro medyanını garanti etmez.

| Yıl | Yeni kod risk_mix | Tekrar | Mağaza çarpımı | Gerçek mağaza sayısı tanısı | Tüm kod risk_mix | Yalnız yeni kodlar değişirse tüm kod alt sınırı |
|---|---:|---:|---:|---:|---:|---:|
| 2018 | 68,32 | 73,80 | 79,41 | 38,66 | 22,65 | 20,81 |
| 2019 | 82,07 | 84,92 | 94,42 | 39,36 | 24,54 | 22,38 |
| 2020 | 68,01 | 71,85 | 73,98 | 37,44 | 33,07 | 30,28 |

Tümü yüzde WAPE. Tüm bilinenlerde ortalamalar risk_mix %26,75, tekrar %26,88 ve mağaza çarpımı %27,04. İki aday da üç yılda yeni kod karşılaştırmasını kaybetti.

## Bilgi sınırı

- Tüm yıl cirosuz 764 kod yeni kod risk_mix mutlak hatasının %2,402'sini oluşturdu. Kimliklerini kusursuz bilmek tek başına %5 MAE kazandırmaz.
- Gerçekleşen aylık sipariş mağazası sayısı yalnız ayrı tanıda tahmini birim tutarla çarpıldı. Yeni kod WAPE ortalaması %38,48. Gelecekteki sipariş sayısı planlı raf dağıtımıyla aynı bilgi değildir. 2020 tüm katalog WAPE bu senaryoda %31,81.
- Yeni kod hatası sıfırlanınca kalan mutlak hata bölü bilinen toplam ciro 2020 için %30,275. Sınır yalnız diğer kodların risk_mix tahminleri sabitken geçerli.
- Son 12 aydan önce kaydı ve son 12 ayda en az 9 pozitif ayı olan 1.717 / 1.872 / 1.840 ürün tüm risk_mix mutlak hatasının %84,78 / %83,64 / %84,87 payına sahip. 2020 ikinci çeyreğinde bu grup tek başına yıllık hatanın %27,06'sı. Sonraki araştırmada geçmiş mağaza siparişlerinin öne çekilmesi ve ardından düşüşü incele.

## Denetim

İlk koşu 762f509edd4d0bb5 geçersiz. 2012 öncesi kayıt olmadığından ilk yılın yerleşik ürünlerini yeni saymamak için skorlar incelenmeden iç kesimler 2014'e taşındı. Tüm eğitim etiketleri kesimde kapanmış 12 aylık bloklar. Çeyreklik eğitim örnekleri örtüşebilir. Sipariş bulunmayan hücre sıfır kayıtlı ciro. Stok bilgisi yok.

Kök artifacts/evaluations/astra/iowa/catalog. Geçerli koşular adoption/6e336c188c8517f4 ve reach/e84f179f93ae0ae6. Girdi özetleri ve sürümler manifest.json, yıllık tahmin ve model özetleri done.json, sonuçlar board.csv, origins.csv, products.csv ve ikinci koşuda diagnostics.csv. İki CPU iş parçacığı. İkinci deney özellik hazırlığı ve eğitim dahil 4,90 / 3,12 / 3,67 sn. Bellek tepe değeri ölçülmedi.

~~~powershell
$env:PYTHONPATH='backend;scripts'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='2'
$py='backend/.venv/Scripts/python.exe'
& $py scripts/astra_adoption.py
& $py scripts/astra_reach.py
& $py scripts/astra_reach_check.py
& $py -m pytest -q scripts backend/tests/test_experiment_v2.py
~~~

Yerel IA-RECURRENCE-15 ve mağaza geçmişi önbellekleri gerekir. Kaydedilen modellerden devam kontrol edildi. 114 test geçti. Kesim sonrası kayıtlar eklenince ve gelecek panel değerleri NaN yapılınca tahmin değişmedi. Ayrı hesapta ürün kimlikleri, ciro, sabit tahminler ve dört ana metrik doğrulandı.
