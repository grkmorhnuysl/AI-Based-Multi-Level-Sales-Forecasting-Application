# Dominick's: 36 tam ay ve ayrılmış 12 aylık USD deneyi

Veri: Dominick's Finer Foods, [University of Chicago Booth School of Business, Kilts Center for Marketing](https://www.chicagobooth.edu/research/kilts/research-data/dominicks).
Akademik araştırma kullanımı için yayımlanan Customer Count Stata arşivinin
`ccount.dta` dosyası. [Kod kitabı](https://www.chicagobooth.edu/-/media/enterprise/centers/kilts/datasets/dominicks-dataset/dominicks-manual-and-codebook_kiltscenter)
`grocery` alanını fişlerden derlenen günlük USD market departmanı satışı olarak tanımlar.

- Dosya SHA-256: `b55d28f83a27447f551a9d60776b4f6b4fe5ed817bc2a58f446ff838963a7086`.
- Uygunluk yalnız mağaza ve tarih alanlarından belirlendi. Geçersiz tarih
  biçimleri dışarıda bırakıldı. Aynı mağazada her takvim günü tam bir
  kez bulunuyorsa ay kapsama alındı. En geç bitiş tarihli 36 ardışık ay,
  eşitlikte en küçük mağaza kodu kuralı mağaza 75'i seçti.
- Eğitim Temmuz 1990–Haziran 1991, doğrulama Temmuz 1991–Haziran 1992,
  proje içinde ayrılan test Temmuz 1992–Haziran 1993. Seçim aşaması
  test ayı ciro değerlerini dönüştürmedi, toplamadı ve skorlamadı.
- Birim USD. Gözlem mağaza-gündür; doğrudan market departmanı cirosu
  kullanıldı. Bu, zincir toplamı, GBP, UPC ürün serisi, ülke ayrımı
  veya müşteri cirosu değildir. Müşteri sayısı bireysel kimlik değildir.
- Kaynak dosyası ve ayrıntılı deney çıktıları Git dışında. Kayıtlı
  tahminler ve seçim aynı anda yazılıp sonra ayrı komutla skorlandı.
  Test makbuzu seçim dosyasını
  şu SHA-256 ile bağlar:
  `8674171621202872d4eb3aa0c991c39de2215e4df58d919538c0aadc1600a8dd`.

| Doğrulama adayı | MAE (USD) |
|---|---:|
| Seasonal naive | 54.517,59 |
| Medyan | 56.566,18 |
| %50 seasonal / %50 medyan | 55.541,88 |
| %25 seasonal / %75 medyan | 56.054,03 |

Seçilen seasonal naive için ayrılmış 12 ayda MAE 88.877,14 USD,
RMSE 98.300,70 USD, WAPE %17,88 ve bias −%17,88. Referansın kendisi
seçildiği için aday iyileşmesi gösterilmedi. Bu sonuç yalnız bu
mağaza ve departman içindir. Ayrım bu proje için geçerlidir.
Kamuya açık geçmiş dönemin başka çalışmalarda kullanılmadığı iddia edilmez.
Ürün/GBP protokolünün ve üretim terfisinin kutuları açık kalır.

Tekrar üretim, Python 3.12 ve pandas 3.1.1 ile, repo kökünden:

```powershell
python -m app.dominicks_revenue select data/raw/dominicks/ccount.dta artifacts/evaluations/v2/dominicks-grocery-usd
python -m app.dominicks_revenue test data/raw/dominicks/ccount.dta artifacts/evaluations/v2/dominicks-grocery-usd
```

Mevcut koşu diziniyle ikinci test çalıştırması makbuz nedeniyle reddedilir.
Yeni bir değerlendirmede bu 12 ay görülmüş sayılır.
