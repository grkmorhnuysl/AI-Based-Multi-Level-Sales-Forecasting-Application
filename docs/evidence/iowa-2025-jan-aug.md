# Iowa 2025 · Ocak–Ağustos bağımsız testi

30 Kasım 2026 · Veri kalitesi nedeniyle sınırlandırılmış sekiz aylık test · Tek tahmin başlangıcı · Nominal USD

Mühürlü model, aynı Ocak–Ağustos 2025 gerçekleşmeleri ve aynı seri kimlikleri üzerinden seasonal naive referansına göre bölgede **1,64**, üründe **4,46**, müşteride **6,89** yüzde puan daha düşük birleşik WAPE verdi. Şirkette referans **0,27** puan önde. Bütün puanlar önceden belirlenmiş kapsam ve yöntem seçimlerini kullanıyor. [Makine okunur özet](../../artifacts/evaluations/phase-five/holdouts/2025-jan-aug/selected-metrics.json) · [Tam skorlar](../../artifacts/evaluations/phase-five/holdouts/2025-jan-aug/scores.json) · [Grafik kaynağı](../../artifacts/evaluations/phase-five/holdouts/2025-jan-aug/iowa-2025-jan-aug.canvas.tsx)

## Veri ve mühür denetimi

Karantinadaki 2025 ZIP’inin ilk dört CSV üyesi 2.490.620 satırla katalog toplamına eşleşti. Başka üyelerde zaten bulunan 516.979 satırı taşıyan beşinci üye, önceden belgelenmiş tam kayıt eşleşmesine göre ayrıldı. İlk dört üyeden **1.627.818 Ocak–Ağustos satırı** ayrı bir ZIP’e alındı. Aynı üyelerdeki **862.802 Eylül–Aralık satırı** kaynak karantina arşivinde kaldı. Üye CRC’leri, arşiv özetleri, satır sayıları ve sekiz ayın kapsamı doğrulandı. [Önceki tam kayıt denetimi](../../artifacts/evaluations/phase-five/full-record-audit-2025.json) · [Sekiz aylık arşiv denetimi](../../artifacts/evaluations/phase-five/holdouts/2025-jan-aug/archive-audit.json)

Ocak–Ağustos ham satır sayıları sırasıyla **200.509 · 176.352 · 195.133 · 211.280 · 211.097 · 219.158 · 210.029 · 204.260**. Bütün satırlarda işlem kimliği benzersiz. Mükerrer, çelişkili veya eksik kimlik ve eksik sayısal hedef görülmedi. Mevcut pozitif brüt USD kuralı 1.656 negatif satırı dışarıda bıraktı. Hedef, 1.626.162 pozitif satırda **273.531.562,15 USD**. 688 pozitif satırın geçerli ilçe kodu bulunmadığından bu satırlar şirket cirosuna dahil, ilçe eşlemesine dahil değil. 16.134 satırda beyan edilen birim fiyatla miktar çarpımı, satış tutarından bir sentten fazla farklı. Sözleşme gereği beyan edilen `sales_dollars` kullanıldı. [Tam skorların veri kalitesi bölümü](../../artifacts/evaluations/phase-five/holdouts/2025-jan-aug/scores.json)

2025 nokta tahminlerinin ilk sekiz ayı ve kimlikleri özgün arşivden alındı. Yeniden eğitim, yöntem seçimi veya tahmin düzeltmesi yapılmadı. Sekiz aylık pencere, Eylül–Aralık kimlik kusurları tespit edildikten sonra ve 2025 puanları hesaplanmadan önce belirlendi. Sekiz aylık protokol ve aralıklar ayrıca mühürlendi. Açılış kaydı yalnız Ocak–Ağustos dönemini tüketilmiş sayıyor. Bu sekiz ay daha sonra tüm yıl için görülmemiş aylar olarak kullanılamaz. [Özgün 2025 mührü](../../artifacts/evaluations/phase-five/seal-2025.json) · [Sekiz aylık protokol mührü](../../artifacts/evaluations/phase-five/holdouts/2025-jan-aug/evaluation-seal.json) · [Açılış kaydı](../../artifacts/evaluations/phase-five/holdouts/2025-jan-aug/opening.json) · [Görülmüş dönem eki](../../artifacts/evaluations/phase-five/holdouts/2025-jan-aug/seen-periods-supplement.json)

## Ocak–Ağustos aylık WAPE

Her dizide aylar Ocak’tan Ağustos’a sırayla ilerliyor. Bütün değerler yüzde.

- **Şirket** · Mühürlü model 9,32 / 6,18 / 1,69 / 2,99 / 6,71 / 9,21 / 7,17 / 4,66. Seasonal naive 6,04 / 12,16 / 1,90 / 2,51 / 10,58 / 2,30 / 4,06 / 6,82.
- **Bölge** · Mühürlü model 10,24 / 8,04 / 8,62 / 7,08 / 10,57 / 10,53 / 10,37 / 11,97. Seasonal naive 11,62 / 15,31 / 9,91 / 11,14 / 14,40 / 8,69 / 8,96 / 11,11.
- **Ürün** · Mühürlü model 23,46 / 27,25 / 27,79 / 23,98 / 24,08 / 23,10 / 23,34 / 27,86. Seasonal naive 29,52 / 33,99 / 30,23 / 28,52 / 30,83 / 27,01 / 26,77 / 29,91.
- **Müşteri** · Mühürlü model 22,32 / 21,33 / 22,45 / 20,85 / 21,40 / 22,61 / 24,45 / 22,67. Seasonal naive 31,03 / 30,80 / 31,39 / 28,52 / 29,70 / 27,01 / 28,60 / 26,68.

## Birleşik hata ve ciro kapsaması

İlk 1–8 ay birleştirildiğinde mühürlü model WAPE dizileri şirkette **9,32 / 7,74 / 5,63 / 4,92 / 5,30 / 5,99 / 6,17 / 5,98**, bölgede **10,24 / 9,14 / 8,96 / 8,45 / 8,90 / 9,19 / 9,37 / 9,69**, üründe **23,46 / 25,37 / 26,22 / 25,61 / 25,29 / 24,90 / 24,67 / 25,06**, müşteride **22,32 / 21,83 / 22,04 / 21,73 / 21,66 / 21,82 / 22,22 / 22,27**. Birleşik WAPE, seri-ay mutlak hatalarının toplamını gerçekleşen ciro toplamına böler. Her ufukta iki yöntemin de WAPE, MAE, RMSE, MAPE, bias ve ciro kapsaması özet JSON’da bulunuyor. [Birleşik ufuk metrikleri](../../artifacts/evaluations/phase-five/holdouts/2025-jan-aug/selected-metrics.json)

Aşağıdaki sekiz aylık değerlerde önce mühürlü model, ardından seasonal naive veriliyor. MAE ve RMSE seri-ay başına USD. Pozitif bias fazla tahmini gösteriyor.

- **Şirket** · WAPE **%5,98 / %5,71**, MAE **2.044.722,02 / 1.951.554,32**, RMSE **2.224.335,98 / 2.284.130,43**, MAPE **%5,99 / %5,79**, bias **+%5,98 / +%5,71**. Ciro kapsaması **%100**.
- **Bölge** · WAPE **%9,69 / %11,33**, MAE **33.469,68 / 39.120,90**, RMSE **83.876,10 / 94.787,15**, MAPE **%15,18 / %18,60**, bias **+%6,49 / +%5,74**. 99 ilçenin ciro kapsaması **%99,97**.
- **Ürün** · WAPE **%25,06 / %29,52**, MAE **2.652,80 / 3.125,37**, RMSE **13.097,29 / 12.330,53**, bias **+%5,23 / +%10,70**. MAPE 4.231 sıfır gerçekleşme nedeniyle tanımsız. 3.015 SKU’nun ciro kapsaması **%93,35**. Geniş kohort **%96,09**.
- **Müşteri** · WAPE **%22,27 / %29,17**, MAE **3.768,89 / 4.935,34**, RMSE **9.010,73 / 11.764,75**, bias **+%5,56 / +%8,13**. MAPE 1.099 sıfır gerçekleşme nedeniyle tanımsız. 1.963 mağazanın ciro kapsaması **%97,15**. Geniş kohort **%98,54**.

Ürün modeli sekiz ayın her birinde WAPE’yi düşürdü. Sekiz aylık RMSE referansın üzerinde. Müşteri modeli de sekiz ayın tamamında WAPE’yi düşürdü ve en büyük birleşik kazanımı sağladı. Bölge modelinde seri-ay WAPE düşerken, sekiz aylık seri toplamlarına göre WAPE **%6,81**, referansta **%6,23**. Seçilen dört modelin sekiz aylık bias’ı pozitif.

## 2018 ve 2024 ile aynı takvim ayları

Ocak–Ağustos birleşik model WAPE’si şirket, bölge, ürün ve müşteri sırasıyla aşağıda. Her yıl o başlangıçtaki özgün kohortu kullanıyor. Yıllar arasında ürün ve müşteri kapsamasının değişmesi, farkların doğrudan model kazanımı olarak yorumlanmasını sınırlar.

- **2018 özgün** · **%4,63 / %11,99 / %20,83 / %22,35**. Ürün ve müşteri ciro kapsaması **%87,13 / %83,10**.
- **2024 özgün** · **%3,78 / %9,90 / %22,47 / %23,25**. Ürün ve müşteri ciro kapsaması **%84,38 / %82,64**.
- **2024 beşinci aşama** · **%4,21 / %11,08 / %23,23 / %22,21**. Ürün ve müşteri ciro kapsaması **%93,10 / %96,40**.
- **2025 beşinci aşama** · **%5,98 / %9,69 / %25,06 / %22,27**. Ürün ve müşteri ciro kapsaması **%93,35 / %97,15**.

2025’in bölge WAPE’si karşılaştırılan üç tarihsel değerden düşük. Şirket ve ürün WAPE’si üç tarihsel değerden yüksek. Müşteri WAPE’si 2024 beşinci aşamadan **0,06** puan yüksek ve kapsama **0,75** puan daha geniş. Tarihsel ay bazlı skorların ve seasonal naive değerlerinin dökümü tam sonuç dosyasında. [Tarihsel sekiz aylık skorlar](../../artifacts/evaluations/phase-five/holdouts/2025-jan-aug/scores.json)

## Tahmin aralıkları

2024 açılışından önce saklanan geliştirme kalibrasyonundan grup katsayıları geri elde edildi. İlk 1–6 ve 7–12 ay katsayıları, mühürlü 2025 nokta tahminlerinin ölçeğine uygulandı ve ilk sekiz ay değerlendirildi. Aralık genişliği hesaplanırken 2025 gerçekleşmeleri kullanılmadı. Aşağıda her yıl için gerçekleşen seri-ay kapsamı %80 ve %95 nominal aralık sırasıyla verilmiştir.

- **Şirket** · 2025 **%100,00 / %100,00**. Ortalama genişlik **7,64 / 11,41 milyon USD**. 2024 kapsamı **%100,00 / %100,00**. Şirket değerlendirmesinde sekiz gözlem var.
- **Bölge** · 2025 **%87,63 / %98,74**. Ortalama genişlik **178.118,97 / 334.069,97 USD**. 2024 kapsamı **%81,06 / %98,36**.
- **Ürün** · 2025 **%79,85 / %97,34**. Ortalama genişlik **19.011,39 / 27.014,71 USD**. 2024 kapsamı **%81,20 / %95,88**.
- **Müşteri** · 2025 **%86,57 / %97,79**. Ortalama genişlik **21.825,55 / 37.135,67 USD**. 2024 kapsamı **%84,29 / %96,85**.

Ürün %80 aralığı nominal kapsama yakın. Diğer üç kapsamda ve dört %95 aralığında gerçekleşen kapsama nominal düzeyden yüksek. Bu oranlar seri-ay başına marjinal kapsamı ölçüyor. Aylık kapsama ve ilk 1–8 ay aralık metrikleri özet JSON’da. 2018 kayıtları bu tahmin aralığı yöntemini içermiyor. [Tahmin aralıkları ve performans](../../artifacts/evaluations/phase-five/holdouts/2025-jan-aug/selected-metrics.json) · [Değerlendirme betiği](../../scripts/iowa_phase_five_jan_aug.py)
