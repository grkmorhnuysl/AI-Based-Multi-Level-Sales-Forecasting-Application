# Iowa yıllık ürün payı ve fiyat · 14 Aralık 2026

**Karar — üretime geçiş yok.** [IA-ANNUAL-18](ASTRA_ANNUAL_PROTOCOL.md), [IA-VOLUME-19](ASTRA_VOLUME_PROTOCOL.md) ve [IA-OFFSET-20](ASTRA_OFFSET_PROTOCOL.md) ön kayıtları. Daha önce görülmüş geliştirme verisi. 2012 başlangıcı, her kesimden sonraki 12 ayrı ay için tek seferde USD tahmini. Yeni bir bağımsız test kullanılmadı. 2021 sonuçları daha önce görülmüş olduğundan araştırma yönünü etkilemiş olabilir. Bu koşularda 2021 verisi okunmadı. 2022 ve sonrası kapalı.

## Ocak 2018, 2019, 2020

Sırasıyla 7.497, 8.244, 8.991 bilinen ürün ve toplam 296.784 ürün-ay. Düzenli ürünlerde son 12 ayın en az 9'unda pozitif satış var. Diğer kodlarda risk_mix aynı kaldı. WAPE ilk sütunda üç başlangıcın basit ortalaması. Diğer ölçüler birleşik. MAE ve RMSE ürün-ay başına USD.

| Model | WAPE % | Bias % | MAE | RMSE | Referansa göre MAE kazancı % |
|---|---:|---:|---:|---:|---:|
| risk_mix | 26,751 | −6,82 | 956,68 | 7989,78 | — |
| repeat_tw aylık | 25,362 | −6,65 | 907,03 | 7758,10 | 5,19 |
| calendar ortak takvim | 28,260 | −6,83 | 1006,70 | 8886,06 | −5,23 |
| persist sabit pay | 26,796 | −4,01 | 957,34 | 7917,01 | −0,07 |
| half yarı ağırlık | 25,285 | −6,74 | 904,32 | 7726,25 | 5,47 |
| annual yıllık ciro payı | 25,269 | −6,83 | 903,73 | 7707,13 | 5,53 |
| price12 adet × 12 ay fiyatı | 25,232 | −6,62 | 902,58 | 7693,42 | 5,66 |
| price3 adet × 3 ay fiyatı | 25,217 | −6,45 | 902,03 | 7687,50 | 5,71 |

Yıllık ciro tahminini şirketin takvim ağırlıklarıyla dağıtmak ürünün kendi aylık dağılımına göre yaklaşık 2,99 puan kaybettirdi. Son 12 ayın fiyatından 3 aylık fiyata geçiş yalnız 0,015 puan sağladı. Önceki aylık modelden price3'e MAE kazancı %0,55. %5,71 eski risk_mix karşılaştırmasına aittir.

| Yıl | price3 WAPE % | Bias % | 1–3 / 4–6 / 7–12 % | MASE | RMSSE | İlk kez görülenlere sıfır WAPE % |
|---|---:|---:|---|---:|---:|---:|
| 2018 | 21,022 | −4,55 | 18,77 / 19,84 / 22,50 | 1,445 | 0,630 | 23,10 |
| 2019 | 23,413 | −2,69 | 20,48 / 23,61 / 24,50 | 1,252 | 0,572 | 25,72 |
| 2020 | 31,216 | −11,38 | 22,83 / 37,50 / 31,53 | 3,458 | 0,933 | 33,34 |

price3 birleşik WAPE %25,53, yıllık WAPE standart sapması 4,35 puan. 2/3 dönem geçti. Yüksek hacimde MAE risk_mix karşısında %6,10 düştü, seyrek grupta aynı. Sabit 2.166 üründe ortalama %21,00 ve 3/3, diğer bilinen kodlarda %44,26 ve 0/3. Güçlü başarı koşulu sağlanmadı. Projenin resmi GBP kabul kararı değişmedi.

## Belirsizlik ve hata sınırı

2.000 eşleştirilmiş ürün yolu örneklemesi, üç yılda aynı kimliği birlikte tutuyor. WAPE farkının %95 aralıkları puan cinsinden price3 eksi risk_mix [−1,881, −1,205], price3 eksi repeat_tw [−0,285, −0,023], annual eksi repeat_tw [−0,222, +0,022], price3 eksi annual [−0,108, +0,002]. Ürün ilişkileri, ortak zaman şokları ve model arama etkisi dahil değil.

Yalnız geçmiş değerlendirme için hesaplanan sınırlar üretim girdisi değildir. 2020 price3 yıllık ürün toplamlarının mutlak hata oranı %22,33. Pozitif yıllık tahminleri gerçekleşen ürün toplamlarına ölçekleyip sıfır tahminleri koruyunca aylık WAPE %25,54. Her ürün için gerçekleşme/tahmin oranlarının tahmin ağırlıklı medyanıyla en iyi çarpanı sonradan seçmek %23,77 verir. Bu matematiksel alt sınır yalnız sabit aylık profil ve ürün başına tek çarpan için geçerli. Ürün toplamlarını kusursuz bilmenin %5,68 puanlık potansiyeli gerçekçi kazanım vaadi değildir.

## Başlangıç ayına duyarlılık

2017–2019 içinde her Nisan, Temmuz, Ekim. Ortak mevsimsel yedek kullanıldı, tüm bilinen kodlar korundu. Mutlak hata farkında yedek birbirini götürür. Ocak çalışmasıyla mutlak düzeyler karşılaştırılmamalı. Tablodaki değer price3 WAPE eksi repeat_tw WAPE, yüzde puan.

| Başlangıç | 2017 | 2018 | 2019 | Ortalama |
|---|---:|---:|---:|---:|
| Nisan | +0,086 | +0,053 | −0,006 | +0,044 |
| Temmuz | +0,111 | −0,024 | +0,039 | +0,042 |
| Ekim | +0,050 | +0,010 | +0,020 | +0,027 |

Kazanç 2/9, ortalama değişim +0,038 puan. Birleşik RMSE repeat_tw 6868,87, annual 6873,24, price3 6878,04. Değerlendirme pencereleri örtüşüyor. Dokuz bağımsız tekrar veya üç Ocak yılıyla aynı ekonomik koşullar varsayılmadı. Başlangıç ayının nedensel etkisi kanıtlanmadı. Aynı fiyat ortalamasının süresini tekrar ayarlamak için gerekçe yok.

## Yeniden üretim

Yerel kök artifacts/evaluations/astra/iowa/catalog. Her koşunun manifest.json kaydı girdi özetlerini ve parametreleri içerir. Yıl ve başlangıç bazlı dosyalar özetleri doğrulanarak tekrar kullanılabilir.

- annual/19a96607ea0e25fb — yıllık eğitim 0,43–0,53 sn, sorgu 13–18 ms. Aylık modelin yeniden kurulumu ayrıca 3,70–6,01 sn.
- volume/3ee3950bdfe8ddb5 — ek eğitim 0,41–0,55 sn, sorgu 15–20 ms. origins.csv, products.csv, board.csv, diagnosis.csv, paired.json.
- offset/04778d7f67f7c66d — dokuz başlangıç için ölçülen model işlemleri toplam 42,75 sn. İki CPU iş parçacığı, tepe bellek ölçülmedi.

Proje kökünde PowerShell ile çalıştırılır. Kaydedilmiş IA-RECURRENCE-15 ve önceki yerel veriler gerekir.

~~~powershell
$env:PYTHONPATH='backend;scripts'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='2'
$py='backend/.venv/Scripts/python.exe'
& $py scripts/astra_annual.py
& $py scripts/astra_volume.py
& $py scripts/astra_volume_check.py
& $py scripts/astra_offset.py
& $py -m pytest -q scripts backend/tests/test_experiment_v2.py
~~~

111 test geçti. Kesim sonrası girişler NaN yapıldığında tahminler değişmedi. Geçersiz yıllık pencere, eksik etiket ve adetsiz fiyat sınandı. Aylık model kayıtlı tahminlerle ve gerçekleşmeler yerel defterle karşılaştırıldı. Dört ana ölçü ikinci hesapla doğrulandı. Dokuz başlangıç kayıtlarından tekrar okundu. Yeni çalışma için önce düşük geçmişli ürünlerde sipariş sürekliliğini gösteren, kesimde erişilebilir bağımsız dağıtım bilgisi ara. 2021'i yeniden kullanma.
