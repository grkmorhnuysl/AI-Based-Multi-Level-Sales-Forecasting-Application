# 23 Kasım — Görülmüş Online Retail II dönemlerinde doğruluk deneyleri

Kaynak: Daqing Chen, [Online Retail II](https://archive.ics.uci.edu/dataset/502/online%2Bretail%2Bii), UCI, CC BY 4.0.
Kanonik SHA-256: `417bf65ca7dd5db6b53e7360de3ac6890a9c1aa8dddeb13e731fa698296c6deb`.
Konfigürasyon: experiment-v1, SHA-256 `a4b31eb0e15a0edaf6caa767466698caaeecae1f885a4ff63d845994bd32fc66`.
XGBoost 3.4.1, seed 42, 32 ağaç, derinlik 3, öğrenme oranı 0,08.
2.403 ürün, geliştirme cutoff'unda donduruldu. 2010 Aralık–2011 Mayıs
doğrulama, 2011 Haziran–Kasım görülmüş kontrol dönemidir. Bunlar keşif
sonuçlarıdır. Kaynakta 36 tam ay bulunmadığından bağımsız test açılmadı.

| Aday, aylık doğrulama | MAE GBP | RMSE GBP | WAPE % | Bias % |
|---|---:|---:|---:|---:|
| Seasonal naive | 171,10 | 662,79 | 95,15 | +35,52 |
| Medyan | 120,16 | 538,37 | 66,82 | +3,64 |
| %50 seasonal / %50 medyan | 137,34 | 532,91 | 76,37 | +19,58 |
| %25 seasonal / %75 medyan | 126,18 | 516,50 | 70,17 | +11,61 |

Aylık ürün sınırları WAPE %25 ve mutlak bias %5. Hiçbir aday tüm kapıları
geçmedi. Medyan bias sınırını geçti, WAPE sınırını geçemedi. Seasonal naive
korundu. D04.05 kararı bu kıyas içindir.

D03.05: En büyük iki ürün-ay sapması gerçekleşenin üstündeydi. Haziran
2011'de £38.249 mutlak hata toplam hatanın %1,57'sini oluşturdu. En büyük
faturanın ay cirosundaki payı %63,58 ve geçmiş satır medyan fiyatı £2,10,
hedef ay medyanı £3,75 idi. Eylül'de £35.000 hata, %43,61 tek fatura payı
ve £2,55 → £0,825 medyan fiyat değişimi görüldü. Her iki seri de daha önce
18 veya daha fazla aktif ay geçirmişti. Tutar ve fiyat bileşimi
hipotezleri raporlandı; gözlem nedensellik kanıtı değildir.

D05.04: Aynı 14.418 gözlemde altı aylık MAE seasonal naive £169,24,
recursive £120,11 ve direct £114,51. Bias sırasıyla +%44,08, −%15,91 ve
−%22,26. 18 aylık eğitimde h=12 için satır sayısı sıfır. Yıllık direct
uygun değil ve h=7–12 için bu veriyle skor çıkarılmadı.

D05.06: Ham hedefli recursive modelde lag çıkarımı MAE'yi £124,48'e,
seviye çıkarımı £127,95'e, dağılım çıkarımı £121,59'a yükseltti.
Seyreklik çıkarımının farkı yuvarlanınca £0,00. Ham hedefli direct
modelde dağılım çıkarımı £114,37 MAE verdi fakat bias −%23,13 oldu.
`expm1` geri dönüşlü log modelin bias'ı recursive için −%69,10 ve
direct için −%68,95 oldu. Fiyat/promosyon özellikleri kullanılmadı.

D06.03: Aylık aralıklar 14.418 doğrulama artığından kalibre edildi.
Sonraki 14.418 gözlemde %80 aralığın kapsaması %81,72 ve ortalama
genişliği £271,62. %95 aralık için %94,63 ve £821,35. Ufka ilişkin bu
kanıt h=1 içindir. Aralık kalibrasyonu farklı dağılımlara aktarılmaz.

Tekrar üretim: `python -m app.historical_accuracy CSV PROFILE docs/contracts/experiment-v1.json OUTPUT`.
Yerel veri ve sonuç dosyaları Git dışında tutulur.
