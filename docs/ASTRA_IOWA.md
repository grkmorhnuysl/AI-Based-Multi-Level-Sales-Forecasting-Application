# Iowa Liquor Sales · geliştirme kümesi

13 Aralık 2026 tarihinde State of Iowa, Department of Revenue, Alcohol Operations Bureau tarafından yayımlanan yıllık sipariş arşivleri kullanıldı. Beş kaynak sayfasında da [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) bağlantısı doğrulandı. Arşivler Git dışında, `data/raw/iowa/YYYY.zip` altında. [Federal katalog örneği](https://catalog.data.gov/dataset/iowa-liquor-sales-2012) ile doğrulanan indirme adresi `https://idh-be.iowa.gov/api/v1/datasets/{id}/rows.csv`. Uzantısı CSV olmasına karşın sunucu birden fazla CSV içeren ZIP döndürüyor. Yerel uzantı düzeltildi, içerik değiştirilmedi. Dinamik ZIP zaman damgası nedeniyle yeniden indirilen dosyanın özeti değişebilir.

Bu kaynak lisanslı mağazaların tedarik siparişlerini gösterir. USD tutarı mağazanın nihai tüketiciye satışını ölçmez. Marka, kategori, şişe hacmi ve satıcı tanımları var. Takvimli promosyon planı, stok ve son tüketici kimliği yok. Sipariş tarihinin geçmişte hangi gün erişilebilir olduğu ayrıca kaydedilmemiş. Sonuç yalnız tarihsel aktarım deneyi olabilir.

## Dosya ve kapsam denetimi

Yılların tamamındaki dört ayrı CSV parçası dosya başına sonuna kadar okunarak ZIP bütünlüğü ve satır sayıları denetlendi. 2014'ün ilk iki aktarımı HTTP 200 yanıtına rağmen 4 Aralık'ta kesildi. [Yeniden oluşturulan resmî indirme](https://idh-be.iowa.gov/api/v1/datasets/1251/rows.csv?download=true) ile arşiv tamamlandı. Eksik kopyalar kullanılmadı ve temizlendi.

| Kaynak | Bayt | ZIP SHA-256 |
|---|---:|---|
| [2012](https://data.iowa.gov/catalog/dataset/1249) | 431253959 | `2a9ae2a4ab3e4c6eb6fc1feee9a2bf3d6e8bedb4c594c1b00c2e39ab98808d41` |
| [2013](https://data.iowa.gov/catalog/dataset/1250) | 427521545 | `f54ad290d923204128691aed251c8f1d2c3cbf68ce102a2c325090d3e17f2d7c` |
| [2014](https://data.iowa.gov/catalog/dataset/1251) | 434564430 | `49380dd09068d861bcc8cb32e6efcdee264740a9801d45c5c4b684632f9fbc48` |
| [2015](https://data.iowa.gov/catalog/dataset/1252) | 452752537 | `5bdb46683d613f34a1072a0199766e1ab7a18b0899e1262a1a11ff8841e870a4` |
| [2016](https://data.iowa.gov/catalog/dataset/1253) | 469924295 | `0095bdc50eaec435375a04a3d133ea36f7b8284c7a5e4a40f217f5b67a8171c1` |

| Yıl | İlk ve son tarih | Satır | Ürün | Mağaza | Kayıtlı gün | İşlem kaydı olmayan takvim günü, Ocak–Aralık |
|---|---|---:|---:|---:|---:|---|
| 2012 | 03.01–31.12 | 2082059 | 3146 | 1226 | 230 | 13, 12, 12, 12, 11, 11, 11, 11, 12, 8, 11, 12 |
| 2013 | 02.01–31.12 | 2063763 | 3359 | 1274 | 237 | 12, 10, 14, 11, 10, 10, 11, 11, 12, 9, 10, 8 |
| 2014 | 02.01–31.12 | 2097796 | 3592 | 1319 | 222 | 12, 12, 13, 11, 13, 12, 12, 14, 13, 10, 13, 8 |
| 2015 | 05.01–31.12 | 2184483 | 3595 | 1375 | 227 | 14, 11, 12, 12, 13, 8, 12, 13, 10, 12, 12, 9 |
| 2016 | 04.01–30.12 | 2279893 | 3724 | 1462 | 246 | 15, 10, 9, 12, 10, 9, 11, 8, 8, 10, 9, 9 |

Toplam 10.707.994 satır, 60 takvim ayının tümünde kayıt var. Her yıl içindeki iki ardışık kayıtlı tarih arasında en fazla beş gün var. Boş günler hafta sonu, kapalı gün veya eksik bildirim olabilir. Bu bulgu her mağaza ve ürünün gözlendiğini garanti etmez. Ürün-ay bazında kayıtsızlığın sıfır **kayıtlı sipariş** olarak yorumlanacağı durumlarda kaynak bütünlüğü varsayımı açıkça yazılmalı. Stokta bulunurluk veya gizli talep çıkarımı yapılamaz.

- Yıl içinde tekrarlanan `invoice_id` yok. Tarih, ürün, mağaza, satır kimliği ve adet dolu. Negatif adet veya negatif ciro görülmedi. Kimlikler metin olarak okundu.
- 2012'de iki ürün-ayda toplam 10 satırın `sales_dollars` alanı eksik. Eksik tutar içeren ürün-aylar bilinmiyor olarak işaretlenmeli. Gözlenmiş sıfır USD satırları yıllara göre 3080, 4, 0, 0 ve 526. Bunlar eksik tutarlarla birleştirilmemeli.
- `state_bottle_retail` tüm yıllarda boş. Etkin fiyat yalnız geçmişte bilinen ve miktarı pozitif satırlardaki `sales_dollars / sales_bottles` oranıyla türetilebilir. 2016'daki altı sıfır adetli kayıtta fiyat tanımsız. Hedef ürün cirosu için tutarı doğrudan kullan.

## Kör değerlendirme tasarımı

- 2012–2013 başlangıç eğitimi. Ocak 2014, 2015, 2016 ayrı 12 aylık, çakışmasız geliştirme pencereleri. Her başlangıçta yalnız daha eski satırları kullan. Geçmiş 24 ayda en az altı pozitif ayı olan ürünleri tek seferde sabitle. Satışı kesilenleri ufukta koru. Yeni ürün ve eksik tutar kapsamını ayrıca raporla.
- 2017 tek başlangıçlı kapalı değerlendirme olarak ayrıldı. **2017 ve sonraki yıllara ait sipariş satırları indirilmedi ve incelenmedi.** Yöntem, veri sözleşmesi, maske, başlangıç kohortu, kod özeti ve ileri tahminler kilitlenmeden indirme. Tek yıllık bağımsız sonuç %80 sürekliliği kanıtlamaz.
- Ek eğitim için yalnız 2012 öncesindeki, erişim ve lisans koşulları doğrulanmış kaynakları düşün. Aynı Iowa pencerelerinde yalnız Iowa ile eğitilen modelin karşısına aynı mimariyle ölçekli aktarım modelini koy. İşletme gelirlerini birleştirme. Başlangıçtan sonra oluşan fiili fiyat ya da mağaza sayısını modele verme.

## Sonradan açılan yıllar · 13 Aralık 2026

Yukarıdaki körleme durumu ilk geliştirme aşamasını anlatır. 2017 IA-TEST-01 kilidinden sonra, 2018–2020 ise IA-FWD-03 protokolü kayda geçtikten sonra açıldı. Kaynak State of Iowa Department of Revenue, Alcohol Operations Bureau. [CC BY](https://creativecommons.org/licenses/by/4.0/). İndirme adresinde rows.csv?download=true kullanıldı. Ham ZIP'ler data/raw/iowa içinde. Yerel dönüşümler aylık toplama ve 2020 için birebir tekrar kaldırma. Her yılda 12 ayın tamamı mevcut. Fatura satırı, tarih, mağaza, ürün, adet ve ciro alanlarında eksik yok. Günlük eksiksizlik sonucu çıkarılamaz.

| Kaynak | Benzersiz satır | ZIP SHA-256 |
|---|---:|---|
| [2017](https://data.iowa.gov/catalog/dataset/1254) | 2.291.276 | 4307618307e165bdf54920da282c2f3f121ede138ffcf745050fb77ac535a8d6 |
| [2018](https://data.iowa.gov/catalog/dataset/1255) | 2.355.558 | becb25af5a517f0122210d8b802d58a60bb26ae382014f7aec66e5989bd6dcf2 |
| [2019](https://data.iowa.gov/catalog/dataset/1256) | 2.380.345 | 9218d6afaeb675af101d01101dd9ad1b6cd18a7d418c6a2f327fc0bf979355d4 |
| [2020](https://data.iowa.gov/catalog/dataset/1257) | 2.614.365 | 592a63a06313020a99a750a0ee66a9bf72d31f16f90d8f4ce3e61e1c3e29c0e0 |
| 2020 türetilmiş verified/2020.zip | 2.614.365 | 5aa4d055cfd037dac59be60f272bb2c2e146a0d2f44ba739c61e23fc2cc34a27 |

Ham 2020 ZIP içinde 3.030.775 satır var. [Tekilleştirme ve kapsam](ASTRA_REPLICATION.md). Türetilmiş arşivi yeniden sıkıştırmak ZIP üst bilgileri nedeniyle farklı özet üretebilir. Mevcut dosyayı kilitlerle birlikte koru.
