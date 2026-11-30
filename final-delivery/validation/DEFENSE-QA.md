# Jüri savunması

30 Kasım 2026. Sayısal kaynaklar aynı deneyin kapsam, başlangıç ve kohort sınırlarıyla anılır. Kod yolları depo köküne, rapor adları bu denetim klasörüne göredir.

## Bilimsel güvenilirlik ve veri

### 1. Projenizin hedefi nedir?

- **Kısa cevap** · Dört kapsamda izlenebilir aylık satış tahmini.
- **Teknik açıklama** · Kanonik satışları doğrulayıp kalıcılaştırıyoruz. Şirket, ülke, ürün ve müşteri için eğitim, tahmin ve kayıt okuma ayrı işlemler.
- **Kanıt** · Canlı UC-01–11 ve FR-01–18 matrisi.
- **Kod veya belge** · README.md · backend/app/forecast_jobs.py
- **Sınırlama** · Kapsam özgün eğitim prototipi ve yerel gösterim.

### 2. Modeliniz overfitting yapıyor mu?

- **Kısa cevap** · Kesin derecesi ölçülemedi.
- **Teknik açıklama** · Mağaza dört geliştirme yılında WAPE ve RMSE'yi düşürdü. Şirket ve ilçe performansı döneme daha duyarlı. Üründe ortalama ve uç hata farklı yönlere gitti.
- **Kanıt** · OVERFITTING-AND-GENERALIZATION-REPORT.md
- **Kod veya belge** · scientific-evidence.json · scripts/iowa_phase_five.py
- **Sınırlama** · Aynı model için arşivlenmiş eğitim içi hata ve öğrenme eğrisi eksik.

### 3. Overfitting riskini nasıl denetlediniz?

- **Kısa cevap** · Örtüşmeyen hedef yıllar ve sabit tahminler kullandık.
- **Teknik açıklama** · 2020–2023 ocak başlangıçlarında aynı seri-ayları referansla karşılaştırdık. Açılmış 2024 ve 2025 sonuçlarında ay/seri çıkarma duyarlılığı ve ortak kohortu inceledik.
- **Kanıt** · Dört geliştirme yılı ve iki tarihsel test kaydı.
- **Kod veya belge** · OVERFITTING-AND-GENERALIZATION-REPORT.md
- **Sınırlama** · Yılların eğitim geçmişi ortak · duyarlılık incelemesi yeni test oluşturmaz.

### 4. Veri sızıntısını nasıl kontrol ettiniz?

- **Kısa cevap** · Özellikleri ve serileri bilgi kesiminden önce dondurduk.
- **Teknik açıklama** · Gecikmeli özellikler ve kohortlar geçmiş satıştan hesaplandı. Hayali gelecek satırlarının değiştirilmesiyle geçmiş özelliklerinin ve kohort özetinin sabitliği sınandı.
- **Kanıt** · T04 ve sentetik sınır testleri.
- **Kod veya belge** · backend/app/backtest_features.py · backend/tests/test_backtest_extensions.py
- **Sınırlama** · Geçmiş portal sürümlerinin tam işlem-zamanı kaydı yok.

### 5. Neden rastgele eğitim-test bölmesi yok?

- **Kısa cevap** · Tahmin kronolojik bir bilgi problemidir.
- **Teknik açıklama** · Rastgele satır bölmesi gelecekteki satış sinyallerini öğrenmeye açabilir ve aynı serinin yakın dönemlerini karıştırır. Kesim tarihli bölme gerçek yürütüme benzer.
- **Kanıt** · Online Retail II kronolojik F09 protokolü.
- **Kod veya belge** · docs/contracts · backend/app/experiment_v2.py
- **Sınırlama** · Zaman pencerelerinin sayısı ve kapsadığı rejimler sınırlı.

### 6. WAPE neden kullanılıyor?

- **Kısa cevap** · Ciro ölçeğinde ağırlıklı hatayı gösterir.
- **Teknik açıklama** · Tüm seri-ay mutlak satış hatalarının toplamını, aynı hücrelerin gerçekleşen ciro toplamına böleriz. Büyük cirolu seriler toplama daha çok ağırlık verir.
- **Kanıt** · İki tarihsel dönem yeniden hesaplandı.
- **Kod veya belge** · backend/app/forecast_metrics.py · scientific-evidence.json
- **Sınırlama** · Ciro dağılımı değişince dönemler arası fark başka etkenleri de içerir.

### 7. Accuracy ile WAPE arasındaki fark ne?

- **Kısa cevap** · WAPE ciro hatası oranıdır.
- **Teknik açıklama** · Sınıflandırma accuracy doğru tahmin edilen sınıfların oranıdır. Sürekli tutar tahmininde mutlak sapma kullanılır, doğru sınıf kavramı yoktur.
- **Kanıt** · SDD metrik seçimi ve T05.
- **Kod veya belge** · backend/app/forecast_metrics.py
- **Sınırlama** · 1 − WAPE'yi sınıflandırma accuracy olarak sunmuyoruz.

### 8. WAPE %100'ü aşabilir mi?

- **Kısa cevap** · Evet.
- **Teknik açıklama** · Pay, mutlak hata toplamıdır. Tahminler gerçekleşenin yeterince üstündeyse bu toplam gerçek ciroyu geçebilir. Sıfır payda için yüzde tanımsızdır.
- **Kanıt** · test_forecast_metrics sıfır hedef davranışı.
- **Kod veya belge** · backend/app/forecast_metrics.py
- **Sınırlama** · Kohort ve payda her sunumda açıkça belirtilmeli.

### 9. MAE neyi ölçüyor?

- **Kısa cevap** · Ortalama mutlak satış sapmasını.
- **Teknik açıklama** · Her seri-ayda tahmin eksi gerçekleşenin mutlak değerini alıp gözlem sayısına böleriz. Para birimi korunur.
- **Kanıt** · WAPE ile aynı kohortta yıllık çiftler ve T05.
- **Kod veya belge** · backend/app/forecast_metrics.py
- **Sınırlama** · Çok yüksek az sayıda hata RMSE'ye göre daha az ağırlık taşır.

### 10. RMSE neden raporlanıyor?

- **Kısa cevap** · Büyük sapmalara duyarlı olduğu için.
- **Teknik açıklama** · Kare hataların ortalamasının karekökü para birimine döner. Büyük bir SKU-ay hatası sonuçta orantısız ağırlık alır.
- **Kanıt** · 2024 ve 2025 ürün hata ayrışması.
- **Kod veya belge** · PRODUCT-ERROR-ANALYSIS.md
- **Sınırlama** · Özel uç olayları ve ciro yoğunlaşmasını tek başına açıklamaz.

### 11. Bias işareti nasıl okunur?

- **Kısa cevap** · Pozitif bias net fazla tahmindir.
- **Teknik açıklama** · Tahmin eksi gerçek değer farklarını işaretle toplar ve gerçek toplamına böleriz. Fazla ve eksik hatalar birbirini dengeleyebilir.
- **Kanıt** · SKU 1799 ve 38008 örnekleri.
- **Kod veya belge** · PRODUCT-ERROR-ANALYSIS.md · backend/app/forecast_metrics.py
- **Sınırlama** · Sıfıra yakın bias düşük mutlak hata garantisi vermez.

### 12. XGBoost neden incelendi?

- **Kısa cevap** · Geçmiş ve takvim özellikleriyle güçlü bir doğrusal olmayan aday olduğu için.
- **Teknik açıklama** · F09'da lag, rolling ve eğitimde kurulan kod sözlüğü ile adaylar aynı doğrulama kesitinde karşılaştırıldı. Baseline seçimi daha sonra korunarak kilitli testte kullanıldı.
- **Kanıt** · F09 aday seçimi ve UC-11 ekranı.
- **Kod veya belge** · backend/app/f09-selection.json · backend/app/pooled_experiment.py
- **Sınırlama** · Web eğitim menüsü XGBoost doğrulamasını çalıştırır. Bağımsız F09 test kanıtı ve demo seçimi kendi kayıtlarıyla korunur.

### 13. CatBoost neden incelendi?

- **Kısa cevap** · Iowa'da çok sayıda seri arasında öğrenmeyi paylaşmak için.
- **Teknik açıklama** · Önceki blok ölçeğine göre göreli hedefle havuzlanır. Ürün ve ilçede takvim, mağazada satış temelli ayar kullanılır. Kütüphane makalesindeki tüm yöntemler bu deneyde kullanılmadı.
- **Kanıt** · Aşama 5 model seçimi ve ürün hata kaydı.
- **Kod veya belge** · scripts/iowa_phase_five_models.py · iowa_phase_five.py
- **Sınırlama** · CatBoost bir başına kronolojik sızıntıya karşı güvence vermez.

### 14. Seasonal Naive bazen neden önde?

- **Kısa cevap** · Güçlü tekrar örüntülerinde basit referans iyi çalışır.
- **Teknik açıklama** · Geçen yılın aynı ayı yüksek sinyal taşıyorsa trend ve ortak ölçek varsayımları ek hata getirebilir. Şirket 2025 ve ilçe 2024 örnekleri bunu gösteriyor.
- **Kanıt** · 2024 ve 2025 eş kohort karşılaştırmaları.
- **Kod veya belge** · FINAL-SCIENTIFIC-VALIDATION.md
- **Sınırlama** · Dönemsel farkın tek bir nedene bağlanması mümkün değil.

### 15. WAPE düşerken RMSE neden yükseldi?

- **Kısa cevap** · Yaygın küçük kazanımlar, az sayıda çok büyük hatayla birlikte görüldü.
- **Teknik açıklama** · 2025 üründe toplam mutlak hata 11,40 milyon USD azaldı. Yüksek hacimli birkaç SKU-ayda kare hata artışı ağır bastı ve RMSE 12.330,53'ten 13.097,29 USD'ye çıktı.
- **Kanıt** · Tam özgün kohort ve üç SKU'nun SSE katkısı.
- **Kod veya belge** · PRODUCT-ERROR-ANALYSIS.md
- **Sınırlama** · Bu sonuç nedensel bir model mekanizmasını tek başına doğrulamaz.

### 16. Üç SKU'da büyük hatalar neden oluştu?

- **Kısa cevap** · Üçünde de bazı ayların yüksek cirosu eksik tahmin edildi.
- **Teknik açıklama** · 38178'de düşüş gerçekte tahminden daha sınırlı kaldı. 1799'da fiyat/şişe hareketleri net ciroyu dengeledi. 38008'de sabit birim değerle hacim arttı.
- **Kanıt** · Aynı ay geçen yıl cirosu, şişe sayısı ve birim değer.
- **Kod veya belge** · scientific-evidence.json · PRODUCT-ERROR-ANALYSIS.md
- **Sınırlama** · Kampanya, stok ve dağıtım verisi mekanizma için doğrulanmadı.

### 17. Bu SKU'ları dışlamak doğru olur mu?

- **Kısa cevap** · Resmî skorlar özgün kohortu korur.
- **Teknik açıklama** · Ürünler kapsamın bir parçası ve yüksek ekonomik öneme sahip. Dışlama, gözlenen hatayı açıklayan geriye dönük tanı sağlar fakat karar kuralı olarak skorları değiştirir.
- **Kanıt** · Tam kohortla WAPE/RMSE yeniden hesaplandı.
- **Kod veya belge** · tools/science_evidence.py · PRODUCT-ERROR-ANALYSIS.md
- **Sınırlama** · SKU özelinde geri dönüş kararı bu denetimde uygulanmadı.

### 18. Neden bütün ürün ve müşteriler tahmin edilmiyor?

- **Kısa cevap** · Serinin kimliği ve yeterli geçmişi gerekir.
- **Teknik açıklama** · Iowa kohortu başlangıçtan önceki 12 ayda en az altı pozitif ay arar. Eksik ve yeni kimlikler kendi serisiyle güvenilir mevsimsel karşılaştırma sağlayamaz.
- **Kanıt** · Aşama 5 kohort kuralı ve 2025 kapsama.
- **Kod veya belge** · backend/app/iowa_models.py · docs/contracts/iowa-phase-five-v1.json
- **Sınırlama** · Kapsam dışı satışlar olabileceğinden ciro kapsaması raporlanır.

### 19. Yeni ürünler ve mağazalar nasıl ele alınıyor?

- **Kısa cevap** · İsimli tahmin için yeterli geçmiş beklenir.
- **Teknik açıklama** · Araştırma yeni portföy bakiyesini ayrı toplam olarak inceledi. Gelecekte açılacak tekil mağaza kimliğini bilirmiş gibi tahmin üretilmedi.
- **Kanıt** · 2023 portföy girişi deneyi ve uygunluk testi.
- **Kod veya belge** · docs/evidence/iowa-phase-five.md · backend/app/monthly_sales.py
- **Sınırlama** · Soğuk başlangıç modeli üretim özelliği değil.

### 20. Neden Iowa verisi kullanıldı?

- **Kısa cevap** · Uzun vadeli genelleme ve ölçek araştırması için.
- **Teknik açıklama** · Iowa'nın yıllık işlem arşivleri 60 aylık geçmişe ve tekrarlanan ileri dönem testlerine imkân verir. Opt-in profil ilçe, USD ve lisanslı mağaza kullanır.
- **Kanıt** · Manifest ve aşama 5 protokolü.
- **Kod veya belge** · final-delivery/DATASET-MANIFEST.md · backend/app/iowa_api.py
- **Sınırlama** · Class E toptan kanalı farklı satış dinamiğine sahip.

### 21. Online Retail II ile Iowa farkı ne?

- **Kısa cevap** · İş modeli, coğrafya, para birimi ve geçmiş uzunluğu değişiyor.
- **Teknik açıklama** · UCI, GBP ile internet perakendesi ve ülke/ürün/müşteri. Iowa, USD ve ilçe/ürün/mağaza toptan satışıdır. Ciro ve model kayıtları profil sınırındadır.
- **Kanıt** · İki ayrı profil ve veri sözleşmesi.
- **Kod veya belge** · docs/contracts/data-v1.md · docs/contracts/iowa-api-v1.md
- **Sınırlama** · Tek birleşik doğruluk veya kur dönüştürmeli karşılaştırma yapılmadı.

### 22. 2025 yılının tamamı neden yok?

- **Kısa cevap** · Eylül–Aralık işlem kimlikleri güvenilir değildi.
- **Teknik açıklama** · Arşivdeki tekrarlı CSV üyesi belgelenmiş kuralla ayrıldı. Eylül–Aralıkta 35.988 çelişkili fatura kimliği bulundu. İlk sekiz ay ayrı doğrulandı.
- **Kanıt** · 1.627.818 satır, ayrı yapısal makbuz ve mühür.
- **Kod veya belge** · docs/evidence/iowa-2025-jan-aug.md
- **Sınırlama** · Sekiz ayı 12 aylık performans olarak yorumlayamayız.

### 23. Başka sektörlere genellenebilir mi?

- **Kısa cevap** · Mimari uyarlanabilir, hata oranları yeniden ölçülür.
- **Teknik açıklama** · Profil, para birimi ve hedef tanımı ayrı soy bilgisiyle saklanır. Talep rejimi ve müşteri yapıları değiştiği için çapraz sektör aktarımında ayrı deney gerekir.
- **Kanıt** · UCI ve Iowa farklı protokollerle doğrulandı.
- **Kod veya belge** · final-delivery/SDD-DRAFT.md · dataset_profile
- **Sınırlama** · Birden çok sektör için bağımsız doğrulama yapılmadı.

### 24. Tahmin aralıkları nasıl üretildi?

- **Kısa cevap** · Geçmiş geliştirme hatalarından ölçeklenen ampirik aralıklar.
- **Teknik açıklama** · Araştırma geliştirme artıklarını tahmin ölçeğine böldü ve %80/%95 katsayılarını ufuk gruplarıyla dondurdu. 2025 alt penceresinde katsayılar devralındı.
- **Kanıt** · 2024 ve 2025 tarihsel aralık kayıtları.
- **Kod veya belge** · scripts/iowa_phase_five_jan_aug.py · backend/app/iowa_models.py
- **Sınırlama** · Aralıklar koşullu garanti vermez · küçük örnek ve bağımlılık etkisi var.

### 25. Ekonomik değişkenler gerçekten yararlı mı?

- **Kısa cevap** · Katkı yönteme ve döneme göre değişti.
- **Teknik açıklama** · Takvim düzenli sinyal verdi. Şirket reel düzey yöntemi as-of CPI kullanır. Diğer makro faktörlerin tüm kapsamlarda faydası tutarlı gözlenmedi.
- **Kanıt** · Yedi geliştirme başlangıcının kontrollü deneyleri.
- **Kod veya belge** · docs/evidence/iowa-phase-five.md · iowa_models.py
- **Sınırlama** · İlişki gözlemi nedensel etki kanıtı vermez.

### 26. Haricî veri yayın tarihi nasıl uygulanıyor?

- **Kısa cevap** · Başlangıçtan önceki eski sürüm seçiliyor.
- **Teknik açıklama** · ALFRED sürüm tarihi ve son gözlem sınırı denetlenir. Uygulama kayıtlarında yayın/revizyon zamanı kesimi vardır. Gelecek CPI gerçekleşmeleri kullanılmaz.
- **Kanıt** · Gelecek snapshot reddi ve geçerli geçmiş CPI testi.
- **Kod veya belge** · backend/tests/test_iowa_extension.py · scripts/iowa_phase_five.py
- **Sınırlama** · Elle verilen kaynağın yayın zamanı beyanının bağımsızca doğrulanması gerekir.

## Uygulama, ölçüm ve teslim

### 27. Sabit başlangıç ile kayan başlangıç farkı ne?

- **Kısa cevap** · Bilgi setinin ne zaman güncellendiği değişir.
- **Teknik açıklama** · Sabit başlangıç tek tarihten tüm ufku üretir. Kayan başlangıç, yeni tarihte o tarihe kadar gelen geçmişi kullanabilir. 2025 sonuçları tek sabit başlangıca aittir.
- **Kanıt** · Ufuk, plan ve kabul kayıtları.
- **Kod veya belge** · backend/app/experiment_v2.py · scripts/iowa_phase_five_jan_aug.py
- **Sınırlama** · Farklı çalışma biçimlerinin skorları etiketlenerek sunulmalı.

### 28. Aday yöntem hangi kuralla seçildi?

- **Kısa cevap** · Geliştirmede MAE ve RMSE kapısı vardı.
- **Teknik açıklama** · Birleşik MAE'nin referansa göre en az %5 azaldığı ve RMSE'nin yükselmediği adaylardan en düşük MAE seçildi. Test sonuçları yeniden seçimde kullanılmadı.
- **Kanıt** · Aşama 5 geliştirme özeti ve mühür.
- **Kod veya belge** · scripts/iowa_phase_five.py select · docs/contracts/iowa-phase-five-v1.json
- **Sınırlama** · Birleştirilmiş skor tek tek yıllarda üstünlük garantisi vermez.

### 29. Eğitim ile doğrulama hatası neden yan yana yok?

- **Kısa cevap** · Aynı koşu için eğitim hatası arşivi yetersiz.
- **Teknik açıklama** · Geliştirme dosyaları zamansal hedef pencerelerinin sonuçlarını saklıyor. Nihai CatBoost eğitim içi tahminleri ve öğrenme eğrisi bulunmadı. Bu nedenle fark yeniden türetilmedi.
- **Kanıt** · Mevcut skor dosyası ve kod okuması.
- **Kod veya belge** · OVERFITTING-AND-GENERALIZATION-REPORT.md
- **Sınırlama** · Hata farkını üretmek için gerekli eğitim kayıtları eksik.

### 30. Kohort neden başlangıçta sabitleniyor?

- **Kısa cevap** · Gelecekte aktif kalacak serileri seçme yanlılığını önler.
- **Teknik açıklama** · Seriler geçmiş aktivite kurallarına göre belirlenir. Sonraki dönemde sıfır satış gerçekleşebilir ve bu gözlemler değerlendirmede kalır.
- **Kanıt** · Kohort özeti değişmezlik testi.
- **Kod veya belge** · backend/app/backtest_cohort.py · backend/app/iowa_models.py
- **Sınırlama** · Kapsama gelecekteki tüm yeni kimlikleri içermez.

### 31. Ciro kapsaması nasıl yorumlanır?

- **Kısa cevap** · Değerlendirilen kohortun toplam gerçekleşen ciro içindeki payı.
- **Teknik açıklama** · 2025'te ürün %93,35, mağaza %97,15. İyi WAPE, ölçülmeyen serileri tahmin ettiğimiz iddiasını desteklemez.
- **Kanıt** · Sekiz ay kohort kapsamı.
- **Kod veya belge** · docs/evidence/iowa-2025-jan-aug.md
- **Sınırlama** · Bir ürün ve bir mağaza iki farklı kapsamdır, oranlar toplanmaz.

### 32. Mühür hangi güvenceyi sağlar?

- **Kısa cevap** · Kayıtlı içeriğin sonraki bit değişikliklerini yakalar.
- **Teknik açıklama** · Tahmin dosyası, sözleşme, kaynak ve seçim kanıtının SHA-256'sı açılış kaydıyla ilişkilendirilir. Denetim mevcut işaretleri yeniden doğruladı.
- **Kanıt** · Sekiz WAPE eşleşmesi ve başlangıç/bitiş özetleri.
- **Kod veya belge** · tools/integrity.py · tools/science_evidence.py
- **Sınırlama** · Yerel zaman kaydı bağımsız zaman damgası otoritesi değildir.

### 33. 2018 ve özgün 2024 sonuçları nasıl kullanılıyor?

- **Kısa cevap** · Ayrı protokollerle tarihsel bağlam sağlıyor.
- **Teknik açıklama** · Özgün 2018 ve 2024 farklı kohort sözleşmelerini taşıyor. Aşama 5 2024 ayrı bir seçime ve mühüre dayanır. WAPE'leri bu etiketlerle raporlanır.
- **Kanıt** · Özgün test raporları ve Aşama 5 raporu.
- **Kod veya belge** · docs/evidence/iowa-long-history.md · FINAL-SCIENTIFIC-VALIDATION.md
- **Sınırlama** · Ciro, kohort ve yöntem birlikte değiştiğinde ham fark tek başına model kazanımı değildir.

### 34. Sistem milyonlarca satırı nasıl işliyor?

- **Kısa cevap** · Iowa aktarımı geçici dosya, parçalı okuma ve PostgreSQL COPY kullanır.
- **Teknik açıklama** · Gövde sınırı ve SHA denetlenir. CSV satırları geçici SQL tablosuna akıtılır. Tekilleştirme ve aylık toplulaştırma veritabanında yapılır, birlikte yayımlanır.
- **Kanıt** · 2.587.992 pozitif işlemli 2024 ve güncel çok yıllı prova.
- **Kod veya belge** · backend/app/iowa_import.py · FINAL-PERFORMANCE-REPORT.md
- **Sınırlama** · Ham arşiv kapasitesi 700 MiB giriş, 4 GiB açılım ve 16 milyon satır sınırıyla bağlı.

### 35. PostgreSQL neden kullanılıyor?

- **Kısa cevap** · Atomik kayıt ve ilişkisel bütünlük için.
- **Teknik açıklama** · Veri, model, tahmin noktası ve köken arasında yabancı anahtar ve benzersizlik kontrolleri var. Uygun indeksler kayıtlı tahmin ve aylık okumalara yardım ediyor.
- **Kanıt** · 001–006 göçü ve hata rollback testi.
- **Kod veya belge** · backend/app/migrations · backend/tests/test_migrations.py
- **Sınırlama** · Performans bildirimi yerel donanım ve yük kapsamıyla sınırlı.

### 36. Worker neden API'den ayrı?

- **Kısa cevap** · Uzun hesaplar REST isteğini bekletmesin diye.
- **Teknik açıklama** · API kuyruğa Pending yazar. Worker biri için işi alır, artifact ve sonuç üretir. Arayüz durumu sorgular ve terminal durumunda durur.
- **Kanıt** · T07, Chrome polling ve canlı eğitim.
- **Kod veya belge** · backend/app/worker.py · backend/app/run_queue.py
- **Sınırlama** · Bu iş kuyruğu yerel ölçek için sınandı, dağıtık yüksek trafik yok.

### 37. İki worker aynı işi alırsa ne olur?

- **Kısa cevap** · Kuyruk kilidi veya lease yayın sahipliğini sınırlar.
- **Teknik açıklama** · Çekirdek işlerde lease ve sahiplik kontrolü, Iowa'da advisory lock kullanılır. İşlem kesilirken atomiklik ve yeni deneme sınanır.
- **Kanıt** · İki worker ve Processing kurtarma testleri.
- **Kod veya belge** · backend/app/run_queue.py · backend/tests/test_iowa_extension.py
- **Sınırlama** · Kesinti simülasyonu gerçek üretim arıza oranını ölçmez.

### 38. Kısmi veri aktarımında ne olur?

- **Kısa cevap** · Başarılı aktarım atomiktir.
- **Teknik açıklama** · Geçersiz giriş kayıtları sonuç tablosuna yayımlanmaz. Canonical profilde yükleme girişimi tanısı kalır, tekrar güvenli şekilde ilişkilendirilir.
- **Kanıt** · Kötü tarih, hata rollback ve idempotency testleri.
- **Kod veya belge** · backend/app/dataset_import.py · backend/app/iowa_import.py
- **Sınırlama** · İstemci, doğrulama hatasını düzelterek yeniden yüklemeli.

### 39. Arşiv ve CSV güvenliği nasıl sağlanıyor?

- **Kısa cevap** · Giriş ve açılım bütçeleri ile biçim kontrolleri var.
- **Teknik açıklama** · Iowa ZIP disk dizinine açılmaz. Kök üye adları ve içerik kontrol edilir. Bozuk okuma 422 ile sonuçlanır ve staging geri alınır.
- **Kanıt** · Geçersiz biçim ve sentetik okuma arızası regresyonu.
- **Kod veya belge** · backend/app/iowa_import.py · backend/tests/test_iowa_extension.py
- **Sınırlama** · Haricî üretim trafiği ve eşzamanlı yük kapsamı yok.

### 40. Veritabanı kesilirse istemci ne görür?

- **Kısa cevap** · Hazır olma ve depolama hataları kontrollü 503 döner.
- **Teknik açıklama** · Canlılık API sürecini, readiness depoya erişimi ölçer. Bağlantı hatasında iç ayrıntılar JSON yanıtına geçirilmez.
- **Kanıt** · Iowa okuma/yükleme 503 regresyonu ve T07.
- **Kod veya belge** · backend/app/main.py · backend/app/iowa_api.py
- **Sınırlama** · Uygulamaya ait özel erişim kontrolü ortak ağ kullanımı için hazır değil.

### 41. Model dosyasının bozulduğu nasıl anlaşılır?

- **Kısa cevap** · Kayıtlı digest okunurken tekrar doğrulanır.
- **Teknik açıklama** · Özgün model artifact yolu ve SHA ile bağlanır. Iowa'nın JSON tahmin çıktısı kayıtlı hash ile doğrulanır. Hata durumunda sonuç yayımlanmaz.
- **Kanıt** · Aritmetik model roundtrip ve bozulma testleri.
- **Kod veya belge** · backend/app/forecast_jobs.py · backend/app/iowa_service.py
- **Sınırlama** · Iowa'nın eğitilmiş bağımsız CBM ağırlık dosyası dışa aktarımı kapsam dışı.

### 42. Restart sonrası tahmin nasıl korunuyor?

- **Kısa cevap** · Saklı noktalar veritabanı ve provenance içinde kalır.
- **Teknik açıklama** · İki profilde tamamlanan kayıtlar API'den okunur. API/worker ve PostgreSQL baştan başlatılarak aynı kimlik ve içerik tekrar okunur.
- **Kanıt** · FINAL-TEST-REPORT.md yeniden başlatma kaydı.
- **Kod veya belge** · backend/app/forecast_jobs.py · iowa_service.py
- **Sınırlama** · Yeniden başlatma testi tam felaket kurtarma tatbikatı değildir.

### 43. Para birimi yanlış gösterilebilir mi?

- **Kısa cevap** · Profil ve kaydın para birimi kullanılır.
- **Teknik açıklama** · Online Retail II için GBP ve ülke, Iowa için USD ve ilçe belirlenir. Ayrı kayıt tabloları ve UI menüleri sonucu profille bağlar.
- **Kanıt** · Özellik kapalı/açık profiller testi ve canlı ekran.
- **Kod veya belge** · backend/app/iowa_api.py · frontend/src/routes/Iowa.tsx
- **Sınırlama** · Kur dönüşümü veya para birimleri birleştirilmez.

### 44. Tahmin ve senaryo aynı şey mi?

- **Kısa cevap** · Senaryo varsayım altında koşullu sonuç üretir.
- **Teknik açıklama** · Gerçek temel tahmin kimliği korunur. Talep, fiyat ve bölge değişim varsayımı ayrı senaryo satırı olarak saklanır. Tarihsel gerçekleşmelerden olasılık türetilmez.
- **Kanıt** · Canlı Iowa senaryosu ve baz tahmin değişmezliği.
- **Kod veya belge** · backend/app/iowa_service.py · frontend/src/routes/Iowa.tsx
- **Sınırlama** · Kriz gerçekleşme ihtimali veya nedensel etki ölçülmüyor.

### 45. Tahmin CSV'si nerede var?

- **Kısa cevap** · İsteğe bağlı Iowa ekranında doğrulandı.
- **Teknik açıklama** · Görüntülenen tahmin tarih, nokta ve varsa aralıklarla CSV olarak indirilir. Çekirdek Online Retail II kayıtlarına JSON ve arayüzden erişilir.
- **Kanıt** · Playwright Iowa indirme doğrulaması.
- **Kod veya belge** · frontend/src/routes/Iowa.tsx · docs/contracts/api-v1.md
- **Sınırlama** · Kapsamlar arası ortak CSV uzantısı mevcut değil.

### 46. RAD, SDD ve UML uyumu nasıl ölçüldü?

- **Kısa cevap** · Her gereksinim kaynak, kod, API, tablo ve testle eşlendi.
- **Teknik açıklama** · RAD'ın FR/NFR ve kullanım vakaları, SDD Tablo 14 ile UML bileşen ve sınıf ilişkilerine bağlandı. Kapsam dışı uzantılar ayrı maddeler.
- **Kanıt** · REQUIREMENTS-TRACEABILITY-MATRIX.md
- **Kod veya belge** · docs/delivery/rapor.pdf · backend/app · frontend/src
- **Sınırlama** · FR-07 ve NFR-07 Windows'ta doğrulandı. Compose ve Linux çalışma testi açık.

### 47. XGBoost karşılaştırması neden demo tahminini değiştirmiyor?

- **Kısa cevap** · F09 kurallarıyla baseline korundu.
- **Teknik açıklama** · Önceki menü F09 seçim sonucu nedeniyle eğitimi de kapatmıştı. Şimdi aday uygun kohortta eğitilip doğrulamada karşılaştırılıyor. En az %5 MAE kazanımı ve artmayan RMSE şartı geçerli. Bağımsız test kanıtı adayın demo tahmininde kullanılması için gerekir.
- **Kanıt** · Özgün F09 değerlendirmesi, üç kapsamda worker testi ve Chrome UC-04.
- **Kod veya belge** · backend/app/f09-selection.json · frontend/src/routes/CompanyPages.tsx
- **Sınırlama** · Web çalışması doğrulama dönemiyle sınırlıdır. Yeni bağımsız test açılmaz.

### 48. Temiz Docker ve Linux testleri neden ayrı?

- **Kısa cevap** · Native çalışma container doğrulamasını karşılamaz.
- **Teknik açıklama** · Windows'ta izole PostgreSQL, API, worker ve tarayıcı çalıştırıldı. Bu makinede Docker motoru ve WSL kurulumu bulunmadı. Compose tanımları statik incelendi.
- **Kanıt** · Kurulum ve test kanıtı.
- **Kod veya belge** · compose.yaml · compose.iowa.yaml · FINAL-TEST-REPORT.md
- **Sınırlama** · Docker/Linux çalıştırması BLOCKED durumunda.

### 49. Mevcut modelleri yeniden eğittiniz mi?

- **Kısa cevap** · Korunan araştırma modelleri yeniden eğitilmedi.
- **Teknik açıklama** · Yalnız küçük sentetik fixture'larla otomatik testlerde eğitim işlevi çalıştı. Korunan gerçek tahmin dosyalarının öncesi/sonrası digest'i eşleştirildi.
- **Kanıt** · Bütünlük ve kaynak eşleştirme raporu.
- **Kod veya belge** · tools/integrity.py · FINAL-SCIENTIFIC-VALIDATION.md
- **Sınırlama** · Sentetik adapter eşdeğerliği, gerçek yeni dönem başarısı ölçmez.

### 50. Testler başarısız olursa nasıl raporlandı?

- **Kısa cevap** · Başarısız koşu ile düzeltilmiş koşu ayrı kanıttır.
- **Teknik açıklama** · Native ilk yeniden başlatma kontrolü yanlış psql kullanıcı varsayımıyla kesildi. Koşucu ayarı düzeltildi. Sıkıştırma hata yolu için ayrıca regresyon eklendi.
- **Kanıt** · Başlangıç ve final koşu kayıtları.
- **Kod veya belge** · FINAL-TEST-REPORT.md · backend/tests/test_iowa_extension.py
- **Sınırlama** · Ortam düzeltmesi eski veri ve model dosyalarını değiştirmez.

### 51. Yüksek cirolu SKU'lara hangi iyileştirmeleri önerirsiniz?

- **Kısa cevap** · Ayrı kuyruk-risk ölçütü ve önceden belirlenmiş geliştirme kuralı.
- **Teknik açıklama** · Üst ciro segmenti için RMSE, en kötü ay ve genişlik izlenebilir. Hibrit, ağırlıklı kayıp ve fallback yalnız yeni geliştirme tasarımında aday olarak ele alınabilir.
- **Kanıt** · Üç SKU ve iki dönemde tekrarlayan hata.
- **Kod veya belge** · PRODUCT-ERROR-ANALYSIS.md
- **Sınırlama** · Görülmüş test kimliklerine bakarak anında kural seçmek iyimserlik üretir.

### 52. Projeye bugün ne ölçüde teslim edilebilir diyorsunuz?

- **Kısa cevap** · Windows demo ve ekip inceleme kanıtı mevcut.
- **Teknik açıklama** · Yerel akış, Git bütünlüğü ve bilimsel sınırlar raporlandı. Temiz container/Linux, rol ayrımı ve akademik yorum maddeleri onay kapısında tutuldu.
- **Kanıt** · FINAL-DELIVERY-CHECKLIST.md
- **Kod veya belge** · FINAL-PROJECT-STATUS.md
- **Sınırlama** · Kurum ve danışmanın kabul kararı ekip incelemesinden sonra.
