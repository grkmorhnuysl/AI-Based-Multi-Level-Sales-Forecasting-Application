# Iowa modellerinde doğrudan aşırı uyum denetimi

30 Kasım 2026 · Aşama 5 yöntemleri üzerinde sınırlı geliştirme deneyi.

Şirket modelinde trend sönümünü kaldırmak geçmişe uyumu artırdı, ancak dış doğrulama hatasını üç yılın üçünde de yükseltti. İlçe, ürün ve mağaza CatBoost modellerinin mevcut 4 derinlik ve 100 ağaç ayarında buna benzer, yıllar boyunca tekrarlanan bir bozulma görülmedi. Ürün modelinin hedef normalizasyonu, önceden tanımlanan yüksek cirolu SKU grubunda iki dolar ölçekli denemeden de daha düşük hata verdi. Bu sonuçlar mevcut ayarları korumayı destekliyor. Daha karmaşık adayların görülmemiş yıllarda nasıl davranacağı belirsiz.

[Eğitim ve doğrulama eğrileri](egri-ozeti.png) · [Etkileşimli eğrilerin Canvas kaynağı](iowa-dogrudan-overfitting.canvas.tsx) · [Birleşik ve yıllık metrikler](summary.json) · [Ağaç bazında kayıplar ve tam sonuçlar](results.json)

## Kronolojik tasarım

Deney 2020, 2021, 2022 ve 2023 ocak başlangıçları için sabit 12 aylık tahmin üretti. 2021–2023 dış yıllarının her biri için aday ayarı, bir önceki yılın sabit başlangıçlı doğrulamasında seçildi. Sonra seçilen ayar dış yılın ocak başından önceki gözlemlerle yeniden kuruldu ve o yıl bir kez puanlandı. Örneğin 2022 ayarını 2021 doğrulaması belirledi. Adaylar tek tek değiştirildi. Ağaç derinliği 2/4/6, L2 0,5/3/12, geçmiş 36/48/60 ay ve ağaç sayısı en fazla 160 olarak önceden sabitlendi. Model seçimi yalnız iç yılın USD MAE’sine, erken durdurma ise ayrı bir kolda iç yılın ağırlıklı normalize MAE’sine dayandı. Dış eğriler betimleyicidir. [Sabitlenen protokol](protocol.json) · [CatBoost erken durdurma tanımı](https://catboost.ai/docs/en/references/training-parameters/overfitting-detection)

Aynı başlangıçta tüm yöntemler, son 12 ayın en az altısında satışı olan aynı seri kimliklerinde karşılaştırıldı. 2018 köprü paneli yalnız eğitim geçmişine girdi. 2024 ve 2025 bu deneyin veri okuma listesine ve seçim kurallarına girmedi. İncelenen yıllar Aşama 5’in önceki geliştirmesinde de kullanıldığı için burada “dış” ifadesi iç seçimden zamansal olarak ayrılmış geliştirme yılı anlamına gelir. Yeni bağımsız test kanıtı yoktur.

CatBoost’un eğitim ve doğrulama kaybı, her seri için bir önceki yıllık bloğun aylık ortalamasıyla normalize edilmiş hedefteki ağırlıklı MAE’dir. USD metrikleri gerçek nominal ciroyla ve hedefe üst sınır uygulamadan hesaplandı. Birleşik WAPE’de mutlak hatalar ve gerçek cirolar yıllar boyunca toplandı. RMSE seri-ay başına hesaplandı. Pozitif bias fazla tahmini gösterir. Eğitim hatası görülen örneklerdeki uyumu, doğrulama hatası bir sonraki sabit 12 aylık pencereyi ölçer. Bu iki dağılımın dönem ve kohort bileşimi farklı olabilir.

## Şirket · Sönümlü reel düzey

Şirkette ağaç sayısı yerine 24/36/60 aylık geçmiş ve 0/0,5/1 trend katsayısı incelendi. Mevcut yöntem 24 ay ve 0,5 katsayısı kullanır. Her başlangıçta o tarihte mevcut ALFRED CPI vintage’ı ve bilinebilir iş günü sayısı kullanıldı. Eğitim hatası, tahmin başlangıcında elde edilen mevsim şekli ve reel düzeyin eğitim aylarına geri yansıtılmasıyla ölçüldü. Bu değer ileriye dönük backtest hatası değildir.

- **0,5 → 1:** Eğitim WAPE’si %3,07’den %2,39’a düştü. Dış WAPE %5,06’dan %7,27’ye yükseldi. Her dış yılda hata arttı. Test edilen seçenekler içinde, geçmişe daha sıkı uyumun ileri tahmini bozduğuna en açık kanıt bu.
- **0,5 → 0:** 2022 WAPE’si %8,26’dan %6,69’a düştü. Birleşik dış WAPE %5,06’dan %5,62’ye çıktı. Tek bir yıldaki avantaj trendi tamamen kaldırmak için yeterli değil.
- **24 → 36/60 ay:** Dış WAPE yaklaşık %6,10 ve %6,09’a çıktı. İç yılın seçtiği ayarlar birleşikte %6,17 WAPE verdi. Mevcut yöntemin %5,06’sına göre daha zayıf kaldılar. **Öneri:** 24 ay ve 0,5 sönümü koru. Rejim değişimlerinde Seasonal Naive karşılaştırmasını görünür tut.

## İlçe · Takvimli CatBoost

100 ağaçta dış yılların ortalama normalize eğitim ve doğrulama MAE’si 0,1287 ve 0,1241 oldu. 160 ağaçta bu değerler 0,1241 ve 0,1234’e düştü. 2021’de eğitim kaybı düşerken doğrulama kaybı 0,00054 arttı. Diğer dış yıllarda iki kayıp birlikte düşebildi. Derinlik 6’da birleşik WAPE %9,72’den %9,56’ya indi. L2’yi 3’ten 12’ye çıkarmak %9,63 verdi. 36 ve 48 ay sırasıyla %10,25 ve %10,02 verdi. İç yılda seçilen sabit ayar %9,74, erken durdurma %9,76 verdi. Mevcut ayarın %9,72 WAPE’sine karşı tekrarlanan bir kazanım yok.

**Yorum ve öneri:** Bir yılda karmaşıklığın olumsuz etkisi görüldü. Mevcut ayarda sistematik aşırı uyum kanıtı zayıf. 60 aylık mevcut ayarı koru. Derinliği artırmanın yararı yeni bir ayrılmış dönemle doğrulanana kadar betimleyici kalsın.

## Ürün · Takvimli CatBoost

100 ağaçta ağırlıklı normalize eğitim/doğrulama MAE’si dış yıl ortalamasında **0,3487 / 0,3687** oldu. Doğrulama eksi eğitim farkı 2020’de +0,1264, 2021’de +0,0895, 2022’de +0,0125 ve 2023’te −0,0422 idi. Farkın yön değiştirmesi, tek bir pozitif farkın aşırı uyumu teşhis etmeye yetmediğini gösterir.

- 100’den 160 ağaca çıkınca ortalama eğitim MAE’si 0,3447’ye, doğrulama MAE’si 0,3676’ya indi. Dış USD WAPE 130 ağaçta %28,95, 160’ta %28,96 oldu. RMSE aynı aralıkta 17.280 USD’den 17.238 USD’ye indi. Bu, WAPE’de küçük bir plato işareti.
- Derinlik 2/4/6 için dış WAPE sırasıyla %29,46 / %29,03 / %28,82. L2’nin 0,5–12 aralığında WAPE farkı 0,09 puandan küçük. 36/48/60 ay sırasıyla %29,33 / %29,03 / %29,03 verdi. Bu üç eğri, mevcut ayarda keskin bir kapasite kaynaklı bozulma göstermedi.
- İç yıldan seçilen ayar dış WAPE’yi **%29,03 → %28,88**, erken durdurma **%29,03 → %28,98** değiştirdi. İlk dış yılda erken durdurmanın WAPE’si az da olsa arttı. Kazanımlar küçük ve zamanla değişiyor.

**Yorum ve öneri:** Eğitim-doğrulama farkı bazı yıllarda belirgin. Karmaşıklık artırıldığında dış hata sistematik olarak yükselmediği için farkın model kapasitesinden kaynaklandığı doğrulanmadı. Mevcut modeli koru. Cirosu yüksek SKU’larda RMSE ve bias’ı ayrıca izle.

## Mağaza · Satış temelli CatBoost

100 ağaçta dış yılların normalize eğitim/doğrulama MAE’si **0,3269 / 0,3174**; 160 ağaçta **0,3235 / 0,3165**. Birleşik WAPE 100, 130 ve 160 ağaçta sırasıyla %25,87, %25,82 ve %25,84 oldu. Derinlik 6, WAPE’yi %25,65’e indirdi. L2’nin üç ayarı arasındaki fark yaklaşık 0,02 puan. 36/48/60 ayda WAPE %26,30 / %26,04 / %25,87 olarak düştü. İç yılın seçtiği sabit ayar %25,79, erken durdurma %25,90 verdi.

**Yorum ve öneri:** Ölçülen aralıkta aşırı uyum işareti zayıf. Geçmişi kısaltmak ve iç yıla göre erken durdurma belirgin kazanç sağlamadı. Mevcut ayarı koru. Daha derin adayın küçük farkı yeni bağımsız kanıt olmadan model değişikliğini desteklemez.

## Erken durdurma ve öğrenme eğrilerinin sınırı

Erken durdurma CatBoost’ta 20 ağaç sabırla iç yılda uygulandı. İç yıldan dış doğrulamaya aktarılan ağaç sayıları sırasıyla ilçede **37, 82, 81**, üründe **95, 154, 160** ve mağazada **70, 73, 160** oldu. Ürün ve mağazada 160’a dayanan seçimler üst sınırla kesildi. İlçenin 2022 iç doğrulamasında kural 101 ağaç gördü ve 81’i seçti. Ayrı sabit tanı eğrisinde daha düşük kayıp sonradan, 157 ağaçta oluştu. 100 ağaçlık yönteme karşı erken durdurmanın birleşik dış WAPE etkisi ilçede **+0,04**, üründe **−0,06** ve mağazada **+0,04** puandı. Bu sonuçlar erken durdurmanın genelleme sorununu sistematik olarak giderdiğini göstermiyor.

36, 48 ve 60 aylık CatBoost pencereleri iki, üç ve dört tamamlanmış hedef bloğu verir. Dış yılların toplamında ürün modelinde sırasıyla 152.316, 215.412 ve 273.528 eğitim satırı vardı. Geçmiş uzadığında hem örnek sayısı hem tarihsel bileşim değişir. Bu yüzden sonuçlar saf örnek sayısı etkisi olarak yorumlanamaz. Geçmiş ve ağaç sayısı eğrileri ayrı gösterildi. [Eğriler](egri-ozeti.png)

## Yüksek cirolu SKU’larda normalizasyon

Her başlangıçta uygun SKU’ların en yüksek cirolu %10’u, önceki 12 ayın cirosuyla ve sabit eşitlik kuralıyla seçildi. Bu grup dış yıllarda gerçekleşen uygun ürün cirosunun birleşik %68,01’ini oluşturdu. Üç yöntemde özellikler, derinlik, ağaç sayısı, aynı parasal hedef üst sınırı ve puanlama kohortu sabit tutuldu.

- **Normalize hedef ve karekök ağırlık:** Üst grupta **%24,89 WAPE**, **53.512 USD RMSE**, **−%2,23 bias**. Diğer SKU’larda **%37,84 WAPE**.
- **USD hedef ve aynı ağırlık:** Üst grupta **%28,24 WAPE**, **69.794 USD RMSE**, **−%7,24 bias**. Diğer SKU’larda **%39,08 WAPE**.
- **USD hedef ve eşdeğer kayıp ağırlığı:** Üst grupta **%39,85 WAPE**, **105.041 USD RMSE**, **−%25,23 bias**. Diğer SKU’larda **%39,32 WAPE**.

Normalize hedef her üç dış yılda da yüksek ciro grubunun WAPE ve RMSE’sinde öndeydi. Eşdeğer ağırlık, aynı dolar tahmini için normalize MAE’nin göreli katkılarını korur. Dolar hedefiyle kurulan ağaçlar ve tahmin fonksiyonu yine farklı olabilir. Sonuç, normalize hedefi kaldırmanın önceki büyük SKU hatalarına çözüm olacağını desteklemiyor. Uzun ufukta büyük hata ve dönem yanlılığı ayrı izlenmeli.

## Güvenilirlik ve tekrar üretim

Üç CatBoost kapsamının 100 ağaçlı yeniden kurulumu, 2020 sabit başlangıcında özgün yordamla aynı tahminleri verdi. Şirketin 24 ay ve 0,5 katsayılı çıktısı dört başlangıçta özgün yordamla sayısal tolerans içinde eşleşti. Python 3.12.14, CatBoost 1.2.10, NumPy 2.5.5, pandas 3.1.1 ve Matplotlib 3.11.2 kullanıldı. İşlem yaklaşık 142 saniyede tamamlandı. Üç dış yıl ortak eğitim geçmişine sahiptir. Model ailesi önceki geliştirme çalışmasında seçilmiştir. Daha uzun ufukta, yeni dönemde veya daha yüksek kapasitede kesin bir aşırı uyum hükmü verilemez.

Çalışma kopyasında tekrar üretmek için bu dosyanın yanındaki `audit.py`, `protocol.json` ve `views.py` dosyalarını `artifacts/evaluations` altında yeni bir alt dizine kopyalayın. Aynı araştırma paketleriyle önce `python audit.py`, sonra `python views.py` çalıştırın. Araştırma girdileri göreli yollarla okunur. Tahmin modeli veya uygulama kodu yazılmadı. 120 korunan dosyanın ve önceki dal referanslarının bütünlüğü yeniden doğrulandı. [Bütünlük kaydı](protected-state.json) · [Deney betiği](audit.py) · [Grafik ve özet betiği](views.py)
