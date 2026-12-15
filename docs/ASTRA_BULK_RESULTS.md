# Büyük faturalar ve açık siparişler · 14 Aralık 2026

[Ön kayıt ve sonradan eklenen kapsam tanısı](ASTRA_BULK_PROTOCOL.md). İki ayrı işletme ve iki ayrı hedef. Daha önce görülen dönemlerde geliştirme. Her başlangıçta 12 ayrı ay birlikte tahmin edildi. Yıl içinde güncelleme yok. Üretim seçimi yapılmadı.

## GBP-BULK-09

Aralık 2010–Kasım 2011, tek başlangıç. Hatalar GBP, bias tahmin eksi gerçek. Fatura numarası tek aya ait. Büyük fatura eşiği geçmiş şirket toplamlarından 924,11 GBP. Bir ürünün faturadaki kendi tutarı küçük olsa da sınıf faturanın toplamıyla belirleniyor. İç eğitimde eşik her başlangıçta yeniden hesaplandı. En uzun eğitim ufku 8 ay. Son dört ufuk için doğrudan öğrenilmiş örnek yok.

| Kapsam ve model | WAPE % | Bias % | MAE | RMSE | WAPE farkı için %95 aralık, puan |
|---|---:|---:|---:|---:|---:|
| 2.403 ürün, ortak kantil | 64,783 | −9,841 | 117,839 | 520,445 | — |
| Tek Tweedie | 69,135 | −9,841 | 125,756 | 522,686 | +2,89 … +5,82 |
| İki bileşen | 69,182 | −9,841 | 125,842 | 523,786 | +2,75 … +5,96 |
| Eşit karışım | 66,493 | −9,841 | 120,951 | 518,618 | +0,85 … +2,50 |
| 395 müşteri, takvim | 76,080 | −13,646 | 524,797 | 1.734,469 | — |
| Tek Tweedie | 76,314 | −13,646 | 526,410 | 1.748,778 | −1,35 … +1,36 |
| İki bileşen | 77,221 | −13,646 | 532,668 | 1.771,462 | −0,63 … +2,78 |
| Eşit karışım | 76,240 | −13,646 | 525,901 | 1.760,506 | −0,86 … +1,19 |

Her aday aynı tahmini aylık kohort bütçesine ölçeklendiğinden toplam bias sabit. Aralıklar 2.000 eşleştirilmiş seri örneklemesinden, tohum 42. Ortak fatura ve zaman etkilerini kapsamıyor. Yıllar arası genelleme çıkarılamaz.

Üründe tek ve çift Tweedie arasında yalnız 0,047 puan fark var. Ayrıştırmanın ek faydası görülmedi. Çift modelde geçmiş hacim üst %10 için WAPE %57,32 → %58,17, diğerlerinde %79,63 → %91,08, geçmişte 6–8 aktif ayı olan alt grupta %116,98 → %233,13. Son grup diğer gruplarla kesişebilir. 1–3, 4–6 ve 7–12 aylarda hata sırasıyla %60,24 → %63,05, %71,15 → %76,31 ve %64,48 → %69,41. Kayıp tüm ufuklarda görülüyor.

### Gerçekleşen büyük faturaları sonradan yerine koyma

| Normal tahmin sabitken sağlanan bilgi | Ürün WAPE % | Müşteri WAPE % |
|---|---:|---:|
| Modelin kendi tahmini | 69,182 | 77,221 |
| Gerçek yıllık büyük fatura tutarı, tahmini aylık paylar | 58,024 | 72,326 |
| Gerçek aylık paylar, tahmini yıllık büyük fatura tutarı | 56,305 | 59,571 |
| Her ayın gerçek büyük fatura tutarı | 35,187 | 39,785 |

Gerçek yıllık tutar sıfırsa pay tanısında tahmini profil korunur. Bu senaryolar geleceği kullanır ve tahmin sıralamasına girmez. Son satır bu normal bileşenin kalan hatasını gösterir. Genel bir alt sınır değildir. Müşteri tarafında özellikle aylık dağılım bilgisi değerli görünüyor.

Ürün kohortunun gerçek cirosunun %50,30'u büyük faturalarda. Tahmin edilen büyük bileşen gerçek cironun %41,08'i. Bu fark 9,22 puanlık eksik tahmini açıklıyor. Gerçek büyük tutarın %39,17'si geçmişte görülmüş müşteri–ürün çiftlerinden, %16,53'ü bilinen müşterinin yeni eşleşmelerinden, %8,74'ü yeni müşterilerden, %35,55'i kimliği eksik kayıtlardan geliyor. Kimliksiz faturalar yeni müşteriye yazılmadı. Fatura tarihi ön sipariş tarihi sayılmadı.

## DC-OPEN-10

[DataCo](https://data.mendeley.com/datasets/8gx2fvg2k6/5) sevk ayındaki pozitif satır değerleri, kaynak para birimi. İptal ve iadeler nihai durumdan filtrelenmedi. Net ciro iddiası yok. Şubat 2016–Şubat 2017 arasında 13 başlangıç. Her birinde 54 geçmiş ürün. Geçmişte sevkin zamanında işlendiği ve planlı gün sayısının değişmediği varsayımı doğrulanamıyor.

| Yöntem | Ortalama WAPE % | Örnek std | En kötü % | ≤%30 | Birleşik WAPE % | Bias % | MAE | RMSE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Geçen yıl aynı ay | 16,005 | 16,231 | 57,857 | 11/13 | 14,187 | +7,361 | 2.258,556 | 10.795,821 |
| Önceki açık tutarı çıkar | 16,595 | 16,302 | 58,768 | 11/13 | 14,769 | +6,300 | 2.351,261 | 10.894,571 |
| Güncel açık tutarı yerleştir | 15,976 | 16,260 | 57,941 | 11/13 | 14,155 | +7,321 | 2.253,454 | 10.795,569 |

Birleşik ölçüler tüm başlangıç–ürün–ay hücreleri üzerinden. Açık siparişler ortalamada yıllık kohort değerinin %1,04'ünü kapsıyor. İlk ay birleşik WAPE %6,959 → %6,599 ve MAE %5,18 azalıyor. 2–12 aylar tüm yöntemlerde aynı, WAPE %14,893. Yıllık MAE yalnız %0,226 azalıyor. 7/13 WAPE kazanımı var. Komşu yıllar 11 ay örtüşüyor. Yalnız iki çakışmayan pencere bulunduğu için anlamlılık iddiası yok.

### DC-COVER-10D · sonuç sonrası tanı

İlk ay referans mutlak hata toplamının tüm ufuklardaki toplam hataya oranı %4,364. Diğer aylar değişmezken ilk ay hatası sıfır yapılsa bile birleşik yıllık MAE için %5 kazanım matematiksel olarak mümkün değil. Bu sınır sadece bu veri, referans ve müdahale için geçerli.

En kötü başlangıç Şubat 2017. Geçmiş 54 ürünün son sevki 8 Ekim 2017. Kasım 2017–Ocak 2018 döneminde arşivde yalnız farklı ürünler var. Kohort dışı ürünlerin 12 aylık tutar payı %27,04. Geçmiş son üç ayda hareketsizlik göstergesi bu 54 üründen hiçbirini işaretlemiyor. Son üç hedef ayda kayıt yokluğu, gerçek satışsızlık, ürün kodu değişimi ve örneklem değişimi açısından ayırt edilemiyor. Arşiv toplamında boş hücreler sıfır olarak tutuldu. İşletmenin gerçek talebi hakkında bu hücrelerden kesin sonuç çıkarılamaz. Bu sebeple 11/13 geçiş bağımsız başarı kanıtı sağlamıyor.

## Tekrar üretim

Proje kökünde backend sanal ortamıyla çalıştır. İlk betik veri, protokol, bağımlı kod ve sürümlere bağlı dizini yazdırır. Bitmiş NPZ dosyalarını atlar. İkinci betik aynı dizine metrics.csv, series.csv ve coverage.csv yazar.

~~~powershell
$py='backend/.venv/Scripts/python.exe'
$env:PYTHONPATH='backend;scripts'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='2'
& $py scripts/astra_bulk.py
& $py scripts/astra_bulk_report.py artifacts/evaluations/astra/bulk/9ef271ee6bbd5306
& $py -m pytest -q scripts
~~~

Rapor kodu SHA-256 3D162DFDE6230152A3E4481AC677D88812E5E3C610CAC494E5CA8797362EAAB6. Ön tanı koşusu 0653e70d2d76f741 ile son koşunun 15 dosyasındaki tüm süre dışı diziler birebir aynı. Önceki GBP-MIX-08 gerçekleşmeleri ve referansları ayrıca karşılaştırıldı. Ürün 13,47 sn, müşteri 7,67 sn, DataCo toplam yaklaşık 1 sn. Ortak veri okuma hariç. Tepe bellek ve ayrı çıkarım süresi ölçülmedi. İlk başlangıçta 12 aylık geçmişle yıllık fark ölçeği hesaplanamadığı için ortak mevsimsel MASE ve RMSSE sunulmadı.

Sonraki veri gereksinimi, başlangıç tarihinde arşivlenmiş ürün listesi, kod eşleştirmeleri, teyitli teslimat takvimi ve değişiklik zamanları. Kimlik ve kapsam doğrulanmadan aynı kesitte eşik araması yapılmayacak.
