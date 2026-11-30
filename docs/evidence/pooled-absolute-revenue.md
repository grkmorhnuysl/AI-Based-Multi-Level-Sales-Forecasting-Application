# Ürün ve müşteri cirosu için sabit başlangıçlı model deneyi

**29 Kasım 2026 · Geriye dönük araştırma · Hedef %25 WAPE’nin altında**

Ölçü birimi, ürün-ay veya müşteri-ay başına pozitif brüt GBP cirosu. Aralık 2009–Kasım 2011 arasındaki 24 tam ay, Kasım 2010’da dondurulan 2.403 ürün ve 395 müşteri serisi kullanıldı. Uygunluk en az 12 tam ay ve 6 satışlı ay gerektiriyor. Bu deneydeki dönemler daha önce incelendi. Resmî SDD v1 programı ve bağımsız test kararı kendi kayıtlarında duruyor. [RAD/SDD izlenebilirliği](rad-sdd-izlenebilirlik.md) · [V1 deney sözleşmesi](../contracts/experiment-v1.json) · [Görülmüş dönemler](../contracts/seen-periods-v2.json)

## Hipotezler

- Aynı kapsamdaki serilerden birlikte öğrenmek, tek serideki kısa geçmişin etkisini azaltabilir. XGBoost’a geçmiş ciro ölçeği, satış sıklığı, son satıştan geçen süre ve yakın geçmişin oynaklığı verildi. Bir aday satışsız ayları içeren ciro dağılımının medyanını, diğeri log dönüştürülmüş tutarı öğrendi. Bütün özellikler her eğitim satırındaki iç başlangıç tarihinden önceki aylardan üretildi. [Montero-Manso ve Hyndman](https://era.robjhyndman.com/publications/global-forecasting/) · [WAPE ve medyan](https://robjhyndman.com/hyndsight/wape.html)
- Satış olasılığını ve pozitif tutarı ayrı yumuşatan TSB, sıfır satış dönemlerinde önceki tutarı düşürebilir. Repo içindeki mevcut %20 yumuşatma kullanıldı. Önceki müşteri RFM hurdle deneyinde fatura sıklığı ve harcama ayrı öğrenilmişti. [TSB makalesi](https://doi.org/10.1016/j.ejor.2011.05.018) · [Müşteri satın alma geçmişi](https://www.brucehardie.com/papers/018/) · [RFM hurdle deney kaydı](customer-rfm-hurdle.md)
- Son yılın en az 10 ayında satış görmüş serilerden hesaplanan ortak takvim deseni, tek serinin olağandışı aylarının etkisini azaltabilir. Desen kendi kapsamı içinde hesaplandı ve %50 düzleştirildi. Ayrıca önceki aktivite ağırlıklı tahminin %75’ini ve yeni medyan tahminin %25’ini kullanan karışım ölçüldü.

## Kasım 2010 başlangıcı

İlk altı ay Aralık 2010–Mayıs 2011. On iki ay Aralık 2010–Kasım 2011. İki ölçüm aynı başlangıçtan üretilen tek bir tahmin dizisini kullanıyor. Aktif medyan satırı önceki aktiviteye göre ayarlanan %75 medyan ve %25 seasonal naive karışımıdır. Pozitif bias toplamda fazla tahmini gösterir.

| Kapsam | Yöntem | Ay | WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Ürün | Seasonal naive | 6 | 95,15 | 171,10 | 662,79 | +35,52 |
| Ürün | Önceki aktif medyan | 6 | 72,91 | 131,11 | 535,41 | +12,94 |
| Ürün | Pooled medyan | 6 | 68,28 | 122,78 | 511,34 | +3,65 |
| Ürün | Seasonal naive | 12 | 93,55 | 170,17 | 695,44 | +39,85 |
| Ürün | Önceki aktif medyan | 12 | 73,69 | 134,04 | 541,87 | +13,83 |
| Ürün | Pooled medyan | 12 | **70,07** | 127,46 | 538,19 | +1,66 |
| Ürün | %25 pooled medyan karışımı | 12 | 71,96 | 130,89 | 529,54 | +10,79 |
| Müşteri | Seasonal naive | 6 | 98,76 | 610,57 | 1.839,81 | +28,92 |
| Müşteri | Önceki aktif medyan | 6 | 79,28 | 490,18 | 1.493,58 | +7,80 |
| Müşteri | %25 pooled medyan karışımı | 6 | 77,68 | 480,30 | 1.506,25 | +1,54 |
| Müşteri | Seasonal naive | 12 | 93,25 | 643,25 | 2.125,11 | +20,74 |
| Müşteri | Önceki aktif medyan | 12 | 75,57 | 521,30 | 1.716,90 | −1,78 |
| Müşteri | Pooled medyan | 12 | 77,20 | 532,55 | 1.791,50 | −25,82 |
| Müşteri | %25 pooled medyan karışımı | 12 | **74,26** | 512,27 | 1.712,61 | −7,79 |

## Mayıs 2011 başlangıcı

Aynı kohort korundu. Eğitim Mayıs 2011 sonuna kadar genişletildi. Haziran–Kasım 2011 arasındaki altı ay, bu yeni adaylar için görülmüş bir kontrol aralığıdır.

| Kapsam | Yöntem | WAPE % | MAE GBP | RMSE GBP | Bias % |
| --- | --- | ---: | ---: | ---: | ---: |
| Ürün | Seasonal naive | 91,99 | 169,24 | 726,62 | +44,08 |
| Ürün | Önceki aktif medyan | 60,57 | 111,43 | 496,54 | −0,86 |
| Ürün | Pooled medyan | 62,43 | 114,85 | 618,38 | −42,74 |
| Ürün | %25 pooled medyan karışımı | 58,90 | 108,36 | 515,44 | −11,33 |
| Müşteri | Seasonal naive | 88,78 | 675,93 | 2.376,41 | +14,10 |
| Müşteri | Önceki aktif medyan | 66,69 | 507,72 | 1.907,88 | −20,12 |
| Müşteri | Pooled medyan | 80,31 | 611,42 | 2.506,70 | −74,23 |
| Müşteri | %25 pooled medyan karışımı | 66,96 | 509,79 | 1.996,10 | −33,64 |

## Başarısız deneyler ve hata bileşenleri

- Log hedef adayı 12 ayda ürün/müşteri WAPE’sini sırasıyla %91,68/%97,96 ve toplam bias’ı +%41,16/+%38,93 verdi. TSB’de WAPE %97,06/%90,26, bias +%51,85/+%30,71 oldu. İki yöntem bu başlangıçta toplam fazla ciro tahmini üretti.
- Ortak mevsim adayı 12 ayda ürün/müşteri WAPE’sinde %76,36/%78,17 verdi. Müşteri RMSE’si bir miktar düştü, mutlak hata arttı. Ortak takvim etkisi, tekil alışveriş zamanlamasını açıklamakta yetersiz kaldı.
- Pooled medyan Mayıs başlangıcında her iki kapsamda da düşük ciro öngördü. Ürün karışımında bu başlangıçta WAPE kazanımına RMSE artışı eşlik etti. Müşteri karışımı ise iki hata ölçüsünde de önceki yöntemin gerisinde kaldı. Yeni adaylar bu nedenle çevrimdışı araştırmada kaldı.
- 12 aylık önceki aktif medyan tahmininin 28.836 ürün-ay satırının %34,32’si ve 4.740 müşteri-ay satırının %47,26’sı sıfır satıştı. Bu satırlar toplam mutlak hatanın %16,11 ve %27,41’ini oluşturdu.
- Başlangıçtan önceki pozitif aylık medyanın iki katını aşan gerçekleşmeler ürün ve müşteri satırlarının %10,39 ve %7,03’üydü. Aynı satırların toplam mutlak hatadaki payı %28,60 ve %30,00’dı. Bu sınıflama hata analizi için tahminden sonra kullanıldı.
- Nisan 2011’de toplam bias ürün/müşteride +%47,32/+%82,59 idi. Kasım’da sırasıyla −%12,06/−%17,39 oldu. Sabit tahmin dizisi her iki ayı da Kasım 2010 verisiyle üretir. Eylül, Ekim ve Kasım’da müşteri cirosu düşük tahmin edildiği için tek bir genel düzeltme katsayısı bütün ayları açıklamıyor.

## Veri sınırı ve yeniden üretim

Online Retail II işlemlerinde kampanya, stok ve açık siparişin tahmin anında bilindiğini doğrulayacak kayıtlar yok. Geçmiş işlem tarihi var, yayımlanma tarihi yok. Dunnhumby’nin The Complete Journey kaynağı hane alışverişi ve kampanya geçmişi içeriyor, ancak yalnız iki yıl kapsıyor. ARHyMST’nin yayımlanan girdisi 11 aylık, 46 gruplu alışveriş sepeti verisi. İki kaynak da 36 tam aylık bağımsız ürün ve müşteri ciro deneyi için yeterli kayıt sunmuyor. [Özellik erişim sözleşmesi](../contracts/feature-availability-v1.json) · [Dunnhumby](https://www.dunnhumby.com/source-files/) · [ARHyMST çalışması](https://doi.org/10.1371/journal.pone.0356990)

Open e-commerce 1.0, gerçek satın alma fiyatı, miktar, ASIN ve rastgele panel katılımcısı kimliği içeriyor. Kaynak metadatasında lisans CC0 1.0. Yayın yalnız araştırma kullanımını öngörüyor ve katılımcıların yeniden tanımlanmasını yasaklıyor. Panel harcaması USD cinsinden, projedeki perakendecinin cirosu GBP cinsinden. Açık kaynak yalnız ayrı bir dış karşılaştırma için inceleniyor. Geliştirme profilinin sınırı Ocak 2018–Ekim 2020. Olası doğrulama Kasım 2020–Ekim 2021, olası test Kasım 2021–Ekim 2022. Veri toplaması Kasım 2022’de başladığından Kasım ve Aralık 2022 güvenli dış sınırın dışında. Profilde sadece satın alma dosyasındaki tarih, ürün, katılımcı, fiyat ve miktar alanları incelenir. Daha sonraki dönemlerin değerleri bu profile girmez. [Veri arşivi](https://doi.org/10.7910/DVN/YGLYDY) · [Kaynak makalesi](https://pmc.ncbi.nlm.nih.gov/articles/PMC11091104/) · [Panel döneminin belgelendiği çalışma](https://doi.org/10.1371/journal.pone.0336571)

Dataverse dosyası `7616235` arşiv boyutu ve MD5 ile doğrulandı. SHA-256 `6efb098a6e01a9acb6e215402a450f4a848ed1b102ca016f9be6c4f03c585e1e`. Profil 34 geliştirme ayında 812.407 pozitif işlem ve 550 ürün kimliği eksik satır saydı. İlk profilin `1.0` biçimindeki miktarları reddettiği görüldü. Tam sayı değerli ondalıklar kabul edilerek profil tekrar elde edildi. SDD ile aynı uygunluk kuralında 467.123 gözlenen ürünün 12.048’i ve 4.861 katılımcının 4.238’i uygun. Uygun seriler ürün ve müşteri kapsamlarının geliştirme harcamasının sırasıyla %20,03 ve %98,82’sini karşılıyor. Ürün kapsamı bu dış karşılaştırmada dar kalıyor. Model karşılaştırması ve test skoru bu panelde henüz üretilmedi.

Python 3.12, XGBoost 3.4.1, NumPy 2.5.5. Kanonik CSV SHA-256 `417bf65ca7dd5db6b53e7360de3ac6890a9c1aa8dddeb13e731fa698296c6deb`. Ürün ve müşteri modelleri ayrı eğitildi. İlk başlangıçta doğrudan model en fazla dokuz adım eğitebildi, daha uzun adımlarda en son desteklenen adımın özelliğini kullandı. Değiştirilen ileri tarihli satışlar ve yeni kimliklerle eğitim girdisi ve tahminlerin değişmediği test edildi. [Deney kodu](../../backend/app/pooled_absolute_revenue.py) · [Kesim testleri](../../backend/tests/test_pooled_absolute_revenue.py)

```powershell
uv run --project backend --locked --extra forecasting python -m app.pooled_absolute_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/pooled-absolute-fixed.json
uv run --project backend --locked --extra forecasting python -m app.pooled_absolute_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/pooled-absolute-second-origin.json --sdd-test-origin
```

Her yöntem için WAPE, MAE, RMSE, bias, örnek sayısı ve sıfır satış sayısı JSON çıktısında yer alır. Yerel koşu dosyaları `artifacts/evaluations/goal-academic/pooled-absolute-fixed-final.json` (`36562bea24083c66bdc30329a91e44b19619c527e224f6a8b35c528cb972bdcc`) ve `pooled-absolute-second-origin-final.json` (`424d83906e9b0c98bc9f6554abef9762b903930247db67ba4a5da506d71ac0ab`).
