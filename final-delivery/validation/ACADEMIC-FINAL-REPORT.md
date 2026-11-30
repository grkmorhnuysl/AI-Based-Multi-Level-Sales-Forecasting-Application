# AI-Based Multi-Level Sales Forecasting Application

Işık Üniversitesi · Bilgisayar Mühendisliği Bitirme Projesi · Final akademik rapor

30 Kasım 2026 · Ekip ve danışman incelemesi için · Teknik temel 912e37c

## 1. Abstract

This project implements a reproducible monthly sales forecasting workflow for company, country, product and customer levels. The approved Online Retail II application keeps model selection, forecast creation and PostgreSQL persistence traceable. An optional Iowa Liquor Sales profile extends the architecture to USD, counties and retail stores. This final quality review verifies frozen results, training and forecast provenance, error concentration, native deployment and persistence. The Iowa customer model shows the most stable improvement over Seasonal Naive across the evaluated development years and historical test periods. Product WAPE improves while a small group of high-revenue products increases RMSE. The 2025 historical evaluation covers January to August due to transaction identifier conflicts in the final four months. Technical readiness is established for the isolated Windows demonstration. Container execution, least-privilege deployment and academic scope decisions remain explicit acceptance items.

Keywords: sales forecasting, time series, Seasonal Naive, CatBoost, XGBoost, reproducibility, data leakage.

## 2. Introduction

Satış planlaması, şirketin toplam cirosundan SKU ve müşteri düzeyindeki tarihçeye kadar farklı özetlerin birlikte incelenmesini gerektirir. Aynı veri kümesi üzerinde üretilen tahminlerde kaynak, tarih, model ve seri kimliğinin kaydı, bir tahmini tekrar bulmayı ve davranışını açıklamayı sağlar. Bitirme projesinin çekirdeği dosya aktarımından kayıtlı tahmine kadar bu teknik izlenebilirliği sağlar.

Bu rapor özgün gereksinimleri, kullanılan veri kümelerini, deney kararlarını ve son doğrulamayı bir araya getirir. Dört sayfalık teknik yönetici özeti ve önceki 60 sayfalık araştırma kanıtı kendi sürümlerinde korunmuştur. Rapor, yerelde bulunan RAD v1.1, SDD v1.1 ve mevcut teslim paketindeki biçimden yararlanır. Ayrı akademik final raporu şablonu doğrulanamadı.

## 3. Problem Definition

Amaç, tamamlanmış aylık tarihçeyle belirli bir tahmin başlangıcından sonraki satış cirosunu kestirmektir. Şirket toplamının yüksek hacmi ve tek seri olması ile ürün ya da müşterilerde sıfır aylar, az gözlem ve portföy dönüşümü farklı hata davranışı üretir. Model performansı, aynı tarih ve aynı karar anında bilinen seri kimlikleriyle karşılaştırılır.

Kullanıcı yükleme sırasında biçim ve satır hatalarını görebilmeli, kabul edilmiş geçmişi filtreleyebilmeli, eğitim ve tahmini arka planda izleyebilmeli ve önceden üretilen sonuçları kendi kalıcı kimliğiyle açabilmelidir. Online Retail II için miktar geçmişte sorgulanabilir. Çekirdek teslimin doğrulanmış model hedefi pozitif brüt cirodur.

## 4. Project Objectives

Özgün RAD hedefleri, doğrulanabilir CSV alımı, boyutlu satış geçmişi, kronolojik eğitim, basit ve ileri yöntemlerin değerlendirilmesi, dört kapsamlı tahmin, kayıtlı model/tahmin kökeni ve web görünümüdür. Değerlendirme MAE ve RMSE ile birlikte işletme ölçeğine uyarlanabilir WAPE ve bias kullanır.

Iowa verisi, CatBoost, dış veri sürümü, ampirik tahmin aralığı ve koşullu senaryo ayrı, isteğe bağlı uzantıdır. Başarı ölçütü, özgün kapsamı koruyup uzantıların kanıtını kendi deney koşullarında sunmaktır. Ayar araması veya model optimizasyonu bu nihai kalite denetiminin hedefi değildir.

## 5. Literature Review

Hyndman ve Athanasopoulos zaman serisi tahmininde basit referansları ve hareketli tarih kesimlerinden yapılan değerlendirmeyi açıklıyor [1]. Bu projede son gözlem ve geçen yılın aynı ayı, daha karmaşık adayın ek katkısını ölçmek için kullanıldı. Rastgele satır bölmesine göre kronolojik değerlendirme tahmin anında mevcut bilgi setine daha yakındır.

Chen ve Guestrin ağaç artımlı topluluğu XGBoost için ölçeklenebilir bir uygulama sunmuştur [2]. Prokhorenkova ve arkadaşları CatBoost'ta sıralı güçlendirme ve kategorik özellik stratejilerini tanımlamıştır [3]. Uygulamadaki sayısal Iowa özelliklerinin tasarımı ayrıca zamansal kesim denetimine tabi tutulur. Kütüphane seçimi kendi başına sızıntı denetimi yerine geçmez.

Xu ve Xie zaman serisinde aralık kapsamasının model ve bağımlılık varsayımlarıyla ilişkisini inceler [4]. Bu çalışmada kullanılan yöntem geliştirme hatalarından türetilmiş ampirik banttır. Literatürdeki EnbPI prosedürü uygulanmadı.

## 6. Requirements Analysis

RAD v1.1'in FR-01–20 ve NFR-01–12 maddeleri, SDD v1.1 Tablo 10 ve Tablo 14 ile eşleştirildi. Gereksinim matrisi her satır için RAD, SDD, UML, kaynak kod, API, PostgreSQL ve test kanıtı içerir. UI alt sistemi, geçmiş görünümü ile servise bağlanan React istemcisini kapsar. Model yaşam döngüsü, uzun hesaplamayı kuyruk üzerinden yürütür.

FR-07'nin baseline web eğitimi ve F09 ileri model deney kanıtı var. Özgün eğitim ekranında XGBoost adayı doğrulama kararı gereği kapalı kaldığı için bu kapsam yoruma açık ve matris kısmi işaretli. NFR-07'de yerel erişim kısıtları uygulanıyor. Ayrı, asgari yetkili PostgreSQL runtime rolü doğrulanmadı. FR-19 ve FR-20 özgün RAD'da Could maddeleridir. [İzlenebilirlik matrisi](REQUIREMENTS-TRACEABILITY-MATRIX.md)

## 7. Dataset Description

UCI Online Retail II [5], Birleşik Krallık merkezli çevrim içi perakende işlemlerini GBP ile sunar. İki çalışma sayfasındaki 1.067.371 ham satırın 1.041.670'i pozitif satış politikasıyla canonical biçimde kaldı. Aralık 2009–Kasım 2011, 24 tam ayı kapsar. Aralık 2011 kısmi aydır. Ülke, SKU ve anonimleştirilmiş müşteri kimliğiyle farklı çözünürlükler kurulur.

Iowa Data Hub [6], Class E likör lisansı sahiplerinin toptan alım işlemlerini USD ve ilçe FIPS kodlarıyla sunar. Araştırma yıllık arşivleri dosya ve satır düzeyinde denetledi. Ocak–Ağustos 2025'te ayrı onaylı arşiv 1.627.818 ham satır içerir. Arşivden 1.656 pozitif olmayan satır hedef dışında kaldı. Eylül–Aralık 2025 çelişkili kimlikleri nedeniyle değerlendirme dışında ve karantinadadır.

Kaynak adresi, atıf, tarihler, kayıt sayısı ve SHA-256 veri envanterinde sürüm bazında tutulur. Uygulama yükleme kaydı kendi hash'i ve kaynak sürümünü taşır. Ham arşivler yerel özel veri konumunda tutulur. [Veri manifesti](../DATASET-MANIFEST.md)

## 8. Data Preprocessing

Online Retail II kaynağında iptal faturaları, pozitif olmayan fiyat/miktar ve canonical tutar tutarsızlığı denetlenir. Kaynak satır ve sayfa kökeni korunur. Eksik boyutlar toplam şirket serisinde kalabilir. İsimli kapsamlar uygun kimlikle ayrı tutulur. Sıfır satış ayı ve kapanmamış ay farklı anlam taşır.

Iowa aktarımı SHA-256 ve güvenli arşiv biçimini denetler, geçici dosyadan PostgreSQL COPY ile staging oluşturur, kimlik çelişkileri ve karantina dönemini kontrol eder. Geçerli pozitif satırlar ve aylık toplulaştırma aynı işlem kapsamında yayımlanır. Eşlenemeyen ilçe kayıtları ilçe sonucuna girmez ve şirket brüt cirosunda kalabilir.

## 9. Feature Engineering

Online Retail II F09 deneyinde üç gecikme, üç aylık hareketli ortalama, takvim ve eğitimden belirlenen seri kodu kullanıldı. Tahmin başlangıcından sonraki gerçekleşmeler özellik girdisine katılmıyordu. Sabit ufukta gereken ara değerler tahminlerden taşınabilir. Kapanmamış aylar değerlendirme ve öğretim için ayrılır.

Iowa CatBoost önceki yıllık blok ortalamasını ölçek olarak, son aylık hareketi ve gözlenen birim değeri yardımcı özellik olarak kullanır. Takvimli yöntem iş günü oranıyla farklı ay sürelerini ele alır. Gerçekleşmeleri gelecekte bilinmeyen ekonomik seriler için arşivlenmiş ALFRED [7] sürümleri ve geçmişe dayalı CPI yolu kullanılır.

## 10. System Architecture

React istemcisi aynı v1 REST sözleşmesindeki geçmiş, değerlendirme ve tahmin uçlarına bağlanır. FastAPI doğrulama ve sıra işlemlerini başlatır. Worker ayrı süreçte hesaplamayı alır ve kalıcı nesneleri yazar. PostgreSQL veri, sıradaki iş ve sonuç için ana kayıttır. Çekirdek model dosyaları ayrılmış yerel model konumunda SHA-256 ile saklanır. Iowa sonuç paketi kendi hash'iyle PostgreSQL'de tutulur.

!FIGURE architecture

## 11. Database Design

Çekirdek PostgreSQL zinciri dataset ve sale kayıtlarından training_run, model_version, evaluation, forecast_run ve forecast_point kayıtlarına ilerler. İlişkisel kısıtlar aynı veri, kapsam, hedef ve seri ilişkisinin korunmasına yardımcı olur. İdempotency anahtarı aynı yükleme isteğinin yinelenmesinde tutarlılık sağlar. Worker, sahiplik veya lease kontrolüyle sonuç yayımlar.

Iowa uzantısı iowa_dataset, iowa_sale ve iowa_month tablolarını kullanır. Model ve tahminin kaynak sürümü, kesim ve kapsamı ayrıdır. Senaryo iowa_scenario içinde temel tahmine bağlanır. Altıncı göç çekirdeğe profil kökeni ekler. İşlevsel varsayılan Online Retail II sayfalarıyla korunur.

!FIGURE er

## 12. UML Diagrams

Özgün SDD'de bileşen diyagramları Şekil 1–6, dağıtım Şekil 7, kalıcılık Şekil 8–9, iş yürütme Şekil 10, sınıf Şekil 11 ve sıra Şekil 12 kapsamındadır. Bu rapordaki uygulama özeti, sistemdeki mevcut bağımlılıkları ve asenkron sıralamayı görünür kılar. İsteğe bağlı Iowa uzantısının kapsam onayı özgün UML'ye otomatik olarak yansıtılmaz.

!FIGURE sequence

## 13. Machine Learning Methodology

Özgün ciro deneyi zaman sıralı dönemler ve Seasonal Naive referansı ile aday karşılaştırması kullanır. Tahmin ve değerlendirme aynı hedef tanımı ve kapsam kaydıyla tutulur. Eğitim-değerlendirme-start tarihi kaydı, daha sonra okunan sonuç için yöntem soy bilgisi sağlar.

Iowa'da dört seçili yöntem sabit başlangıçta çalışır. Şirket 24 aylık sönümlü reel düzey, ilçe ve ürün 60 aylık takvimli CatBoost, mağaza 60 aylık satış temelli CatBoost kullanır. Seçim geliştirmede en az %5 birleşik MAE düşüşü ve referanstan yüksek olmayan birleşik RMSE şartıyla en düşük MAE'ye dayanır. Tekil yıllar bu toplulaştırılmış koşuldan farklı davranabilir.

## 14. Baseline Models

Naive son uygun ayı referans alır. Seasonal Naive bir önceki yılın ilgili ayındaki gözlemi taşır. Güçlü periyodik sinyaller ve küçük veri hacminde bu yöntemler rekabetçidir. Karşılaştırma için her iki yöntem aynı seri-ayları ve aynı gerçek ciro paydasını görür.

2024 Aşama 5'te ilçe için, Ocak–Ağustos 2025'te şirket için Seasonal Naive daha düşük WAPE vermiştir. Bu iki gözlem, daha karmaşık adayların her kapsamda ve her yılda otomatik üstünlük sağlamadığını gösterir.

## 15. XGBoost and CatBoost

XGBoost özgün Online Retail II araştırma adayları arasındadır. F09 doğrulamasında uygulama baseline'ı korudu. Akademik kanıt, ileri yöntemin araştırma hattında denendiğini ve özgün web menüsünde seçilemediğini ayrı kaydeder.

Iowa CatBoost havuzlanmış sayısal özellikler, göreli satış hedefi ve MAE kaybı kullanır. Ürün ve ilçe yönteminde iş günü oranı da vardır. Çalıştırma, isteğe bağlı bağımlılıklar ve yeterli tarihçe ile mümkündür. Uygulama sabit başlangıç tahmin paketini ve parametre açıklamasını saklar. Bağımsız yeniden kullanılabilir ağırlık dosyasının dışa aktarımı mevcut değildir.

## 16. Experimental Protocol

Online Retail II çekirdek deneyi, Aralık 2009–Kasım 2010 eğitimini, Aralık 2010–Mayıs 2011 doğrulamasını ve Haziran–Kasım 2011 kilitli testini ayrı kullanır. Demo eğitimi 24 tam ayın tümünden yararlanan ayrı bir işlemdir. Demo performansı kilitli testin yerine kullanılmaz.

Iowa geliştirmesi 2020–2023 içindeki yedi başlangıçla karşılaştırıldı. Bu rapordaki yıllık sağlamlık kontrolü 2020–2023 ocak başlangıçlarına ait dört ayrık hedef yılı kullanır. Özgün 2018, özgün 2024 ve Aşama 5 2024 farklı kohort ve mühürlerle tutulur. Aşama 5 Ocak–Ağustos 2025 ise veri kalitesi nedeniyle sekiz ayla sınırlı, ayrı bir tarihsel bağımsız testtir. Bu dönemler bugün görülmüş sonuçlardır.

## 17. Evaluation Metrics

Bir seri-ay için hata, tahmin eksi gerçektir. MAE, mutlak hataların ortalaması, RMSE ise karelerinin ortalamasının kareköküdür. WAPE, toplam mutlak hata bölü toplam gerçek ciro çarpı 100 ile hesaplanır. Bias, işaretli hata toplamını aynı paydaya böler. WAPE %100'ün üzerine çıkabilir. Sınıflandırma accuracy terimi bu sürekli hedef için kullanılmaz.

Ölçüm tablosunda aynı kohort korunur. MAPE tek bir gerçek değerin sıfır olmasıyla tanımsızlaşabilir. Ciro kapsaması değerlendirilen kohortun şirket cirosu içindeki payıdır. Aralık kapsaması gerçek noktaların bant içinde kalan oranını ve aralık genişliği bunların ortalama USD ölçeğini gösterir.

## 18. Experimental Results

Online Retail II, kilitli F09 döneminde doğrulamada korunan baseline ile değerlendirildi. Uygulamanın kapsamları ve mali yıl akışı bu deneyden ayrıdır. Şirketin doğrulama MAE'si Naive ile 719.675,94 GBP ve Seasonal Naive ile 145.934,21 GBP oldu. Özgün teknik rapordaki ülke/ürün/müşteri sonuçları kendi GBP kohortlarıyla korunur [8].

Iowa WAPE kayıtları aşağıdaki tabloda birbirinden ayrı gösterilir. İlk iki satır tarihsel arşiv değerleridir. Son iki satırın seçili model ve Seasonal Naive arasındaki dört metriği bu denetimde aynı kohortla tekrar hesaplandı. 2025'te ürün ciro kapsaması %93,35, mağaza kapsaması %97,15 oldu. Aynı 2025 kohortunda mağaza WAPE'si Seasonal Naive'a göre yaklaşık %23,63 daha düşük gerçekleşti.

!FIGURE scores

## 19. Overfitting and Generalization Analysis

Şirket ve ilçe dört geliştirme yılının üçünde WAPE kazanımı sağladı. 2022'de her ikisi de geriledi. Ortak 99 ilçede Ocak–Ağustos farkı 2024'te −0,16 puan ve 2025'te +1,64 puan. Bu sonuç dönem ve bölge ağırlığının önemini gösterir. Ürün ve mağaza dört geliştirme yılında WAPE'yi düşürdü. Mağaza RMSE'si de dört yılda iyileşti.

Üründe WAPE kazanımını en çok sağlayan on SKU çıkarıldığında 2025 avantajı 3,73 puan sürdü. Mağazada aynı tanısal kontrol 6,66 puan verdi. Tam kohort skorları korunur. Yıllık hedef pencereleri ayrık, öğretim geçmişi ortak ve yöntem seçimi bu yılları içeren geliştirme skorlarına dayanır. Aynı model için eğitim içi hata ve öğrenme eğrisi bulunamadığı için klasik eğitim-doğrulama farkı ölçülemedi.

!FIGURE stability

## 20. Data Leakage Prevention

Zaman kesimi, özellik ve seri oluşturma kodunda ayrı uygulanır. Online Retail II'de kaynak ay statüsü ve ardışık geçmiş kontrol edilir. Iowa'da geçmiş satırları month < origin filtresiyle alınır. Seriler son 12 ayın aktivitesinden seçilir. CatBoost ölçek ve ağırlıkları önceki bloktan alır. As-of CPI gerçek bir gelecek gözlemi yerine tahmin anında bilinen eski sürümden hesaplanır.

Mühür zinciri başlangıç, kohort, veri ve tahmin dosyalarını eşleştirir. Gelecek verisi ile özellik ve kohortun değişmeme testleri uygulandı. Kamu portalının her işlemi hangi tarih ve sürümde yayımladığı bilinmiyor. Manuel uygulama snapshot'ında kaynak ve yayın tarihi operatör beyanına dayanır. Birçok aday denenmesi, geliştirme sonuçlarının iyimser görünmesi için ayrıca bir risk oluşturur.

## 21. Error Analysis

2024 ürün WAPE'si %27,82'den %24,40'a, Ocak–Ağustos 2025 WAPE'si %29,52'den %25,06'ya düştü. RMSE aynı karşılaştırmalarda 11.041,93 → 14.842,26 USD ve 12.330,53 → 13.097,29 USD oldu. Az sayıda büyük eksik tahmine, kare hatada daha fazla ağırlık verilir.

En büyük olumsuz birikimli katkı iki dönemde de 38178, 1799 ve 38008 SKU'larında görüldü. Üçü, SKU bazındaki pozitif kare hata artışlarının 2024'te %92,47'sini ve 2025'te %87,91'ini taşıdı. Örneğin Ağustos 2025'te 38178 için 1.858.656 USD gerçekleşti, model yaklaşık 1.205.840 USD tahmin etti. Kaynakta şişe sayısı önceki ağustosa göre %15,61 düştü, şişe başı ciro değişmedi. Modelin göreli ölçek ve MAE yaklaşımıyla ilişki olasıdır. Stok, kampanya veya dağıtım etkisine fiziksel kanıt yok. Ürünler resmî kohorttan çıkarılmadı.

!FIGURE sku

## 22. Uncertainty and Prediction Intervals

Araştırma, geliştirme dönemlerinde ölçeklenmiş mutlak hatalardan iki ufuk grubunda %80 ve %95 bant genişliği türetti. 2024 sınırları açılış öncesinde donduruldu. Ocak–Ağustos 2025 ilk sekiz noktası devralınan katsayılarla değerlendirildi. Uygulama tarafında yalnızca yeterli geliştirme pencereleri varsa gösterilebilir.

Kapsama özetleri seri-ay düzeyinde marjinaldir. Aynı ay içindeki SKU ilişkisinin ve satış rejimindeki değişimin etkisi vardır. Şirket gibi tek seri ve az hedef ayda %100 gözlenen kapsama yüksek kesinlik anlamına gelmez. Aralık genişliği ile nominal sapmayı birlikte okumak gerekir. Senaryo ekranı varsayımlarla koşullu satış farkı sunar ve gerçekleşme olasılığı bildirmez.

## 23. System Implementation

Python/FastAPI API doğrulama, bağlantı ve istek kimliğini ele alır. PostgreSQL migration komutu şema sürümünü hazırlar. Worker iş alır, input ve model soy bilgisiyle işler ve önceden belirlenen kapsamla yazar. Ortak Python paketini hem API hem worker kullanır. PostgreSQL işlemleri rollback ve tekrar denemesini mümkün kılar.

Iowa ZIP aktarımında okuma akışı için yerel bir hata sınıflandırma düzeltmesi yapıldı. Beklenmeyen son ve sıkıştırma okuma hataları uygulamanın mevcut 422 IowaUnreadableFile sözleşmesine yönlenir. Geçerli girişlerin işlenmesi, model davranışı, API şeması ve veri tabanı yapısı korunur.

## 24. User Interface

Yükleme, Satış Geçmişi, Eğitim, Değerlendirme ve Tahmin ekranları model yaşam döngüsünün aşamalarını görünür kılar. Erişilebilir alan etiketleri, klavye dolaşımı, hata ve boş durumlar tarayıcıda sınandı. Online Retail II geçmişi tablo ve trend/mevsimsellik özetiyle, karşılaştırma ekranı geçmiş ve tahmin grafiğiyle sunulur.

Iowa isteğe bağlı menü, kaynak ve para birimi bilgisi, kayıtlı sonuç, varsa aralık, koşullu senaryo ve CSV indirme sağlar. Aşağıdaki ekran görüntüleri sentetik fixture ile gerçek React–API–PostgreSQL akışından alındı. Ham gerçek müşteri kayıtları gösterilmedi.

!FIGURE history

!FIGURE forecast

## 25. Software Testing

İzole Windows ortamı, temiz kilitli paket kurulumu, yeni PostgreSQL test şeması, bağımsız model klasörü ve yerel tarayıcı hizmetleriyle kullanıldı. Final koşuda 176 backend, 6 sözleşme ve 10 Chrome testi geçti. Hatalı dosya, kimlik çelişkisi, karantina, parser hatası, atomik rollback, as-of CPI, model hash, worker lease, API hata sözleşmesi, üretim derlemesi ve ekran akışları kapsandı.

İki profilde saklı tahminler API, worker ve PostgreSQL yeniden başlatıldıktan sonra aynı kimlik ve içerikle döndü. İlk koşunun psql rol varsayımı hatası ayrı kaydedildi. Temiz Docker, Compose çalıştırma ve Linux doğrulaması için ortam bulunmadı. [Final test raporu](FINAL-TEST-REPORT.md)

## 26. Performance Evaluation

Önceki yerel 2024 Iowa ölçümünde 2.587.992 pozitif satır kabul edildi ve 40 kayıtlı sonuç isteğinde p95 102,54 ms kaydedildi. Aynı arşivin kaynak ölçümünde API/worker örneklenen tepe çalışma kümesi 97,34 MiB, PostgreSQL süreç grubu 373,73 MiB oldu. Test istemcisi ve donanım kapsamı tek lokaldir.

Bu nihai denetim 2019 ve 2020'nin resmî, doğrulanmış ham işlem satırlarını gerekli yedi iş alanına kayıpsız yansıtarak tek ZIP ve tek PostgreSQL aktarımında ölçer. Ayrı bir 100 çağrılı ölçümde kayıtlı çekirdek GET gecikmesi incelenir. Geçici veritabanı, iş ve CPU/RSS örnekleme yöntemi ek raporda tanımlıdır. Bu ölçümler tahmin doğruluğu deneyi değildir. [Final performans kanıtı](FINAL-PERFORMANCE-REPORT.md)

!FIGURE performance

## 27. Security and Data Integrity

CSV ve ZIP girdilerinde boyut, biçim, içerik, hash ve kimlik denetimi vardır. Iowa ZIP üyeleri dizine çıkarılmaz. Parametreli SQL ve ilişkisel kısıtlar kullanılır. Hata yanıtı veritabanı veya arşiv kitaplığının iç ayrıntısını açığa çıkarmaz. Yerel servisler loopback erişimiyle doğrulandı.

Paylaşılan ağda kullanım için kimlik ve asgari yetki kararları gerekiyor. Varsayılan Compose migration ve runtime aynı rolü kullanır. Ham kaynaklar ile şifreler Git dışında tutulur. SHA-256 denetimi içerik bütünlüğünü kapsar. Yayıncı lisansı ve veri erişim yetkisi ayrı belgelerdir.

## 28. Limitations

Özgün Online Retail II kısa bir perakende penceresine, Iowa tek eyalet ve satış kanalı örneğine dayanır. WAPE karşılaştırmaları aynı para birimi, dönem ve kohort koşuluyla yorumlanmalıdır. Yeni ürün ve mağaza için uygun geçmiş sınırlıdır. 2025 sadece sekiz aydır ve geri kalan dört ay başlı başına karantina durumundadır.

Eğitim hatası ve gelişmiş model öğrenme eğrisi arşivi, kesin overfitting seviyesi belirlemek için yeterli değildir. Konteyner ve Linux çalıştırması doğrulanmadı. Ağda eşzamanlı tam ölçekli yük ve felaket kurtarma ayrı doğrulama ister. Ekip üyelerinin bireysel katkısı commit ve onay kayıtları kadar izlenebilir. Görev dağılımı için doğrulanmamış kişi ataması yapılmadı.

## 29. Future Work

Ürünlerin üst ciro dilimi için önceden tanımlanmış RMSE, en kötü ay ve kalibrasyon izlemi tasarlanabilir. Hibrit referans, ağırlıklı hata veya fallback seçenekleri ayrı geliştirme protokolünde değerlendirilmelidir. Kullanılmış 2018, 2024 ve 2025 ayları gelecekte yeni bağımsız model seçiminin kanıtı olarak yeniden kullanılmamalıdır.

Asgari yetkili veritabanı rolü, temiz Docker/Linux çalıştırması, kapsam ve akademik kabul kararları öncelikli tamamlanma kapılarıdır. Iowa uzantısının akademik kapsama alınması, ileri yöntem eğitim menüsü yorumu, senaryo kullanımı ve özel dataset paylaşımı ekip ve danışman onayı gerektirir.

## 30. Conclusion

Sistem çekirdek aylık satış tahminini dört düzeyde Windows native ortamda doğrulanan bir iş ve kalıcılık zincirine bağlar. İsteğe bağlı Iowa profili aynı altyapıyı USD ve toptan satış bağlamında genişletir. Yeniden inceleme yayımlanmış sekiz WAPE sonucunu ve korunan girdilerin bütünlüğünü doğruladı.

Mağaza modeli dönem ve ortak kohort kontrollerinde en istikrarlı sonuçları verdi. Ürün modeli daha düşük mutlak hatayla birlikte kritik SKU-aylarda artan kare hata gösterdi. Bu sınırlar model seçimi, kapsama ve bilimsel iddialarda açıkça korunmalıdır. Nihai akademik kabul ve taşınabilir konteyner çalıştırması için kalan maddeler teslim kontrol listesinde bulunur.

## 31. References

[1] Hyndman, R. J. ve Athanasopoulos, G. (2021). Forecasting: Principles and Practice, 3. baskı. OTexts. https://otexts.com/fpp3/toolbox.html

[2] Chen, T. ve Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. KDD. https://doi.org/10.1145/2939672.2939785

[3] Prokhorenkova, L., Gusev, G., Vorobev, A., Dorogush, A. V. ve Gulin, A. (2018). CatBoost: unbiased boosting with categorical features. NeurIPS 31. https://papers.neurips.cc/paper_files/paper/2018/hash/14491b756b3a51daac41c24863285549-Abstract.html

[4] Xu, C. ve Xie, Y. (2021). Conformal prediction interval for dynamic time-series. PMLR 139, 11559–11569. https://proceedings.mlr.press/v139/xu21h.html

[5] Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D

[6] State of Iowa. Iowa Liquor Sales, January 2012 – Current. Iowa Data Hub. https://data.iowa.gov/catalog/dataset/1051

[7] Federal Reserve Bank of St. Louis. Archival FRED, ALFRED. https://alfred.stlouisfed.org/

[8] Proje ekibi. RAD v1.1, 12 Ekim 2026, SDD v1.1, 30 Ekim 2026, UML kaynakları ve özgün bitirme projesi teknik raporu. Depo içi deney ve teslim kanıtları.

## 32. Appendices

Ek A, gereksinim matrisi. Ek B, test ve performans raporları. Ek C, makine okunur bilimsel kanıt ve veri kullanım sınırları. Ek D, 50'yi aşan kanıta dayalı jüri soru ve cevapları. Ek E, başlangıç ve bitiş bütünlük manifestleri. Ek F, geliştirici rehberi, demo, tekrar üretim ve teslim kontrol listesi.

Akademik kaynak ve eski teslim paketi ayrı tutulur. Bu raporun düzenlenebilir kaynağı Markdown ve PDF oluşturma betiğidir. Resmî kayıt ve onay gerektiren kararlar bu denetimde değiştirilmedi.
