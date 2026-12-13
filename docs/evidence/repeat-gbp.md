# Gelecek 12 ayın cirosu · tekrar sipariş ve takvim deneyi

## Karar

%30 WAPE hedefine ulaşılmadı. Uygulamanın varsayılan modeli değişmedi. 24 tam ayın tamamı daha önce görüldüğünden aşağıdaki GBP sonuçları keşifseldir. [Plan](../12_AYLIK_WAPE_30_PLANI.md) ve [önceki deney](hurdle-gbp.md).

Kasım 2010 kapanışında 2.403 ürün ve 395 müşteri sabitlendi. Her seri başlangıç ayında gözlenmiş ve ilk 12 ayın en az altısında satış yapmıştır. Aralık 2010–Kasım 2011 tek başlangıçtan tahmin edildi. Ay içi satış eklenmedi. Yıllık hata tüm seri-ayların mutlak hata toplamının ciro toplamına oranıdır.

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online_retail%2Bii) ve [Online Retail](https://archive.ics.uci.edu/dataset/352/online%2Bretail) 9 Aralık 2011’de biter. İkinci arşiv ek bir yıllık test sağlamaz. Aynı işletmeye ait doğrulanmış ek stok, ileri sipariş ve sonraki satış arşivi bulunamadı.

## GBP sonuçları

Aylık toplamlar önceki deneysel XGBoost modelinden alındı. Bu nedenle yöntemler toplam sapmayı değiştirmeden seri paylarını sınar. En az dört aylık geçmişten eğitim örnekleri türetildi. İlk 12 aylık eğitimde en uzun öğrenilebilir ufuk 8 aydır. Daha uzun ufuklar için ağaçların öğrenebildiği son aralık ve önceki yılın takvimi kullanılır.

- xgb önceki deneysel model, repeat son dört ayın satış aralığı, fatura büyüklüğü, alıcı veya ürün yoğunlaşması ve tekrar sipariş payıyla eğitilen iki XGBoost kantil modelinin ortalamasıdır.
- calendar tekrar sipariş modelini önceki yılın aynı ayının göreli yoğunluğu ile düzeltir. blend bu adayı xgb ile eşit ağırlıkta birleştirir.
- frequency fatura sayısı ve tutarını ayrı tahmin eder. bulk medyanın üç katını aşan fatura kısmını ayırır ve bu kısmı tekrar sıklığına göre azaltır.

| Kapsam | Model | WAPE % | Sapma % | MAE £ | RMSE £ | 6 aylık karşılaştırmada xgb’den iyi başlangıç |
|---|---|---:|---:|---:|---:|---:|
| product | bulk | 70.879 | -9.841 | 128.93 | 557.30 | 1/7 |
| product | frequency | 69.042 | -9.841 | 125.59 | 544.54 | 0/7 |
| product | xgb | 69.891 | -9.841 | 127.13 | 568.89 | 0/7 |
| product | repeat | 67.998 | -9.841 | 123.69 | 534.96 | 1/7 |
| product | calendar | 66.205 | -9.841 | 120.43 | 513.27 | 1/7 |
| product | blend | 67.450 | -9.841 | 122.69 | 536.37 | 3/7 |
| customer | bulk | 77.108 | -13.646 | 531.89 | 1755.56 | 6/7 |
| customer | frequency | 76.953 | -13.646 | 530.82 | 1801.33 | 5/7 |
| customer | xgb | 82.416 | -13.646 | 568.50 | 1809.28 | 0/7 |
| customer | repeat | 77.504 | -13.646 | 534.62 | 1749.15 | 4/7 |
| customer | calendar | 76.080 | -13.646 | 524.80 | 1734.47 | 6/7 |
| customer | blend | 78.667 | -13.646 | 542.64 | 1756.74 | 7/7 |

Kasım 2010–Mayıs 2011 arasındaki yedi kapanışın her birinden sonraki altı ay karşılaştırıldı. Pencereler örtüşür. Üründe calendar yalnızca ilk başlangıçta iyileşti. Müşteride yedi başlangıcın altısında iyileşti ama yıllık sapma sınırı aşıldı. Bu sonuçlar model değişikliği için yeterli değildir.

## Hata incelemesi

Tek bir faturanın seri-ay cirosunun en az yarısını oluşturduğu aylar calendar mutlak hatasının ürünlerde %17,02, müşterilerde %50,85 kadarını oluşturuyor. Bunlar yalnızca sonradan belirlenebilen gruplardır.

Her seri için gerçekleşmeler üzerinden en iyi tek çarpanı seçmeye izin veren hesap, calendar aylık dağılımı korunursa ürün WAPE’sini en iyi %45,88’e, müşteri WAPE’sini %60,94’e indirebiliyor. Bu yalnızca sabit çarpan ailesine ait sınırdır. Gerçek gelecek fatura sayısı bilinse ve geçmiş ortalama fatura tutarı kullanılsa dahi aynı deneyde hata %40,54 ve %41,29 olurdu. Bu değerler model puanı değildir. Sonraki veri önceliği siparişin hangi ayda ne kadar ciro oluşturacağına ilişkin tahmin anında kayıtlı bilgiler ve daha uzun aynı işletme geçmişidir.

## Ayrı USD testi

[Chicago Booth Kilts Center, Dominick’s Cereals](https://www.chicagobooth.edu/research/kilts/research-data/dominicks) satış dosyası data/raw/dominicks/wcer-csv.zip olarak yerelde saklandı. SHA-256 betikte doğrulanır. 6.602.582 satır, 490 UPC ve 93 mağaza. [Kod kitabına](https://www.chicagobooth.edu/-/media/enterprise/centers/kilts/datasets/dominicks-dataset/dominicks-manual-and-codebook_kiltscenter) göre haftalık ciro PRICE × MOVE / QTY, OK=1. Haftayı kapanış ayına atadık. Bu aylık tutarlar günlük işlemlerden hesaplanan takvim aylarına tam karşılık gelmez.

1990–1991 tam haftalı ve en az altı aktif aylı 194 ürün sabitlendi. 1992 seçiminde %10 mutlak sapma sınırını karşılayan en düşük WAPE’li aday son 12 ayın hafta sayısına göre düzeltilmiş medyanı oldu. 1993 kontrolüne kadar seçim sabit kaldı. Geçmişte eksikleşen aylar yalnız önceki ay ile dolduruldu. Hedefte eksik haftalı ürün-aylar ölçülmedi. 219. hafta tamamen geçersizdi. Geçerli mağaza kayıtları ürün bazında toplandığından mağaza kapsamı değişebilir.

| Dönem | Kapsam | Mevsimsel WAPE | Medyan WAPE | Medyan sapması |
|---|---:|---:|---:|---:|
| 1992 seçim | 2.190 / 2.328 | %41,02 | %33,20 | −%2,70 |
| 1993 kontrol | 1.871 / 2.328 | %46,38 | %33,82 | −%8,43 |

Bu test ayrı bir ürün kategorisinde yöntem karşılaştırmasıdır. GBP modelinin bağımsız doğrulaması sayılmaz. 1990–1993 dönemleri artık görülmüştür.

## Tekrar çalıştırma

```powershell
$env:PYTHONPATH='backend;scripts'
backend/.venv/Scripts/python.exe scripts/repeat_gbp.py
backend/.venv/Scripts/python.exe scripts/cereal_benchmark.py
backend/.venv/Scripts/python.exe -m pytest -q scripts/test_repeat_gbp.py scripts/test_hurdle_gbp.py
```

artifacts/evaluations/repeat-gbp dizininde scores.csv genel ve ufuk sonuçları, stability.csv altı aylık pencereler, diagnostics.csv gerçekleşmeli tanı hesapları, segments.csv yüksek hacimli ve seyrek seri sonuçları, cereal.csv ayrı USD deneyi için üretilir. lead=0 tüm ufukları kapsar.
