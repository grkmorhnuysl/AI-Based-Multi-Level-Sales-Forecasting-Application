# 12 aylık ürün cirosu için araştırma notu

13 Aralık 2026 · Kaynak taraması ve önceliklendirme. Maliyet sınıfları göreli mühendislik tahminleridir. Makalelerdeki sonuçlar bu proje için ölçüm sayılmaz. Google Scholar taramasından makale kaydı doğrulanamadığından yayıncı, arXiv ve kurum bağlantıları kullanıldı.

## Önce hangi karar değişmeli?

Sabit bir değerlendirme kümesinde WAPE ve MAE, pozitif sabit çarpan dışında aynı kaybı ölçer. Koşullu beklenen mutlak hatayı medyan, kare hatayı ortalama en aza indirir. Sağ kuyruğu uzun satışlarda medyanın sistematik düşük toplam vermesi bu yüzden mümkündür. Gelecekteki rastgele toplamın tersini içeren **beklenen** WAPE için aynı sonuç kendiliğinden çıkmaz. Başlangıç başına eşit ağırlıkla raporlanan WAPE sıralaması da havuzlanmış MAE sıralamasından farklı olabilir. [Gneiting, Making and Evaluating Point Forecasts](https://www.bundesbank.de/resource/blob/635562/7d3de0f3fc003e5b4864828143f268cf/mL/2012-06-01-eltville-11-gneiting-paper-data.pdf)

[Yerel deneyde](evidence/cereal-spikes.md) Brier iyileşirken WAPE artabildi. Yeni hipotez, sıçrama olasılığının yanında normal ayın dağılımının sağ tarafını ve sıçramanın büyüklüğünü öğrenmek. Geçmiş ölçek s pozitifse Y/s için üç bileşen kullanılabilir. Sıfır kütlesi p₀, pozitif satışta sıçrama olasılığı p, iki koşullu dağılım Fₙ ve Fₛ olsun. x ≥ 0 için

    F(x) = p₀ + (1−p₀) [(1−p) Fₙ(x) + p Fₛ(x)]
    tahmin = s × inf{x ≥ 0 | F(x) ≥ q}

Normal ve sıçrama destekleri ayrılıyorsa p₀=0, p=0,20 iken medyan normal ayların 0,625 kantilidir. Bu örnekte sıçrama tutarını daha doğru bilmek karışım medyanını değiştirmez. Tutar bilgisi RMSE, üst sınır ve bütçe için yine değerlidir. Medyanı sıfır olan ürünleri tutmak için pozitif geçmiş ortalama ve tamamen sıfır geçmişte eğitime özel ölçek yedeği gerekir. Ölçekli mutlak hata kullanılırsa orijinal para birimindeki MAE için ağırlık s olmalıdır.

## Deney sırası ve reddetme nedenleri

| Öncelik | Yöntem ve maliyet | Sınanabilir katkı ve sınırlama |
|---|---|---|
| 1 | Global doğrudan XGBoost veya LightGBM kantilleri, CPU düşük–orta | Ortak modelde ufuk, geçmiş fiyat indirimi, aktif mağaza kapsamı, oynaklık ve son indirimden beri geçen süre. CatBoost yalnız anlamlı kategoriler varsa, hedef kodlamaları zaman sıralı. Aynı özelliklerle tek medyan, karışım medyanı ve geçmişten seçilen q ayrı ölçülsün. |
| 2 | Ürün ilişkileri, CPU orta | Sadece başlangıç öncesinde aynı mağazalarda satılan benzer fiyat ve paket boyundaki diğer ürünlerin promosyon sıklığı ve satış payı değişimleri. Kendi ürünü dışla. Marka veya paket eşlemesi yoksa mağaza örtüşmesi kullan. Rakip sinyallerini kaldırarak ölç. Ortak kampanya ve mevsimsel şoklar nedeniyle katsayıları nedensel ikame gibi yorumlama. |
| 3 | Hurdle, sıfır yığılmalı sayım modeli, Tweedie ve dağılımsal regresyon, CPU orta | Seyrek GBP satışlarında aralık, tekrar sipariş, müşteri sepeti ve ADI/CV² segmentleri anlamlı. Sayım modeli adet içindir. Pozitif sürekli ciro ve sıfırlar için 1 < p < 2 Tweedie ortalama referansı olabilir. Negatif iadelerde dağılım desteğini önce kontrol et. Karışım yoğunluk ağında az sıçrama, tanımlanabilirlik ve kalibrasyon sorunu var. |
| 4 | Geçmiş tahminleri birleştirme, CPU düşük–orta | Tamamlanmış iç pencerelerde hata ve sapma kısıtlı basit ağırlıklar öğren. Eşit ağırlığı karşılaştır. Segment uzmanları ve dinamik stacking ancak her segmentte yeterli bağımsız dönem varsa. Test başlangıcına yetişmeyen 12 aylık etiketleri dışla. |
| 5 | Bottom-up, top-down ve MinT, CPU düşük–orta | Yalnız aynı kapsamda eksiksiz toplamsal düğümlerde dene. Eksik kohortları şirket toplamına eşitleme. MinT için geçmiş dış örneklem hatalarında kovaryans küçültmesi gerekir. Kare hata hedefi ürün WAPE'sini garanti etmez. |
| 6 | N-HiTS, N-BEATS ve TiDE, GPU orta | Uzun ve çok sayıda haftalık seride ortak ağırlıklı doğrudan tahmin. Aylık 24 gözlem ve tek yıllık değerlendirme derin ağ seçimi için zayıf. Haftaları gelecekteki gerçekleşmelerle güncellemeden topla ve ay dağılımını örneklemler üzerinden hesapla. |
| 7 | DeepAR, TFT, PatchTST, GPU orta–yüksek | DeepAR örnek yolları bağımlı ay toplamlarında yararlı olabilir. TFT'nin bilinen gelecek girdileri burada çoğunlukla takvimle sınırlı. PatchTST için uzun bağlam ve boşluk maskesi gerekir. Bu modeller için eğitim, erken durdurma ve tekrarlı tohum maliyeti yüksek. |
| 8 | Chronos-2 ve TimesFM-3, yerel toplu çıkarım orta–yüksek | Önce sabit sürümle eğitimsiz tek seri ve çok seri kontrolü. Ön eğitim veri çakışması belirsizse bağımsız doğrulama iddiasından çıkar. Gelecek gerçekleşmiş fiyat ve kampanya yasak. |

Dayanaklar arasında [M5 sonuçları](https://www.sciencedirect.com/science/article/pii/S0169207021001874), [farklı başlangıçlardaki dayanıklılık incelemesi](https://www.sciencedirect.com/science/article/pii/S0169207021001400), [paket boyları arasında kampanya etkileri](https://www.sciencedirect.com/science/article/pii/S002243591200005X) ve [mevsimle birlikte kampanya modelleme](https://www.sciencedirect.com/science/article/pii/S0022435921000038) bulunuyor. M5'in 28 günlük adet ve WRMSSE görevi yıllık ciroya doğrudan taşınamaz.

Dağılım ve mimari adayları için [M5 GAMLSS](https://arxiv.org/abs/2107.06675), [Switch-Hurdle ön baskısı](https://arxiv.org/abs/2602.22685), [Nixtla NeuralForecast](https://github.com/nixtla/neuralforecast), [Nixtla HierarchicalForecast](https://github.com/Nixtla/hierarchicalforecast), [Amazon Science Chronos-2](https://www.amazon.science/blog/introducing-chronos-2-from-univariate-to-universal-forecasting), [Google Research TimesFM-3](https://research.google/blog/timesfm-3-a-zero-shot-foundation-model-for-multivariate-forecasting/) ve [temel model değerlendirme riskleri](https://arxiv.org/abs/2510.13654) incelendi. Model sağlayıcısı sonuçları bağımsız kanıt sayılmaz.

## Veri kararı

- [Iowa Department of Revenue](https://data.iowa.gov/catalog/dataset/1249) yıllık ürün ve mağaza siparişlerini yayımlıyor. 2012 kaydı [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) altında. Toptan sipariş genellemesi ayrı raporlanmalı. [Geliştirme protokolü](ASTRA_IOWA.md).
- [Chicago Booth](https://www.chicagobooth.edu/research/kilts/research-data/dominicks) yedi yılı aşan zincir geçmişi ve [haftalık UPC, fiyat ve promosyon](https://kiltsdata.chicagobooth.edu/docs/datasets/dominicks-scanner/) sunuyor. Yalnız akademik kullanım. Aynı zincirden yeni kategori dış işletme doğrulaması oluşturmaz.
- [UCI 502](https://archive.ics.uci.edu/dataset/502/online%2Bretail%2Bii) CC BY 4.0 ve yaklaşık iki yıllık işlemler sunuyor. [dunnhumby Complete Journey](https://www.dunnhumby.com/source-files/?sourcefile=https%3A%2Fwww.dunnhumby.com%2Fsites%2Fdefault%2Ffiles%2Fsourcefiles%2Fdunnhumby_The-Complete-Journey.zip) iki yıllık hane davranışı ve [Zenodo Polonya](https://zenodo.org/records/18342253) Aralık 2024–Ocak 2026 ile kısa. Son ikisinde ayrıca kullanım koşulları teyit edilmeden aktarım önerilmez.
- [Favorita kopyasında](https://huggingface.co/datasets/hsnalmasri/favorita) 2013–2017 mağaza ve ürün adedi ile promosyon var, birim fiyat alanı görünmüyor. [Rossmann](https://www.kaggle.com/c/rossmann-store-sales/data?select=store.csv) mağaza düzeyinde. Kaggle koşulları ve kopyaların yeniden kullanım hakları ayrıca denetlenmeli.

Harici eğitim deneyinde işletme başına ayrı geçmiş ölçekleri, aynı hedef kohortu, aynı model kapasitesi ve aynı kapanmış iç doğrulama pencereleri kullanılmalı. 2012'de başlayan Iowa geçmişi 1990'lardaki Dominick’s tahmininin veya 2011 GBP tahmininin eğitimine giremez. Ters yön zamansal olarak mümkün olsa da kaynak lisansı, tarihsel erişilebilirlik ve hedef tanımı ayrıca kayda girmeli. Belirsizlik için %80 aralığın kapsamı, genişliği ve kantil kaybı her ufuk grubunda birlikte raporlanmalı. Yalnız üç çakışmasız pencere varken Diebold–Mariano testinin asimptotik anlamlılığına güvenilmemeli.
