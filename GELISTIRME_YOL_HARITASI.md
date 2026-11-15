# Yapay Zekâ Tabanlı Çok Seviyeli Satış Tahmin Sistemi Geliştirme Yol Haritası

Hazırlanma tarihi: **5 Kasım 2026**  
Plan sürümü: **1.0**  
Proje: **AI-Based Multi-Level Sales Forecasting Application**  
Ekip: **Görkem Orhan Uysal, Koray Erkin Bozkurt, Elif Zeybekoğlu**

Bu belge, mevcut analiz ve tasarım dosyalarını çalışan yazılıma dönüştürmek için takip edilecek uygulama planıdır. İlk hedefimiz küçük bir veri dosyasını yükleyip veritabanına kaydeden, baseline ile 12 aylık tahmin üreten, sonucu saklayan ve ekranda yeniden açabilen bir sistem kurmaktır. Sonrasında gerçek veri, dört tahmin seviyesi, gelişmiş model karşılaştırması, hata kurtarma ve teslim kanıtları tamamlanacaktır.

**Başlangıç durumu:** İncelenen klasörde uygulamanın backend/frontend kaynak projesi, uygulama bağımlılık dosyaları, veritabanı migration'ları, gerçek satış veri seti, eğitilmiş model veya uygulamaya ait test sonuçları bulunmadı. Mevcut Python ve Java kodları ağırlıklı olarak belge, mock-up ve Visual Paradigm diyagramı üretme araçlarıdır. Tasarım çalışmaları önemli ölçüde hazırlanmış; yazılım geliştirme işleri aşağıda henüz tamamlanmamış olarak işaretlenmiştir.

## İçindekiler

1. [Planın kullanımı](#1-planın-kullanımı)
2. [Dosya incelemesi ve mevcut durum](#2-dosya-incelemesi-ve-mevcut-durum)
3. [Kapsam ve çözülmesi gereken farklar](#3-kapsam-ve-çözülmesi-gereken-farklar)
4. [Mimari ve proje yapısı](#4-mimari-ve-proje-yapısı)
5. [Aşamalar ve bağımlılıklar](#5-aşamalar-ve-bağımlılıklar)
6. [Ayrıntılı geliştirme işleri](#6-ayrıntılı-geliştirme-işleri)
7. [Veri sözleşmesi](#7-veri-sözleşmesi)
8. [API sözleşmesi](#8-api-sözleşmesi)
9. [Model ve değerlendirme protokolü](#9-model-ve-değerlendirme-protokolü)
10. [Arayüz uygulama haritası](#10-arayüz-uygulama-haritası)
11. [Test ve kabul matrisi](#11-test-ve-kabul-matrisi)
12. [Takvim ve iş dağılımı](#12-takvim-ve-iş-dağılımı)
13. [İlk beş çalışma günü](#13-ilk-beş-çalışma-günü)
14. [Riskler ve kapsam kontrolü](#14-riskler-ve-kapsam-kontrolü)
15. [Çalışma düzeni ve tamamlanma tanımı](#15-çalışma-düzeni-ve-tamamlanma-tanımı)
16. [Teslim kontrol listesi](#16-teslim-kontrol-listesi)
17. [Kaynaklar ve karar kaydı](#17-kaynaklar-ve-karar-kaydı)

## 1. Planın kullanımı

- Aşamalar `F00–F13`, işler `Fxx.yy`, kabul testleri SDD ile uyumlu `T01–T12` kimlikleri taşır.
- Bir işe başlamadan önce ön koşulunu kontrol et; bitirirken belirtilen çıktıyı ve kanıtı üret.
- `[ ]` açık, `[x]` tamamlanmış işi gösterir. Devam eden veya engelli işin satırına `DEVAM` / `ENGELLİ: neden` ekle.
- Bir işin kodunun yazılması tek başına tamamlanma değildir. İlgili test, gerçek entegrasyon ve belge güncellemesi de tamamlanmalıdır.
- Sorumlu kişi işi sürükler; diğer ekip üyeleri inceleme ve entegrasyona katılır. Bu dağılım belgelerdeki rolleri temel alır, kişilerin müsaitliğinin teyit edildiği anlamına gelmez.
- Haftalık kapanışta bu dosyanın durum tablosu, riskler ve karar kaydı güncellenecek.
- Yeni kapsam eklenirken hangi teslimi geciktirdiği yazılacak. Gereksinim değişikliği RAD/SDD güncellemesine bağlanacak.
- Aşağıdaki dosya/klasör ağaçları ve API ekleri **oluşturulması önerilen hedeflerdir**; bugün mevcut uygulama parçaları değildir.

### Başlangıç takip tablosu

| Aşama | Durum | Ana sorumlu | Tamamlanma kanıtı |
|---|---|---|---|
| F00 Kararları ve sözleşmeleri sabitleme | Açık | Tüm ekip | Karar kayıtları, sözlük, kapsam matrisi |
| F01 Geliştirme altyapısı | Açık | Koray + Elif | Çalışan API/UI/DB/worker iskeleti |
| F02 Kaynak veri ve adapter | Açık | Görkem | Hash'li veri manifesti, canonical CSV |
| F03 Veritabanı ve aktarım | Açık | Koray | Migration, import ve rollback testleri |
| F04 Aylık seriler ve veri keşfi | Açık | Görkem | Doğrulanmış toplamlar, uygunluk raporu |
| F05 Baseline ve deney temeli | Açık | Görkem | Elle doğrulanmış tahminler, metrikler |
| F06 Kalıcı işler ve model kayıtları | Açık | Koray | Worker ve çökme/kurtarma testleri |
| F07 İlk uçtan uca şirket tahmini | Açık | Tüm ekip | CSV → saklanan 12 aylık sonuç → ekran |
| F08 Dört seviye ve mali yıl | Açık | Görkem + Koray | Seviye/uygunluk/tarih senaryoları |
| F09 XGBoost ve bağımsız test | Açık | Görkem | Kilitli deney ve karşılaştırma raporu |
| F10 Arayüzün tamamlanması | Tamamlandı | Elif | UC-01–UC-11 yürüyüşü |
| F11 Entegrasyon ve dayanıklılık | Tamamlandı | Tüm ekip | T01–T12 kanıtları |
| F12 Paketleme ve demo | Açık | Koray + Tüm ekip | Temiz kurulum ve geri yükleme kaydı |
| F13 Rapor ve teslim | Açık | Tüm ekip | Kaynak kod, rapor, poster, sunum |

## 2. Dosya incelemesi ve mevcut durum

### 2.1 İncelenen kaynakların rolü

| Kaynak | İçerik ve plan açısından sonucu |
|---|---|
| `Hocanın Önerisi.txt` | Geçmiş satıştan gelecek mali yıl tahmini; yükleme/tahmin API'si; veritabanı; şirket, ürün, müşteri ve bölge seviyeleri. Projenin çekirdeği. |
| `Bitirme Projesi.txt` | İlk geniş teknik fikirler, örnek şema/API, 12 haftalık öneri ve opsiyonel özellikler. Güncel SDD ile çelişen kısımlar uygulama şartı sayılmayacak. |
| `Sorular ve Cevaplar - ai'lı.txt` | Proposal yanıtları, ekip rolleri, eski Ekim–Mayıs takvimi. Bağlam sağlar; güncel teslim tarihi kaynağı değildir. |
| `AI_Based_Sales_Forecasting_RAD_Updated (1).docx` | FR-01–FR-20, NFR-01–NFR-12, SC-01–SC-08, UC-01–UC-11; Must/Should/Could ayrımı ve dönem takvimi. |
| `AI_Based_Sales_Forecasting_Use_Case_Scenarios.docx` | 11 kullanım senaryosunun normal, alternatif ve hata yolları. Kabul testlerinin kullanıcı davranışı kaynağı. |
| `SDD_REVISED_FINAL (1).docx` | 30 Ekim 2026 tarihli v1.1 tasarım: modular monolith, React, FastAPI, PostgreSQL, worker; veri politikası, kesin deney pencereleri, XGBoost uygunluğu, T01–T12. Ana teknik referans. |
| `output/SDD_REVISED_FINAL.docx` | Kök klasördeki SDD ile SHA-256 değeri aynı; ayrı tasarım sürümü değil, aynı dosyanın kopyası. |
| `output/pdf/AI_Based_Sales_Forecasting_Navigable_Mockups.pdf` | 63 sayfa; navigasyon, ekranlar ve durumlar. Metin/ekran indeksi incelendi, temsilî ekran görselleri kontrol edildi. İçindeki sayılar ve modeller örnek gösterimdir. |
| `SDD_22COMP1028_22COMP1032_21COMP1035/PlantUML_Diyagramlar/` | 12 okunabilir UML kaynağı: bileşenler, deployment, veri modeli, activity, class ve sequence. Kod modüllerine karşılıkları belirlendi. |
| Aynı klasördeki `README.md`, `VPP_DOGRULAMA.txt`, XMI/VPP ve oluşturma dosyaları | Tasarım modelinin taşınabilirliği ve üretim geçmişi. VPP uygulaması bu incelemede açılmadı; kaynak diyagramlar ve mevcut yeniden açma denetim kayıtları esas alındı. |
| Kök klasördeki RAD `.vpp` ve `.bak_000f` | Analiz modelinin ikili dosyası/yedeği. Uygulama kaynak kodu değildir; korunacak. |
| `_use_case_work/`, `tmp/pdf*`, `tmp/sdd_revision/`, `tmp/vpp/`, `tmp/sdd-vpp/` | Belge ve diyagram üretimi, render, doğrulama ve yardımcı API dökümleri. Ürün backend/frontend kodundan ayrı tutulacak. |

Bu inceleme gereksinim ve uygulama planı içindir; Word belgelerinin her sayfasına görsel baskı denetimi veya VPP ikililerinin yeni bir native doğrulaması yapılmış değildir. `tmp/vpp/openapi` altındaki üçüncü taraf derlenmiş sınıflar ürün kodu olarak değerlendirilmedi.

### 2.2 Gerçekleşmiş olan ve henüz kanıtlanmamış olan

**Hazır tasarım girdileri:** proje tanımı, gereksinimler, kullanım senaryoları, ekran akışları, mantıksal mimari, veri modeli, model protokolü ve kabul senaryoları.

**Henüz geliştirilecekler:** uygulama deposu, çalıştırılabilir servisler, veri indirme/adapter, import pipeline, migration'lar, aylık seri üretimi, eğitim/tahmin kodu, gerçek metrikler, arayüz entegrasyonu ve teslim paketi.

SDD'nin belirttiği veri satır sayıları kaynak veri tanımıdır; temizlenmiş satır sayısı değildir. Mock-up'taki MAE, RMSE, MAPE, model ve run kimlikleri gerçek deney sonucu değildir. Belge ve diyagram üretim logları da yazılım kabul testinin yerine geçmez.

## 3. Kapsam ve çözülmesi gereken farklar

### 3.1 İlk teslimin kapsamı

| Öncelik | İşlevler |
|---|---|
| Çekirdek / Must | CSV kabulü, doğrulama, atomik saklama, tarihsel sorgu/analiz, güvenli özellik üretimi, baseline ve uygun gelişmiş model eğitimi/değerlendirmesi, 12 aylık mali yıl tahmini, dört seviye, tahmin saklama ve API ile geri okuma |
| Teslim için planlanan Should | React dashboard, model karşılaştırması ve sürüm görünürlüğü, belgelenmiş kurulum, otomatik testler |
| İlk teslim dışında | Login/roller, çok kiracılı SaaS, otomatik yeniden eğitim, canlı veri, ERP/POS bağlantısı, bulut operasyonları, MLflow, Kubernetes, tahmin aralıkları, dışsal hava/ekonomi verileri, hiyerarşik uzlaştırma |

İlk uçtan uca sürüm sadece şirket baseline'ını kapsayabilir; bu bir **ara kilometre taşıdır**, FR-07 ve dört seviye gereksinimlerinin tamamlandığı final değildir. Gelişmiş modelin seçilmemesi kabul edilebilir; hiçbir uygun gelişmiş model deneyinin yapılmaması ise FR-07 açısından ayrıca çözülmesi gereken eksikliktir.

### 3.2 Kaynaklar arasındaki farklar ve uygulanacak yaklaşım

| ID | Fark / belirsizlik | Planlanan çözüm |
|---|---|---|
| K01 | RAD başlığında v1.0 / 8 Ekim, SDD atfında RAD v1.1 / 12 Ekim yazıyor | F00'da onaylı RAD sürümünü kayda geçir; FR/UC kimliklerini koru, sürüm bilgisini sessizce değiştirme. |
| K02 | Eski notlarda Mayıs 2027; RAD metninde Ocak 2027 teslimi ve daha ileri aylara uzanan Gantt işaretleri var | Ocak teslimini çalışma hedefi al; resmi güncel ders duyurusuyla teyit et. Gantt ve metni aynı takvime getir. |
| K03 | UC belgesi partial import seçeneğini açık bırakıyor | Güncel SDD'ye göre whole-file rejection uygula; tek hatalı canonical satırda `committed_count=0`. |
| K04 | RAD/mock-up sıfır veya negatif olmayan değerlerden bahsediyor; SDD pozitif satış kohortu istiyor | Referans politika `quantity > 0`, `unit_price > 0`, `revenue > 0`; sıfır satış ayı işlem satırı olarak değil aylık seride temsil edilir. |
| K05 | Eski notlar bölge hiyerarşisi ima ediyor | Gerçek alan `country`; arayüz etiketi Country/Ülke. Müşterinin ikamet ülkesi, mağaza bölgesi veya teslimat konumu değildir. |
| K06 | Mock-up SARIMA, şirket XGBoost ve Ocak–Aralık dönemleri gösteriyor | SDD'deki uygunluk kuralları ve Aralık–Kasım mali yılı esas alınacak; örnek puan ve tarihleri uygulamaya taşımayacağız. |
| K07 | UC-04 operatör seçimi; SDD validation kuralıyla kilitli seçim tanımlıyor | Sistem validation sonucuyla yöntemi önerip kilitler; kullanıcı değerlendirmeyi görür ve seçimi onaylar. Teste bakarak yöntem değiştirme yok. Ayrı deney amaçlı seçim varsa ayrı kayıt. |
| K08 | RAD gelişmiş modeli Must sayıyor; SDD bazı scope'larda uygun olmayabileceğini belirtiyor | Ürün/müşteri/ülke uygunluğunu F04'te ölç. En az bir uygun scope'ta gerçek XGBoost deneyi hedefle. Hiçbiri uygun değilse danışmanla veri/protokol kararı al; tamamlandı deme. |
| K09 | Çeşitli metinlerde `date`, `sale_date`, `region_id`, `country` kullanılıyor | Tek canonical sözleşme ve tek API enum'u sabitle; kaynak farklılıklarını adapter'da dönüştür. |
| K10 | İki yıllık veriden yıllık başarı iddiası çıkarılabilir | Altı aylık validation/test ile 12 aylık demo üretimini ayrı raporla. 2026 için gerçek gelecek tahmini yapıldığı izlenimini verme. |
| K11 | Genel CSV ürününde kaynak metadata'sının nasıl taşınacağı eksik | CSV yanında policy/source metadata alanlarını F00'da belirle; yerel UCI manifestinden otomatik aktarım yolu ekle. |
| K12 | Seri uygunluğu cutoff bazlı; deney kohortu sabit olmalı | Validation/test için geliştirme cutoff'unda dondurulmuş kohort; final refit'te yeni uygunlaşan varlıkları ilk sürümde otomatik yayınlama. Sonradan ayrı değerlendirme politikası gerekir. |

**Teknik öncelik önerisi:** çekirdek ihtiyaç için hoca tanımı/RAD; ayrıntılı davranış için güncel SDD; kullanıcı akışı için UC ve mock-up; eski TXT notları için tarihsel bağlam. Bir Must gereksinimiyle çelişen tasarım seçimi bu öncelik kuralıyla sessizce kaldırılmaz; karar kaydı açılır.

## 4. Mimari ve proje yapısı

### 4.1 Uygulanacak sistem sınırları

```mermaid
flowchart LR
    U[React arayüz] --> A[FastAPI /api/v1]
    C[Canonical CSV] --> A
    A --> S[Uygulama servisleri]
    S --> R[Repository katmanı]
    R --> D[(PostgreSQL)]
    W[Ayrı Python worker] --> S
    W --> M[Veri ve model modülleri]
    M --> R
    M --> V[Model ve deney dosyaları]
```

API ve worker aynı Python paketindeki servisleri kullanacak. Modüller ayrı sorumluluklar taşıyacak; mikroservis altyapısı kurulmayacak. Worker uzun eğitimi çalıştırırken API tarihsel veriyi ve tamamlanmış tahminleri sunmaya devam edecek.

Kalıcı PostgreSQL iş kayıtları ve ayrı worker önerisi SDD'yi somutlaştırır. FastAPI dokümanı da ağır hesaplamayı küçük süreç içi arka plan işlerinden ayırır; bu projede yalnızca `BackgroundTasks` ile dayanıklı eğitim kuyruğu varsayılmayacak. [FastAPI Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/)

### 4.2 Teknoloji kararları

| Katman | Başlangıç seçimi | Sınır / doğrulama |
|---|---|---|
| Backend | Python + FastAPI | SDD seçimi; sürüm kombinasyonu F01'de kurulup kilitlenecek |
| Veri işleme | Pandas, NumPy; Excel adapter için uygun okuyucu | Kaynak workbook sadece hazırlama aracında okunur; uygulama CSV kabul eder |
| Veri erişimi | PostgreSQL; SQLAlchemy + Alembic önerisi | ORM/migration araçları bu planın önerisidir; migration ve transaction testleriyle doğrulanacak |
| Model | Naive, seasonal naive, uygun scope için XGBoost | SARIMA referans veri için ertelenmiş durumda |
| Frontend | React + TypeScript; Vite önerisi | Mock-up'ın ortak bileşenlere dönüştürülmesi |
| Grafik | Tek bir React uyumlu grafik kütüphanesi | F01'de gerçek tarih ekseni, boş veri ve çizgi ayrımı içeren küçük denemeyle seç |
| İş yürütme | Ayrı worker, PostgreSQL üzerinde kalıcı run kaydı | İlk demoda tek worker; iki worker testi yine yapılacak |
| Test | Pytest, API entegrasyon testleri; frontend bileşen testi ve Playwright önerisi | Önemli iş kuralları ve kullanıcı akışları test edilir |
| Çalıştırma | Docker Compose | web, api, worker, db ve kalıcı model/veri volume'ları |

Sürüm numaralarını tahmin ederek sabitlemeyeceğiz. F01'de Python/Node/PostgreSQL ve paket uyumu doğrulanacak; çalışan kombinasyon lock dosyaları ve README ile kaydedilecek. Büyük ölçekli queue altyapısı, cache veya GPU ilk sürümün ön koşulu değil.

### 4.3 Önerilen yeni uygulama klasörü

Mevcut belgeleri taşımadan `sales-forecasting/` altında uygulamayı başlatmak önerilir:

```text
sales-forecasting/
  README.md
  compose.yaml
  .env.example
  .gitignore
  backend/
    pyproject.toml
    <seçilen bağımlılık kilidi>
    Dockerfile
    app/
      main.py
      api/v1/                 # datasets, imports, history, models, runs
      core/                   # ayarlar, log, hata kodları
      schemas/                # istek/yanıt sözleşmeleri
      domain/                 # enum, uygunluk, durum geçişleri
      services/               # Import, SalesQuery, Model, Forecast
      repositories/           # veri erişimi ve transaction sınırları
      db/                     # bağlantı ve ORM tabloları
      processing/             # parse, validate, aggregate, calendar
      forecasting/            # baseline, features, xgboost, evaluate
      worker/                 # claim, execute, heartbeat, recovery
    migrations/
    tests/{unit,integration,contract}/
  frontend/
    package.json
    <seçilen paket yöneticisi kilidi>
    src/{api,components,features,routes}/
    tests/
  scripts/                    # adapter, profile, seed, backup, restore
  data/{raw,canonical,fixtures}/
  artifacts/{models,evaluations}/
  notebooks/                  # keşif; uygulamanın tek kod kaynağı değil
  tests/e2e/
  docs/{decisions,contracts,evidence}/
```

Ham veri, büyük model dosyaları, gizli bilgiler, DB dump'ları ve render çıktıları normal Git takibine alınmayacak. Küçük deterministik fixture'lar, kaynak indirme tarifi, manifest şablonları ve deney konfigürasyonu takip edilecek. Mevcut `tmp/` araçları uygulama paketinin bağımlılığı olmayacak.

## 5. Aşamalar ve bağımlılıklar

```text
F00 → F01 ──────────────→ F03 ─→ F06 ───────────┐
  └→ F02 → F04 → F05 ──────────────────────────┼→ F07 → F08 → F11 → F12 → F13
                 └→ F09 ──────────────────────┤
F00 + F01 → F10 (sözleşme ile başlar, gerçek API ile tamamlanır) ┘
```

İlk geliştirme boyunca üç kişinin farklı alanlarda çalışması mümkündür: veri adapter'ı, backend/DB ve arayüz iskeleti. Ancak veri/API sözleşmesi önce ortaklaştırılacak. Her şeyi ML tamamlandıktan sonra API'ye, API tamamlandıktan sonra frontend'e bırakmak bu takvimde entegrasyonu gereksiz geciktirir.

| Kilometre taşı | Geçiş koşulu |
|---|---|
| M0 Başlamaya hazır | Kapsam, canonical schema, deney ve API sözleşmesi yazılı |
| M1 Veri güvenilir | Kaynak manifesti dengeli; import atomik; aylık toplamlar doğru |
| M2 İlk çalışan sistem | UI üzerinden küçük veri → şirket baseline → kayıtlı sonuç |
| M3 Çekirdek tamam | Dört scope davranışı, uygun gerçek gelişmiş model deneyi, immutable kayıtlar |
| M4 Teslime aday | T01–T12, UC yürüyüşü, performans ve restore kanıtları |
| M5 Teslim | Temiz kurulum, final rapor, demo, kaynak ve sunum paketi |

## 6. Ayrıntılı geliştirme işleri

### F00 — Kararları ve sözleşmeleri sabitleme

**Sorumlu:** Tüm ekip. **Ön koşul:** Bu dosyanın incelenmesi. **Çıktı:** `docs/decisions/`, veri sözlüğü, API taslağı, izlenebilirlik matrisi.

- [ ] **F00.01** K01–K12 kararlarını ayrı satırlarla kaydet; karar sahibi, gerekçe, etkilenen belge ve durum alanları ekle.
- [ ] **F00.02** Resmi teslim tarihini mevcut ders duyurusundan teyit et; eski Mayıs planını aktif takvimden çıkar.
- [ ] **F00.03** İlk hedefi aylık gross positive-sale revenue / GBP olarak sabitle; quantity'yi ikinci hedef olarak ayır.
- [ ] **F00.04** `company`, `country`, `product`, `customer` kapsamlarını ve entity zorunluluklarını tanımla.
- [ ] **F00.05** Canonical kolonlar, nullable alanlar, para hassasiyeti, tarih formatı ve tekrar yükleme davranışını yaz.
- [ ] **F00.06** Validation/test pencerelerini, uygunluk eşiklerini, dört XGBoost konfigürasyonunu ve model seçme kuralını sürümlü konfigürasyona dök.
- [ ] **F00.07** API hata şeması, async run durumları, model listesi ve entity seçim sözleşmelerini kararlaştır.
- [ ] **F00.08** `FR/UC → iş → test → kanıt` tablosunu oluştur; bütün Must maddelerinin en az bir işi olsun.
- [ ] **F00.09** İki küçük örnek hazırla: tamamen geçerli canonical CSV ve bir satırı hatalı CSV. Gerçek veri olarak sunulmayan test fixture'ları olsun.
- [ ] **F00.10** Kaynak veri ve test fixture'larının erişim/atıf kurallarını README'de ayır.

**Kabul:** Ekip aynı örnek CSV'nin kabul/ret sonucunda, mali yıl tarihlerinde, model seçim kuralında ve endpoint isimlerinde aynı sonucu tarif edebiliyor. Bekleyen kararlar sahibine atanmış; uygulamayı bloke edenler kapatılmış.

### F01 — Geliştirme altyapısı

**Sorumlu:** Koray; frontend için Elif. **Ön koşul:** F00.03–F00.07. **Çıktı:** Kurulabilir uygulama iskeleti.

- [ ] **F01.01** `sales-forecasting/` klasörünü oluştur; Git durumunu kontrol ederek uygun depo sınırını belirle; mevcut belgeleri silme/taşıma.
- [x] **F01.02** Python ortamı, backend paket tanımı, lint/format ve test komutlarını kur.
- [x] **F01.03** React + TypeScript iskeletini, route yapısını ve tek paket yöneticisini kur; lock dosyasını ekle.
- [x] **F01.04** Ortam değişkenleri için `.env.example` hazırla; gerçek şifreleri ignore et.
- [x] **F01.05** Compose üzerinde PostgreSQL, API ve worker iskeletini çalıştır; frontend geliştirme/derleme yolunu ekle.
- [x] **F01.06** Liveness ve readiness kontrollerini ayır; DB yokken hazır görünme.
- [x] **F01.07** API error handler, request ID, yapılandırılmış log ve merkezi config modülünü ekle.
- [x] **F01.08** API ve worker aynı paket sürümünü/image'ı kullansın; başlangıçta model eğitimi tetiklenmesin.
- [x] **F01.09** Test PostgreSQL'i ile demo DB'yi ayrı konfigüre et; testler gerçek veri volume'una yazmasın.
- [x] **F01.10** Backend test, frontend type-check/build ve lint kontrollerini tek belgelenmiş akışta çalıştır. GitHub seçilirse aynı kontrolleri CI'a taşı.
- [x] **F01.11** README'ye Windows kurulumu, Docker ön koşulları, portlar, servis başlatma ve log okuma adımlarını yaz.

**Kabul:** İkinci ekip üyesi temiz ortamdan README ile servisleri başlatabiliyor; API health sonucu ve frontend iskeleti görülüyor; DB kapalıyken readiness hata veriyor. Sadece geliştirme bilgisayarında çalışan gizli yerel bağımlılık yok.

### F02 — Kaynak veri, profil ve deterministik adapter

**Sorumlu:** Görkem. **Ön koşul:** F00 veri sözleşmesi. **Çıktı:** Kaynak manifesti, canonical CSV, dışlama raporu.

- [x] **F02.01** UCI Online Retail II kaynağını indir; kaynak URL, atıf, lisans bilgisi, indirme zamanı ve SHA-256 kaydet.
- [x] **F02.02** Workbook sheet adlarını, kolonlarını, toplam satırları, gerçek min/max tarihlerini ve eksik alanları raporla.
- [x] **F02.03** `Invoice/InvoiceNo`, `Price/UnitPrice`, `Customer ID/CustomerID` alias'larını tek şemaya çevir.
- [x] **F02.04** Her kayda kaynak sheet ve fiziksel satır numarası ekle; temizleme sonrası yeniden numaralandırıp izi kaybetme.
- [x] **F02.05** İptal fatura kodu, pozitif olmayan miktar ve fiyat dışlamalarını uygula; birden fazla koşula uyan satırlar için tek birincil dışlama nedeni ve gerekirse ek bayraklar kullan.
- [x] **F02.06** Bozuk tarih veya eksik zorunlu ürün kimliğinde hazırlamayı durdur; sessizce atlama.
- [x] **F02.07** Eksik müşteri/ülke kimliğini null bırak; `0`, `UnknownCustomer123` gibi gerçekmiş görünen kimlik üretme.
- [x] **F02.08** Müşteri kimliğinde Excel'in sayısal gösterimini güvenli dönüştür; `.0` düzeltmesini sadece doğrulanmış kimliklere uygula.
- [x] **F02.09** Geliri decimal ile hesapla; workbook float temsili, fiyat hassasiyeti ve canonical metin yazımını test et.
- [x] **F02.10** Sabit kolon sırası, tarih gösterimi, decimal yazımı, satır sırası ve UTF-8 ile tekrar üretilebilir CSV çıkar.
- [x] **F02.11** `ham satır = canonical satır + dışlanan satır` denklemini doğrula; hazırlama başarısızsa bunu ayrı sonuç olarak belirt.
- [x] **F02.12** Aralık 2009–Kasım 2011 tam ay varsayımını sheet sürekliliği ve kaynak kapsamıyla denetle; Aralık 2011'i kısmi ay olarak işaretle.
- [x] **F02.13** Aynı workbook + aynı policy ile iki çalıştırmanın aynı canonical hash'i verdiğini göster.
- [x] **F02.14** Küçük deterministik test verisi ile tam kaynak verisini ayır; büyük veriyi depoya gömmek yerine yeniden hazırlama komutunu belgele.

**Kabul:** Adapter'ın hangi satırı neden dışladığı izlenebiliyor; sayımlar dengeli; kimlikler korunuyor; aynı girdi aynı canonical dosyayı üretiyor. Kaynak satır sayısını temiz veri sayısı diye sunmuyoruz.

UCI'nin kaynak sayfası veri dönemini, alanları ve atıf gerektiren CC BY 4.0 lisans bilgisini listeler. İndirilen gerçek dosyanın profili yine ayrıca yapılmalıdır. [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii)

### F03 — Veritabanı, migration ve güvenilir CSV aktarımı

**Sorumlu:** Koray; validator/adapter entegrasyonu Görkem. **Ön koşul:** F01, F00 schema; gerçek veri denemesi için F02. **Çıktı:** Kalıcı import akışı.

- [x] **F03.01** Dataset, ImportAttempt, Sale, TrainingRun, ModelVersion, Evaluation, ForecastRun ve ForecastPoint migration'larını yaz.
- [x] **F03.02** UUID, FK, NOT NULL, CHECK ve UNIQUE kurallarını tanımla; para için decimal/numeric kullan.
- [x] **F03.03** Kaynak hash'i/policy sürümü ve dataset kimliğini ilişkilendir; kanonik snapshot'ı değişmez kabul et.
- [x] **F03.04** `UNIQUE(dataset_id, source_sheet, source_row)` koy; aynı görünen farklı kaynak satırlarını koru.
- [x] **F03.05** Dosya boyutu, encoding, CSV formatı, başlıklar, satır tipleri ve bütün alan kurallarını doğrula.
- [x] **F03.06** Önce bütün dosyayı doğrula; tek geçersiz satır varsa hiçbir Sale commit etme. Büyük dosyada chunk okuma/staging kullanılabilir; chunk başına kalıcı kısmi satış commit'i yapılamaz.
- [x] **F03.07** Başarısız denemenin ImportAttempt kaydını koru; satış transaction rollback'i hata raporunu da yok etmesin.
- [x] **F03.08** Hata başına canonical satır, alan ve kod üret; varsa kaynak sheet/satırını ekle. Büyük hata listelerini sınırlı yanıt/sayfalama ile sun, toplam hata sayısını kaybetme.
- [x] **F03.09** Başarılı import'ta Dataset ve bütün Sale kayıtlarını atomik kaydet; DB hatasında ikisini birlikte geri al.
- [x] **F03.10** Hash/idempotency constraint ile ardışık ve eşzamanlı tekrar yüklemeyi engelle. Aynı anahtar farklı içerikle kullanılırsa conflict ver.
- [x] **F03.11** Import özetinde toplam, geçerli, hatalı ve gerçekten yazılan satırları ayır. Ret halinde geçerli satır olsa bile `committed_count=0` göster.
- [x] **F03.12** Eski dataset'i yeni yükleme ile değiştirme; farklı snapshot'lar ayrı dataset olsun. İlk sürümde append/merge yapma.
- [x] **F03.13** SDD'deki tarih/ürün/müşteri/ülke ve run sorgu indekslerini ekle; gereksiz indeksleri ölçmeden çoğaltma.
- [x] **F03.14** Migration'ı boş DB'de ve önceki şemadan yükseltmede dene; T01/T02 testlerini çalıştır.

**Kabul:** Geçerli CSV bütün kayıtları yazıyor; tek hatalı satır sıfır satış yazıyor; aynı dosyanın iki eşzamanlı gönderimi iki kez sayılmıyor; DB kesintisi yarım dataset bırakmıyor.

### F04 — Aylık seri, uygunluk, tarihsel analiz

**Sorumlu:** Görkem; sorgu API'si Koray. **Ön koşul:** F02; DB entegrasyonu için F03. **Çıktı:** Ortak aylık seri servisi ve EDA raporu.

- [x] **F04.01** Şirket, ülke, ürün ve müşteri için tek aggregation arayüzü yaz; scope'lara göre aynı iş kurallarını kullan.
- [x] **F04.02** Aylık toplamı elle hesaplanmış fixture ile denetle; revenue ve quantity'yi karıştırma.
- [x] **F04.03** Kaynak takvim ayını koru; tarihleri UTC'ye çevirerek ay sınırından yanlış aya taşıma. Run zamanı UTC olabilir, satış ayı ayrı kavramdır.
- [x] **F04.04** Verified coverage içinde sıfır satış ayı ile kapsamı bilinmeyen ayı ayır; bilinmeyeni otomatik sıfırlama.
- [x] **F04.05** İlk gözlem öncesini satışsız geçmiş kabul etme; ilk gözlemden cutoff'a kadar uygunluk ölç.
- [x] **F04.06** Cutoff'ta en az 12 kapsanan ay ve en az 6 sıfırdan farklı ay kuralını uygula; ret nedenlerini kodla.
- [x] **F04.07** Eksik müşteri/ülke için historical unknown bucket üret; named forecast seçiminde bu bucket'ı kapat.
- [x] **F04.08** Şirket toplamıyla müşteri toplamı farkının eksik kimliklerden kaynaklanabileceğini coverage alanlarıyla göster.
- [x] **F04.09** Kısmi Aralık 2011'i tarihsel görünümde etiketle, eğitim/skor serilerinden çıkar.
- [x] **F04.10** Aylık grafik, hareketli ortalama, ay bazında dağılım, sıfır satış oranları ve seri uzunluklarını raporla; iki yıllık kayıttan güçlü mevsimsellik iddiası üretme.
- [x] **F04.11** Geliştirme cutoff'unda scope başına uygun entity ve feature satırı sayılarını çıkar; XGBoost yapılabilirliğini erken karara bağla.
- [x] **F04.12** Tarihsel sorgu filtreleri, geçersiz aralık, boş sonuç, eksik boyut ve bilinmeyen entity durumlarını API üzerinden ayır.
- [x] **F04.13** Tarihsel analiz ile model için öğrenilen dönüşümleri ayır; tüm dönem EDA'sını test sonucuna göre ayar değiştirme gerekçesi olarak kullanma.

**Kabul:** SQL/API ve bağımsız fixture hesapları aynı aylık toplamı veriyor; uygunluk cutoff sonrası veriden etkilenmiyor; T03 ve ilgili T04 kontrolleri geçiyor.

### F05 — Baseline, deney bölümleri ve metrikler

**Sorumlu:** Görkem. **Ön koşul:** F04. **Çıktı:** Tekrarlanabilir baseline değerlendirmesi.

- [x] **F05.01** Ortak model arayüzünü tanımla: eğitim, belirli ufukta tahmin, metadata ve serialize/load.
- [x] **F05.02** Naive için son aylık değeri ileri taşı; horizon ve tarih üretimini model değerlerinden ayır.
- [x] **F05.03** Seasonal naive için 12 ay önceki dönemi kullan; 12 aydan uzun gap durumunda recursive devamı uygula.
- [x] **F05.04** SDD'deki geliştirme, validation, test ve final refit pencerelerini konfigürasyondan uygula.
- [x] **F05.05** Validation'da altı adımı gerçek değerleri geri beslemeden üret; baseline'ları aynı entity-month gözlemlerinde karşılaştır.
- [x] **F05.06** MAE/RMSE'yi elle hesaplanan örnekle doğrula; tek bir sıfır actual varsa ilgili MAPE agregasyonunu null ve gerekçeli yap.
- [x] **F05.07** Naive/seasonal naive seçiminde validation MAE'yi kullan; eşitlikte seasonal naive seç.
- [x] **F05.08** Tahmin kayıtlarına entity, hedef ay, origin, horizon adımı ve partition ekle.
- [x] **F05.09** Test çalıştırmasını ayrı komuta/iş aşamasına ayır; final XGBoost seçiminden önce gerçek bağımsız test sonucunu model ayarı için açma.
- [x] **F05.10** Küçük fixture üzerinde 12 aylık tahmin, yeniden yükleme ve metrik testlerini tamamla.

**Kabul:** Baseline çıktıları ve metrikler elle bulunan değerlerle aynı; zaman aralıkları sabit; held-out actual değişikliği forecast değerlerini değiştirmiyor. İlk uçtan uca demoda fixture/validation kullanılabilir; bağımsız test kapısı F09'da açılır.

### F06 — Kalıcı iş yürütme ve model kayıtları

**Sorumlu:** Koray; model arayüzü Görkem. **Ön koşul:** F03; hesaplama entegrasyonu için F05. **Çıktı:** Güvenilir worker.

- [x] **F06.01** TrainingRun/ForecastRun için `Pending → Processing → Completed | Failed` geçişlerini merkezi tanımla.
- [x] **F06.02** API önce Pending kaydını commit etsin, sonra 202 + run ID dönsün; DB yazılamadıysa kabul edildi deme.
- [x] **F06.03** Worker'ın işi atomik claim etmesini uygula; seçim ve Processing güncellemesi aynı kısa transaction'da olsun.
- [x] **F06.04** `FOR UPDATE SKIP LOCKED` veya eşdeğer atomik claim kullan; eğitim boyunca DB row lock tutma.
- [x] **F06.05** Attempt ID, worker ID, claimed/heartbeat zamanı ve hata kodu ekle; eski worker'ın yeni attempt sonucunu ezmesini engelle.
- [x] **F06.06** İlk sürüm recovery kuralını basit tut: süresi dolmuş Processing attempt Failed olur; yeniden deneme yeni attempt/run ile yapılır. Canlı işi yanlışlıkla devralma.
- [x] **F06.07** CPU thread sayısını ve worker concurrency'yi sınırla; ilk demoda bir aktif ağır eğitim yeterlidir.
- [x] **F06.08** Modeli geçici dosyaya yaz, checksum hesapla, final path'e atomik taşı; sonra model metadata'sını yayınla.
- [x] **F06.09** DB ile dosya sistemi arasında tek transaction olmadığını ele al: metadata commit'i başarısızsa orphan artifact temizleme/uzlaştırma yolu olsun; eksik dosyalı model kullanılmasın.
- [x] **F06.10** Tahmin noktalarını ve Completed durumunu tek transaction'da commit et; failed/pending run tam sonuç gibi sunulmasın.
- [x] **F06.11** Model yüklemeden checksum ve uyumluluk kontrolü yap; kullanıcıdan rastgele serialize model dosyası kabul etme.
- [x] **F06.12** Training sonucunda aday değerlendirmelerini, seçilmiş yöntemi ve final refit modelini ayrı metadata ile ilişkilendir.
- [x] **F06.13** İki worker, crash-before-publish, stale heartbeat ve checksum mismatch testlerini çalıştır.

**Kabul:** Tek işi tek aktif attempt tamamlıyor; worker çökünce run sonsuza kadar Processing kalmıyor; yarım model ve yarım tahmin Completed görünmüyor.

PostgreSQL belgeleri `SKIP LOCKED` kullanımını kuyruk benzeri tablolarda kilit çakışmasını azaltma seçeneği olarak açıklar; genel veri sorgularına yayılmamalıdır. [PostgreSQL SELECT locking clause](https://www.postgresql.org/docs/current/sql-select.html)

### F07 — İlk uçtan uca çalışan şirket tahmini

**Sorumlu:** Tüm ekip. **Ön koşul:** F03, F05, F06; F10 temel sayfalar. **Çıktı:** M2 demosu.

- [x] **F07.01** Küçük, yeterli aylık geçmişi olan fixture'ı UI/API üzerinden yükle.
- [x] **F07.02** Veri özetini ve aylık şirket geçmişini DB'den göster.
- [x] **F07.03** Baseline eğitimini POST ile başlat; run durumunu ID ile sorgula.
- [x] **F07.04** Uygun model sürümü ile şirket forecast-run oluştur; 12 hedef ayı üret.
- [x] **F07.05** Kaydedilen tahmini chart ve tabloda göster; dataset/model/run kimlikleri görünür olsun.
- [x] **F07.06** Sayfayı yenile ve aynı run URL'sini aç; aynı değerler gelsin.
- [x] **F07.07** API/worker yeniden başlayınca eski forecast'u GET ile tekrar aç; yeni eğitim oluşmasın.
- [x] **F07.08** Geçersiz CSV, eksik model ve bulunmayan run yollarını aynı demoda göster.
- [x] **F07.09** Bu dikey akışı tek bir otomatik entegrasyon/E2E testiyle koru.

**Kabul:** Hiçbir adım notebook'tan elle veri kopyalamayı, DB'ye elle insert yapmayı veya frontend'e statik sonuç yazmayı gerektirmiyor. Ara sürümün fixture/baseline niteliği açık.

### F08 — Dört seviye, uygunluk ve mali yıl

**Sorumlu:** Görkem + Koray; ekran entegrasyonu Elif. **Ön koşul:** F07, F04 uygunluk. **Çıktı:** Çok seviyeli forecast servisleri.

- [x] **F08.01** Şirket için entity=null; diğer scope'lar için bilinen entity zorunluluğunu doğrula.
- [x] **F08.02** Dataset-scoped ürün, müşteri ve ülke listeleri üret; arama/sayfalama ekle.
- [x] **F08.03** Desteklenmeyen boyut, unknown entity, yetersiz geçmiş ve model yok durumlarını ayrı kodlarla dön.
- [x] **F08.04** Dataset/scope/target/model eşleşmesini hem gönderimde hem worker çalıştırırken kontrol et.
- [x] **F08.05** Revenue için eğitilmiş modeli quantity isteğinde kullanmayı engelle.
- [x] **F08.06** Model fit cutoff'undan sonraki ayı ve fiscal start'ı takvim bazında hesapla; 365 gün ekleyerek mali yıl üretme.
- [x] **F08.07** Varsayılan gerçek veri demo penceresini Aralık 2011–Kasım 2012 yap; fit sonu Kasım 2011 olsun.
- [x] **F08.08** Daha ileri başlangıçta ara ayları recursive üret; yalnızca istenen 12 ayı ForecastPoint olarak döndür, toplam hesaplama ufkunu metadata'da tut.
- [x] **F08.09** Cutoff'a eşit/önceki mali başlangıcı reddet; çok ileri tarih için kaynak sınırı politikasını açık konfigüre et.
- [x] **F08.10** Tamamlanmış run'da tam 12 benzersiz, ardışık hedef ay ve sonlu, negatif olmayan değer koşulunu uygula.
- [x] **F08.11** Forecast listesinde filtre, sıralama, sayfalama, eski run seçimi ve boş durumları tamamla.
- [x] **F08.12** Şirket/ülke/ürün/müşteri tahminlerinin bağımsız görünümler olduğunu açıkla; üst üste toplayarak toplam üretme.
- [x] **F08.13** Her scope'ta uygun gerçek örnek, sparse örnek ve unknown entity testlerini çalıştır; gerçek veride uygun örnek yoksa bunu görünür raporla.

**Kabul:** UC-05–UC-09 akışları doğru çalışıyor; T06/T08 geçiyor. Eksik boyut için hayali seri oluşturulmuyor. Bir scope'un gerçek veriyle gösterilememesi varsa gerekçesi ve çözüm kararı açık kalıyor.

### F09 — XGBoost, kilitli seçim ve bağımsız test

**Sorumlu:** Görkem; kayıt/worker entegrasyonu Koray. **Ön koşul:** F04, F05; yayın için F06. **Çıktı:** Ölçülmüş model karşılaştırması ve final model sürümleri.

- [x] **F09.01** Geliştirme cutoff'unda kohortu dondur; en az 20 uygun entity ve en az 100 feature satırı şartını scope başına denetle.
- [x] **F09.02** Scope ve target başına ayrı pooled eğitim tablosu üret; şirket/ürün/müşteri toplamlarını aynı tabloya karıştırma.
- [x] **F09.03** Entity içinde lag 1/2/3, bir ay kaydırılmış önceki üç ay ortalaması, ay sin/cos özelliklerini üret.
- [x] **F09.04** Entity encoding'i yalnızca fit verisinde öğren; bilinmeyen kategori davranışını kaydet; target encoding kullanılıyorsa leakage riski doğurduğu için ayrı protokol olmadan ekleme.
- [x] **F09.05** Eksik ilk lag satırlarını at; gelecek bilgiyle doldurma. Aynı seri/tarih için duplicate feature satırı oluşmasın.
- [x] **F09.06** Dört sabit hyperparameter konfigürasyonunu çalıştır; seed ve thread sayısını kaydet.
- [x] **F09.07** Çok adımlı tahminde önceki tahmini history'ye ekle; sonraki lag/rolling değerini buradan üret.
- [x] **F09.08** Negatif sonuçları sıfıra kırpma kuralını validation, test ve inference'da aynı uygula.
- [x] **F09.09** Validation'da en iyi XGBoost'u seç; baseline'a göre en az %5 MAE azalması ve kötüleşmeyen RMSE şartıyla terfi ettir.
- [x] **F09.10** Aday ve baseline aynı entity-month kohortunda skorlansın; başarısız tahminleri karşılaştırmadan sessizce çıkarma.
- [x] **F09.11** Seçim metadata'sını değişmez kaydet; bağımsız testten önce yöntem, encoding, özellikler ve parametreleri kilitle.
- [x] **F09.12** Kilitli yöntemi 18 aylık geçmişle refit et; Haziran–Kasım 2011 testini bir kez değerlendir. Baseline karşılaştırmasını da aynı protokolle raporla.
- [x] **F09.13** Test başarısız veya baseline'dan kötü çıkarsa dürüstçe raporla; test sonucuna göre eski deneyi tekrar tune etme.
- [x] **F09.14** Seçili yöntemi 24 tam ayla demo için yeniden fit et; evaluation modelinden ayrı ModelVersion oluştur.
- [x] **F09.15** Tahmin satırları, agregasyon metrikleri, coverage, seed, kod revision'ı, kilit dosyası, fit pencereleri ve runtime'ı arşivle.
- [x] **F09.16** Aynı ortamda yeniden üretimi dene; sayısal toleransı koşudan önce tanımla ve raporla.
- [ ] **F09.17** Hiçbir scope ileri model için uygun değilse FR-07 engelini aç; veri/protokol değişikliğini danışman kararı olmadan sonuç varmış gibi kapatma.

**Kabul:** XGBoost deneyi gerçek veri üzerinde en az bir uygun scope'ta yürütülmüş veya açık bir gereksinim değişikliği alınmış; modelin seçilme/seçilmeme nedeni kayıtlı; leakage testi geçiyor; test sonucu tuning amacıyla kullanılmamış.

### F10 — React arayüzü ve gerçek API entegrasyonu

**Sorumlu:** Elif. **Ön koşul:** F00/F01; sayfalar ilgili backend hazır oldukça bağlanır. **Çıktı:** UC-01–UC-11 kapsamlı dashboard.

- [x] **F10.01** Ortak layout, navigasyon, aktif dataset alanı ve route'ları kur; 63 PDF sayfasını 63 ayrı React sayfasına dönüştürme.
- [x] **F10.02** API client, tipler, ortak error mapping ve request iptali mekanizmasını yaz.
- [x] **F10.03** Loading, empty, failed, unavailable ve completed durumları için ortak bileşenler oluştur.
- [x] **F10.04** CSV seçimi, yükleme, sonuç özeti ve satır hataları ekranını bağla; whole-file rejection metni görünür olsun.
- [x] **F10.05** History tarih/scope/entity/target filtrelerini API'ye bağla; hızlı filtre değişiminde eski response yeni seçimi ezmesin.
- [x] **F10.06** Eğitim formunda uygun yöntemleri ve deney dönemlerini göster; uygun olmayan SARIMA/XGBoost seçeneğini gerekçesiyle kapat.
- [x] **F10.07** Run polling uygula; Completed/Failed durumunda durdur; sayfadan çıkınca interval temizle; uydurma yüzde ilerleme gösterme.
- [x] **F10.08** Evaluation tablosunda validation ile test'i ayır; MAE/RMSE, MAPE gerekçesi, cohort ve seçim nedenini göster.
- [x] **F10.09** Forecast Explorer'da dört scope, entity araması, hedef ve mali yıl seçimini ortak bileşenlerle sun.
- [x] **F10.10** Grafik actual ve forecast'u renk, çizgi tipi ve açıklamayla ayırsın; tahmin başlangıcı, birim ve kısmi ay işareti görünsün.
- [x] **F10.11** Grafikle aynı veriyi erişilebilir tabloda göster; yıllık tahmin toplamını dönen 12 noktadan hesapla.
- [x] **F10.12** Karşılaştırılabilir aynı uzunlukta dönem yoksa büyüme KPI'ını hesaplama; sıfır geçmiş toplamında yüzdeyi null/gerekçeli göster.
- [x] **F10.13** Saved Forecasts ve kalıcı run detail URL'lerini bağla; eski run yerine en sonuncuyu sessizce getirme.
- [x] **F10.14** Dataset değiştiğinde önceki model/entity seçimlerini geçersiz kıl; dataset'ler arası sonuç karışmasını engelle.
- [x] **F10.15** Klavye navigasyonu, form label'ları, okunur hata metinleri ve dar ekran davranışını kontrol et.
- [x] **F10.16** Mock-up'taki P001/C001, örnek puanlar, sabit tarihler ve sahte başarı mesajlarını canlı akıştan çıkar.
- [x] **F10.17** Fixture tabanlı UI testlerinden gerçek API ile UC walkthrough'a geç; ekran görüntülerini kanıta bağla.

**Kabul:** Kullanıcı upload, history, training, evaluation, forecast ve saved-run akışlarını arayüzden tamamlıyor; boş ve hata durumları ayrı; ekran kimlik/tarih/birimleri backend ile tutarlı.

### F11 — Entegrasyon, hata kurtarma ve performans

**Sorumlu:** Tüm ekip. **Ön koşul:** F08/F09/F10 temel entegrasyon. **Çıktı:** T01–T12 raporu, açık hata listesi.

- [x] **F11.01** Bölüm 11'deki her testi sahibi, fixture hash'i, beklenen/gerçek sonuç ve log bağlantısıyla kaydet.
- [x] **F11.02** Tam kaynak verisini import et; süre, bellek, kabul/dışlama sayıları ve dataset hash'ini ölç.
- [x] **F11.03** Eğitim devam ederken history ve saved forecast GET isteklerini çalıştır.
- [x] **F11.04** Belgelenmiş demo bilgisayarında 10 ısınma + 100 ölçülen saved-result GET yap; p95 hedefini kontrol et, başarısız istekleri saklama.
- [x] **F11.05** Yavaş sorgular için execution plan incele; önce sorgu/indeks düzelt, ölçüm gerekmeden cache ekleme.
- [x] **F11.06** Eşzamanlı import, iki worker, DB kesintisi ve artifact yokluğu senaryolarını gerçek PostgreSQL üzerinde çalıştır.
- [x] **F11.07** Oversized dosya, bozuk CSV, güvensiz dosya adı, geçersiz filtre, path traversal ve SQL parametre kullanımını denetle.
- [x] **F11.08** Loglarda ham müşteri satırı, şifre ve dosya içeriği bulunmadığını kontrol et; hata logları request/run ID içersin.
- [x] **F11.09** Tamamlanmış forecast'un yeni dataset import'u ve yeni model eğitimi sonrası değişmediğini doğrula.
- [x] **F11.10** Veri bozulması, leakage, kısmi Completed, çekirdek akışı engelleyen hata varsa release'i durdur.

**Kabul:** Must davranışlarını bozan açık hata yok; performans sonucu makine/veri/concurrency bağlamıyla kayıtlı. Ölçülmeyen özellik için başarılı test iddiası yok.

### F12 — Paketleme, yedekleme ve demo

**Sorumlu:** Koray; tüm ekip doğrular. **Ön koşul:** F11. **Çıktı:** Teslime aday sürüm.

- [x] **F12.01** Compose production/demo profilini hazırla; DB ve worker dışarı açık port yayınlamasın.
- [x] **F12.02** Uygulama portlarını varsayılan localhost'a bağla; auth olmayan demoyu herkese açık servis olarak sunma.
- [x] **F12.03** Migration'ı kontrollü tek başlangıç işi olarak çalıştır; API ve worker aynı anda migration yarışı yapmasın.
- [x] **F12.04** Veri/model volume'larını yeniden başlatmalarda koru; normal başlatma komutu reset/silme yapmasın.
- [x] **F12.05** DB ve model volume'u için eşleşen backup manifesti üret; snapshot sırasında yazıları durdur veya tutarlılığı sağlayan prosedür uygula.
- [x] **F12.06** Boş test ortamına geri yükle; eski run, model checksum ve sonuçların korunduğunu göster.
- [ ] **F12.07** README üzerinden farklı ekip üyesine temiz kurulum yaptır; yerel mutlak yol ve notebook bağımlılıklarını gider.
- [x] **F12.08** Veri indirme ve tam eğitim uzun sürerse önceden hazırlanmış demo snapshot'ını ayrı seçenek olarak belgele; bu sonuçların hash/deney kaydını koru.
- [ ] **F12.09** 8–10 dakikalık demo akışını prova et: geçerli yükleme, hatalı yükleme, geçmiş, eğitim durumu, dört scope, sparse müşteri, kayıtlı sonuç.
- [x] **F12.10** Ağ gerekmeyen yerel demo hazırlığı, servis kontrol listesi ve hata durumunda geri dönüş adımlarını yaz.
- [x] **F12.11** Release etiketi, kaynak revision'ı, dependency lock ve kanıt dizinini eşleştir.

**Kabul:** Yeni ortamda kurulum ve backup restore çalışıyor; demo veri kaybı olmadan tekrar edilebiliyor; T12 kanıtı hazır.

### F13 — Final rapor, diyagramlar ve teslim

**Sorumlu:** Tüm ekip. **Ön koşul:** İskelet ilk haftadan açılır; sonuçlar F09/F11/F12 sonrası tamamlanır.

- [x] **F13.01** Rapor iskeletini erken aç: problem, gereksinimler, mimari, veri, yöntem, deney, uygulama, test, sonuç, sınırlamalar.
- [x] **F13.02** Veri dışlama kararları, gerçek sayımlar, coverage ve tarih pencerelerini manifestten aktar.
- [x] **F13.03** Baseline ve gelişmiş model sonuçlarını aynı cohort tablosunda ver; validation/test/demonstration ayrımını koru.
- [x] **F13.04** Altı aylık testin yıllık doğruluğu kanıtlamadığını ve müşteri/country kapsam sınırlamalarını yaz.
- [x] **F13.05** UML/ER/API şemasını gerçek uygulamayla karşılaştır; worker, provenance ve entity alanlarında sapma bırakma.
- [x] **F13.06** FR/UC/test kanıt tablosunu tamamla; uygulanmayan Could özelliklerini future work olarak ayır.
- [x] **F13.07** Kurulum ve kullanıcı kılavuzuna gerçek ekranlar ve gerçek API örnekleri ekle.
- [x] **F13.08** Kaynak atıfları, veri lisansı ve kullanılan araç/kütüphane listesini denetle.
- [x] **F13.09** Poster ve sunumda yalnızca ölçülmüş sonuçlar kullan; mock-up skorlarını kaldır.
- [ ] **F13.10** Her ekip üyesi veri → model → API → DB → UI akışını ve hata kurtarmayı açıklayabilsin.
- [x] **F13.11** Teslim arşivini açıp doğrula; kaynak, README, lock dosyaları, migration, test, deney konfigürasyonu ve gerekli belgelerin varlığını kontrol et.

**Kabul:** Teslim paketi release sürümünü yeniden kurduruyor ve rapordaki her sayısal iddia kayıtlı deney/test kanıtına dayanıyor.

## 7. Veri sözleşmesi

### 7.1 Canonical CSV v1 önerisi

Kesin kolon adları F00'da sabitlenecek; aşağıdaki öneri SDD alanlarının uygulanabilir karşılığıdır.

| Alan | Tür | Kural |
|---|---|---|
| `sale_date` | ISO tarih/timestamp | Kaynak takvim tarihi korunur; parser formatı açık |
| `invoice_no` | String | Kaynak fatura kimliği; adapter iptali burada denetler |
| `product_id` | String | Boş olamaz; sayıya dönüştürülmez |
| `customer_id` | Nullable string | Eksik olabilir; şirket/ürün geçmişi için satır atılmaz |
| `country` | Nullable string | Kaynak ülke etiketi; uydurma region eşlemesi yok |
| `quantity` | Pozitif tamsayı | İşlem satırında sıfır/negatif kabul edilmez |
| `unit_price` | Pozitif decimal | GBP; hassasiyet politikası sürümlü |
| `revenue` | Pozitif decimal | Quantity × unit_price ile aynı politika altında eşleşir |
| `source_sheet` | String | UCI için gerçek sheet; genel CSV için tanımlı kaynak etiketi |
| `source_row` | Pozitif tamsayı | Sheet içindeki fiziksel satır; dataset içinde tekrar etmez |
| `description` | Opsiyonel string | Görüntüleme metadata'sı; model özelliği değil |

Metadata alanları: raw/canonical hash, kaynak URL/atıf/lisans, adapter/policy sürümü, currency, date convention, coverage bilgisi ve exclusion manifest referansı. Bunlar CSV kolonları olarak her satırda tekrarlanmak zorunda değildir; multipart metadata veya kayıtlı dataset policy üzerinden taşınabilir. Genel CSV için UCI kaynağı varmış gibi metadata üretilmez.

### 7.2 Sayım ve tekrar yükleme kuralları

1. Kaynak adapter dışlaması ile uygulama validasyonu farklı adımlardır.
2. Kaynakta iptal/iade gibi kapsam dışı satırların manifestle dışlanması, canonical CSV'de hatalı satırları sessizce kabul etme hakkı vermez.
3. Aynı görünümlü iki fiziksel kaynak satırı meşru olabilir; bütün kolonları eşit diye otomatik dedup yapılmaz.
4. Aynı dataset hash'i veya aynı kaynak anahtarıyla replay çift satış oluşturmamalıdır.
5. Ret halinde `valid_count > 0` olabilir ama `committed_count = 0` olmalıdır; kullanıcıya “kabul edildi” sayısı yanlış verilmemelidir.
6. Para hesapları DB/import'ta decimal kalır. ML için float dönüşümü açık sınırda yapılır; grafik yuvarlaması saklanan değeri değiştirmez.
7. Aynı hedefin şirket/ürün/ülke/müşteri görünümü ayrı analitik gruplamalardır. Bağımsız forecast toplamlarının şirket forecast'una eşitliği bu sürümde taahhüt edilmez.

### 7.3 Veritabanında kritik ilişkiler

| Entity | Kritik ilişki / kontrol |
|---|---|
| Dataset | Snapshot kimliği, hash, politika ve coverage değişmez |
| ImportAttempt | Başarısızsa dataset FK boş olabilir; hata özeti yine saklanır |
| Sale | Dataset FK, pozitif değerler, benzersiz kaynak satırı |
| TrainingRun | Dataset, target/scope, split, cohort ve ortam sürümleri |
| ModelVersion | Tek TrainingRun; fit penceresi, artifact checksum ve seçim nedeni |
| Evaluation | Model, partition, origin/horizon, ölçülen metrikler ve tahmin dosyası |
| ForecastRun | Modelden gelen dataset/scope/target ile istek tutarlı |
| ForecastPoint | `UNIQUE(run_id, target_month)`; Completed için tam 12 nokta |

Tam 12 satır koşulu yalnızca basit satır CHECK constraint'iyle sağlanamaz; finalize transaction'ında servis/repository invariant'ı olarak doğrulanmalı ve entegrasyon testine bağlanmalıdır. FK tek başına modelin dataset'iyle run dataset'inin aynı olduğunu da garanti etmez; ilişki boyunca uyumluluk denetimi gerekir.

## 8. API sözleşmesi

### 8.1 SDD temel endpoint'leri

| Metot ve yol | Davranış | Önemli yanıt |
|---|---|---|
| `POST /api/v1/datasets/import` | Multipart canonical CSV ve policy/metadata | 201 başarılı; 422 validasyon; 409 tekrar |
| `GET /api/v1/imports/{id}` | Özet, hata bulguları, dataset referansı | 200 / 404 / 503 |
| `GET /api/v1/datasets/{id}/sales` | Aylık actual, filtreler ve coverage | 200; geçersiz filtre 400; dataset yok 404 |
| `POST /api/v1/training-runs` | Kalıcı eğitim işi oluşturur | 202 + training ID; uygunsuz istek 422 |
| `GET /api/v1/training-runs/{id}` | Durum, aşama, sonuç/reason | 200 / 404 |
| `GET /api/v1/models/{id}/evaluation` | Model ve partition bazlı ölçümler | 200 / 404 |
| `POST /api/v1/forecast-runs` | Uygun modelle tahmin işi oluşturur | 202; 422 / 409 |
| `GET /api/v1/forecast-runs/{id}` | Durum ve tamamlandıysa orijinal noktalar | 200 / 404 |
| `GET /api/v1/forecast-runs` | Tamamlanmış run listesi ve filtreler | 200; eşleşme yoksa boş liste |

### 8.2 Arayüz için tamamlayıcı endpoint önerileri

SDD tablosunda detaylandırılmamış fakat gerçek seçim ekranları için gerekli kaynaklar:

- `GET /api/v1/datasets`: Aktif dataset seçimi için liste.
- `GET /api/v1/datasets/{id}`: Coverage, desteklenen boyutlar, target/currency ve policy.
- `GET /api/v1/datasets/{id}/entities?scope=product&query=...`: Aramalı ve sayfalı entity seçimi.
- `GET /api/v1/models?dataset_id=...&scope=...&target=...`: Uyumlu model sürümleri.
- `GET /api/v1/datasets/{id}/eligibility?...`: Eğitim/forecast için uygunluk ve ret nedenleri; ayrı endpoint yerine metadata içine alınması F00'da kararlaştırılabilir.
- `/health/live` ve `/health/ready`: Operasyonel kontroller; iş endpoint'lerinden ayrı.

### 8.3 İstek ve hata kuralları

Forecast isteği için önerilen alanlar: `dataset_id`, `model_id`, `scope`, `entity_id`, `target`, `fiscal_start`. `fiscal_start` ayın ilk günü olacak. Dönen run'da `fit_end`, `returned_horizon=12`, `total_horizon`, `currency`, `created_at` ve provenance bulunacak.

```json
{
  "error": {
    "code": "InsufficientHistory",
    "message": "Seçilen seri tahmin için yeterli geçmişe sahip değil.",
    "details": {
      "required_months": 12,
      "available_months": 11
    }
  },
  "request_id": "<request-id>"
}
```

Bu JSON yalnızca sözleşme örneğidir. Ana kodlar: `ValidationFailure`, `DuplicateImport`, `UnsupportedDimension`, `UnknownEntity`, `InsufficientHistory`, `MissingModel`, `IncompatibleModel`, `InvalidFiscalStart`, `ArtifactIntegrityFailure`, `StorageFailure`.

Pending/Processing GET yanıtı `status` ve metadata içerir; sonuç varmış gibi boş grafikte sıfır tahmin çizilmez. Failed yanıtı reason içerir. Completed aynı run için aynı noktaları döndürür. Bulunamayan run 404, DB arızası 503, başarılı ama eşleşmesiz liste 200/boş liste olmalıdır.

Listelerde stabil sıralama ve sayfalama; history sorgusunda açık dahil/hariç tarih sınırları; bütün kimliklerde dataset sınırı uygulanacak. OpenAPI şeması ile frontend tipleri aynı sözleşmeyi izleyecek.

## 9. Model ve değerlendirme protokolü

Bu bölüm güncel SDD 4.4–4.5'in uygulama özeti olup ölçülmüş sonuç içermez.

### 9.1 Sabit dönemler

| Aşama | Fit için kullanılabilir aylar | Tahmin/değerlendirme |
|---|---|---|
| Geliştirme fit | Aralık 2009–Kasım 2010, 12 ay | Adayları bu geçmişle eğit |
| Validation | Aynı 12 aylık fit | Aralık 2010–Mayıs 2011, 6 recursive adım |
| Bağımsız test | Kilitli konfigürasyonla Aralık 2009–Mayıs 2011, 18 ay | Haziran–Kasım 2011, 6 recursive adım |
| Demo refit | Aralık 2009–Kasım 2011, 24 tam ay | Aralık 2011–Kasım 2012, 12 aylık tahmin |

Aralık 2011 kısmi actual değerleri eğitim/teste alınmayacak ve tam aylık demo doğruluğu kanıtı olarak kullanılmayacak. İstenen mali yıl daha ileri başlıyorsa aradaki aylar tahminle doldurulur; gerçek gelecek değerler kullanılamaz.

### 9.2 Uygunluk ve algoritma seçimi

- Seri uygunluğu: cutoff'a kadar ilk gözlemden beri en az 12 kapsanan ay, en az 6 sıfırdan farklı ay.
- Deney kohortu: geliştirme cutoff'unda sabitlenir; validation/testte yeni ortaya çıkan entity'ler kapsama dışı sayılır ve raporlanır.
- Company: tek seri olduğundan bu referans tasarımda baseline kullanılır.
- Pooled XGBoost: scope/target başına en az 20 uygun seri ve 100 feature satırı.
- SARIMA: tasarımdaki 36 tam eğitim ayı şartı sağlanmadığı için ilk referans deneyinde çalıştırılmaz.
- Model seçimi: baseline'lar arasında düşük validation MAE, eşitlikte seasonal naive. XGBoost için baseline MAE'ye göre en az %5 iyileşme ve baseline'dan büyük olmayan RMSE.
- Baseline MAE sıfırsa baseline korunur. %5 bir proje karar eşiğidir, elde edilmiş başarı değildir.

### 9.3 XGBoost konfigürasyonu

| Parametre | Değer |
|---|---|
| `max_depth` | 2 veya 3 |
| `n_estimators` | 50 veya 100 |
| `learning_rate` | 0.05 |
| `objective` | `reg:squarederror` |
| `subsample` / `colsample_bytree` | 1 / 1 |
| `random_state` | 42 |
| Thread sayısı | Demo donanımına göre açık, sınırlı değer |

Bu grid SDD kararıdır. Uygulamada `XGBRegressor` parametreleri kilitlenen sürümün resmi API'siyle doğrulanacaktır. [XGBoost Python API](https://xgboost.readthedocs.io/en/stable/python/python_api.html)

### 9.4 Leakage önleme kontrol listesi

- [ ] Tüm entity'lerde aynı takvim cutoff'u kullanılıyor.
- [ ] Kohort seçimi sadece cutoff öncesindeki bilgiye dayanıyor.
- [ ] Lag/rolling aynı entity içinde ve geçmişten hesaplanıyor.
- [ ] Encoding yalnızca fit verisiyle öğreniliyor.
- [ ] Validation/test ufkunda gerçek hedefler recursive feature geçmişine eklenmiyor.
- [ ] Holdout'ta bulunan future actual'ları değiştirince o origin'den üretilen tahmin değişmiyor; yalnız skor değişebilir.
- [ ] Held-out sonuçtan sonra grid, özellik veya seçim kuralı değiştirilip aynı test “bağımsız” diye sunulmuyor.
- [ ] Kısmi ay, bilinmeyen coverage ve yeni entity'ler açık politikayla ele alınıyor.

### 9.5 Raporlanacak sonuçlar

MAE, RMSE, koşullu MAPE; scope genelinde entity-month ağırlıklı ölçümler; entity başına ölçümler; entity MAE ortalaması; ufuk adımı bazlı hata; uygun/elenen entity sayısı; skorlanan gözlem sayısı; sıfır actual sayısı; başarısız tahmin sayısı; baseline karşılaştırması; fit/tahmin süresi ve ortam bilgisi.

Bir entity'de MAPE tanımlı olması scope genelinde de tanımlı olduğu anlamına gelmez. Her agregasyon kendi actual kümesindeki sıfırları kontrol eder. “Accuracy = 100 − MAPE” gibi yanıltıcı tek başarı yüzdesi üretilmez.

## 10. Arayüz uygulama haritası

PDF'nin 63 sayfası çoğunlukla ortak ekranların farklı durumlarıdır. Uygulama ana ekranları ve doğrulanmış PDF sayfa grupları:

| Modül | Mock-up sayfaları | Uygulama karşılığı |
|---|---|---|
| Navigasyon ve ilk açılış | 1–6 | Ortak layout, boş dataset, forecast olmayan overview |
| Upload ve validasyon | 7–13 | Dosya seçme/onay, başarı, whole-file ret, müşteri ID'siz veri |
| History | 14–17 | Tarih filtresi, aylık grafik, boş eşleşme |
| Training | 18–22 | Konfigürasyon, Processing, Failed; SARIMA örnekleri güncellenecek |
| Evaluation | 23–28 | Scope/model karşılaştırmaları, baseline seçimi |
| Entity/target/model uygunluğu | 29–32 | Ürün/müşteri seçimi, hedef seçimi, model bulunmaması |
| Forecast yapılandırması | 33–39 | Dört scope ve sparse müşteri senaryosu |
| Forecast sonuçları | 40–45 | Chart, 12 aylık tablo, model/run metadata |
| Saved runs | 46–49 | Liste, filtre, hiç kayıt yok, eşleşen kayıt yok |
| Veri kısıtları | 50–63 | Yetersiz müşteri geçmişi ve customer boyutu olmayan dataset |

Mock-up'ın ekran düzeni korunabilir; eğitim tarihleri, SARIMA seçenekleri, şirket XGBoost örneği ve metrikler SDD/gerçek backend'e göre değişecek. Her ekranın loading, backend-error ve request retry davranışı ayrıca tanımlanacak; PDF'de görünmemesi bu durumların gereksiz olduğu anlamına gelmez.

## 11. Test ve kabul matrisi

### 11.1 SDD testlerinin uygulanması

| Test | Kontrol | Beklenen kanıt | Sorumlu |
|---|---|---|---|
| T01 | Geçerli CSV, bozuk tarih, iptal adapter'ı, eksik opsiyonel ID | Başarıda tam commit; ret halinde sıfır satış; manifest dengesi | Görkem + Koray |
| T02 | Aynı hash replay, meşru aynı görünümlü satırlar, DB rollback | Çift kayıt yok; farklı kaynak satırları korunur; atomik rollback | Koray |
| T03 | Dört scope toplamları, sıfır ay, kısmi ay | Elle hesaplanan decimal toplamlarla eşleşme | Görkem |
| T04 | Future actual değişikliği, lag/encoding/cohort cutoff'ları | Fit girdisi/kohort/tahmin değişmez; dönemler doğru | Görkem |
| T05 | Baseline, MAE/RMSE, sıfır actual, pooled eşikleri | Elle doğrulama; MAPE null; uygunsuz advanced skip nedeni | Görkem |
| T06 | Dört scope, unknown entity, 11 ay, fiscal gap | Geçerli durumda 12 benzersiz ay; hatalarda domain error | Görkem + Koray |
| T07 | İki worker, crash, bozuk checksum | Tek claim; kısmi Completed yok; recovery ve artifact ret | Koray |
| T08 | Saved run'u iki kez açma, boş liste, eğitim sırasında GET | Aynı sonuç; read eğitim başlatmaz; state'ler açık | Koray |
| T09 | UC-01–UC-11 kullanıcı yürüyüşü | Gerçek API'ye bağlı UI ve kimlik/tarih/birim tutarlılığı | Elif |
| T10 | Worker aktifken saved-result GET performansı | 10 warm-up sonrası 100 ölçümde p95 <3 s hedefi; donanım ve hata kaydı | Koray |
| T11 | Dosya/filtre/gizlilik/network kontrolleri | Boyut/tür retleri; güvenli yollar; ham müşteri logu yok; DB dışa kapalı | Koray + Elif |
| T12 | Temiz Compose, backup restore, yeniden üretim | Readiness, aynı saved run/checksum, tolerans içinde tahmin | Tüm ekip |

### 11.2 Gereksinim izlenebilirliği

| Gereksinim | İşler | Kabul |
|---|---|---|
| FR-01–03; UC-01/02 | F02/F03/F10 upload | T01/T02 |
| FR-04/05; UC-03 | F04/F10 history | T03/T09 |
| FR-06 | F04/F05/F09 | T04 |
| FR-07/08; UC-04 | F05/F06/F09 | T04/T05/T07 |
| FR-09/10; UC-05 | F07/F08 | T06 |
| FR-11; UC-06 | F08 country | T03/T06 |
| FR-12; UC-07 | F08 product | T03/T06 |
| FR-13; UC-08 | F08 customer | T03/T06 |
| FR-14/15; UC-09 | F03/F06/F08 | T07/T08 |
| FR-16; UC-10 | F10 | T09 |
| FR-17; UC-11 | F09/F10 | T05/T09 |
| FR-18 | F01/F11/F12/F13 | T01–T12 ve kurulum kaydı |
| FR-19/20 | İlk teslim dışı | Uygulanmış gibi gösterilmez |
| NFR-01 | F10 | T09 |
| NFR-02/10/11 | F03–F09 | T02/T04/T06/T07/T08 |
| NFR-03 | F11 | T10 |
| NFR-04/05/06/08/12 | F01/F03/F11/F12 | Contract testleri ve T12 |
| NFR-07/09 | F02/F11/F12 | Kaynak/atıf kaydı ve T11 |

### 11.3 Test fixture seti

`valid_small`, `invalid_date`, `missing_required_product`, `missing_customer`, `no_country`, `duplicate_source_key`, `identical_distinct_rows`, `zero_actual_month`, `unknown_coverage`, `partial_last_month`, `short_11_months`, `eligible_12_months`, `pool_19_entities`, `pool_20_entities`, `features_99_rows`, `features_100_rows`, `fiscal_gap`, `corrupt_artifact` senaryoları hazırlanacak.

Fixture'lar sentetik olabilir; amacı kuralları sınamaktır. Gerçek model başarısı sentetik fixture sonuçlarıyla raporlanmaz. Transaction/kilit/indeks davranışını doğrulayan testler gerçek PostgreSQL kullanır; SQLite bu testlerin yerine geçmez.

### 11.4 Kanıt kaydı şablonu

```text
Test ID:
FR/UC:
Kod revision'ı:
Dataset/fixture hash'i:
Ortam ve dependency lock:
Beklenen sonuç:
Gözlenen sonuç:
Pass/Fail:
Çalıştırma zamanı:
Log/rapor/ekran kanıtı:
Açık hata bağlantısı:
```

## 12. Takvim ve iş dağılımı

### 12.1 Takvim varsayımı

Plan başlangıcı 5 Kasım 2026'dır. RAD metnindeki **2 Ocak 2027 rapor/kaynak kod** ve **8 Ocak 2027 poster/slayt** tarihleri çalışma hedefi olarak alınmıştır. Bu klasörde güncel resmi ders duyurusunun kendisi bulunmadığından tarihlerin güncelliği doğrulanmış değildir; F00.02'de teyit edilecektir. Danışman demosu RAD'da 13. hafta/randevu olarak geçer, kesin tarih atanmaz.

Üç kişilik ekibin düzenli çalışacağı varsayılmıştır. Aşağıdaki süreler taahhüt değil planlama aralığıdır. İlk hafta sonunda gerçek hız ve ders/sınav yüküyle güncellenecek; kritik yol gecikirse opsiyonel özellikler çıkarılacak.

| Dönem | Ana sonuç | İlgili aşamalar | Hedef kapı |
|---|---|---|---|
| 5–8 Kasım | Kararlar, sözleşmeler, repo/ortam iskeleti | F00/F01 | M0 |
| 9–15 Kasım | Kaynak adapter, migration, canonical import, temel UI | F02/F03; F10 başlangıcı | Veri akışı hazır |
| 16–22 Kasım | Aylık toplamlar, baseline, worker, ilk şirket ekranı | F04/F05/F06/F07 | M1 ve M2 |
| 23–29 Kasım | Dört scope, uygunluk, feature pipeline ve validation adayları | F08/F09/F10 | Gerçek veri demo akışı |
| 30 Kasım–6 Aralık | Kilitli model seçimi, test/refit, evaluation ve saved-run UI | F09/F10 | M3'e hazırlık |
| 7–13 Aralık | Bütün çekirdek akışların entegrasyonu; UC kabulü | F08–F11 | M3 |
| 14–20 Aralık | Hata kurtarma, performans, temiz kurulum, restore | F11/F12 | M4 |
| 21–27 Aralık | Regresyon, danışman geri bildirimi, rapor sonuçları | F11–F13 | Release adayı |
| 28 Aralık–2 Ocak | Tampon, kaynak/rapor teslim kontrolü | F12/F13 | M5 kaynak/rapor |
| 3–8 Ocak | Poster, slayt, sunum provası | F13 | Sunum paketi |

RAD'ın 27 Kasım model ve 11 Aralık forecast/dashboard iç hedefleri bu takvimde yakın kontrol noktaları olarak korunur; kesin yetişme iddiası değildir. Gecikme görülürse son haftaya biriktirmeden danışmanla güncellenir.

### 12.2 İş yükü tahmini

Bir kişi-gün yaklaşık 6 odaklı çalışma saati varsayımıdır; ekip takvim günüyle aynı değildir. Aralıklar ilk uygulama içindir, F11'deki tam entegrasyon ayrıca planlanmıştır.

| İş paketi | Tahmini toplam kişi-gün |
|---|---:|
| F00–F01 kararlar ve altyapı | 5–8 |
| F02 kaynak/adapter | 3–5 |
| F03 veritabanı/import | 5–8 |
| F04–F05 seri/baseline | 5–8 |
| F06–F08 worker ve forecast | 7–11 |
| F09 gelişmiş model ve deney | 5–8 |
| F10 arayüz | 8–12 |
| F11–F12 doğrulama/paketleme | 6–9 |
| F13 rapor/sunum | 5–8 |
| **Toplam, tampon hariç** | **49–77** |

Bu yaklaşık 294–462 ekip saatidir. 8 haftaya yayılırsa kişi başına haftada yaklaşık 12–19 odaklı saat gerekir; %20 tamponla yaklaşık 15–23 saat. Ekip bundan az zaman ayırabiliyorsa hedef tarih/kapsam ilk haftada yeniden ele alınmalıdır. Kritik güvenilirlik işleri sırf takvim baskısıyla silinmez.

### 12.3 Sorumluluk ve erken entegrasyon noktaları

| Alan | Lider | İnceleme/entegrasyon |
|---|---|---|
| Kaynak veri, aggregation, model, metrik | Görkem | Koray veri erişimi; Elif grafik/coverage |
| API, DB, worker, migration, Docker | Koray | Görkem model sözleşmesi; Elif API tüketimi |
| React, ekran durumları, kullanılabilirlik | Elif | Koray API kontratı; Görkem metrik yorumları |
| Kabul, rapor, demo | Tüm ekip | Herkes başka bir katmanın akışını doğrular |

Entegrasyon teslimleri: canonical CSV örneği → API request/response fixture'ı → monthly-series DTO → model artifact/metadata sözleşmesi → forecast-run response → E2E demo. Her teslimin sürümü ve örnek payload'ı bulunacak.

## 13. İlk beş çalışma günü

Bu günler sabit takvim günü değil, ekibin ilk beş fiilî çalışma oturumudur.

### Gün 1 — Ortak zemin

- [ ] F00 kararlarını gözden geçir; teslim tarihini ve proje kapsamını kayda al.
- [ ] Canonical CSV örneği ve hata örneğini oluştur.
- [ ] Scope/target/error/status enum'larını yaz.
- [ ] Uygulama klasörünü ve README iskeletini kur.
- [ ] Gün sonunda herkes aynı şema ve ilk demo hedefi üzerinde anlaşmış olsun.

### Gün 2 — Çalışan altyapı ve kaynak profil

- [ ] Koray: PostgreSQL + FastAPI health ve ilk migration.
- [ ] Görkem: kaynak workbook manifesti ve ilk profil raporu.
- [ ] Elif: React layout, Upload ve History route'ları; sözleşme fixture'larıyla ekran durumları.
- [ ] Gün sonunda servisler çalışsın ve gerçek kaynak kolonları canonical sözleşmeyle karşılaştırılmış olsun.

### Gün 3 — İlk güvenilir kayıt

- [ ] Koray: Dataset/ImportAttempt/Sale ve küçük CSV import.
- [ ] Görkem: adapter dışlamaları, decimal revenue ve source-row provenance.
- [ ] Elif: Upload formu, başarısız import özeti ve satır hata tablosu.
- [ ] Gün sonunda geçerli fixture DB'ye yazılsın, hatalı fixture sıfır satış yazsın.

### Gün 4 — Geçmişi doğru gösterme

- [ ] Aylık şirket aggregation ve history endpoint'i.
- [ ] Sıfır ay/kısmi ay/unknown coverage fixture'ları.
- [ ] Gerçek API'den history chart ve tablo.
- [ ] Gün sonunda elle hesaplanan toplam ile ekrandaki toplam aynı olsun.

### Gün 5 — Baseline ve sonraki kapı

- [ ] Naive/seasonal naive birim testleri ve tahmin tarih üretimi.
- [ ] TrainingRun/ForecastRun durum sözleşmesi ve worker claim iskeleti.
- [ ] İlk E2E senaryosunun beklenen adımlarını yaz.
- [ ] İlerleme, açık risk ve gerçek iş hızıyla takvimi güncelle.
- [ ] Sonraki en küçük iş olarak F06/F07 bağlantısını seç; XGBoost tuning'e erken dağılma.

**Başlayacağımız ilk somut iş:** F00.03–F00.07'yi küçük sözleşme dosyalarına çevirmek ve F01 uygulama iskeletini kurmak. Gerçek uygulama kodu bu yol haritası hazırlanırken henüz oluşturulmadı.

## 14. Riskler ve kapsam kontrolü

| Risk | Erken sinyal | Yapılacak işlem | Sahip |
|---|---|---|---|
| Yanlış teslim tarihine göre ilerleme | Mayıs/Ocak planlarının karışması | İlk gün güncel ders duyurusu teyidi | Tüm ekip |
| Gelişmiş model için uygun cohort yok | F04'te 20 seri/100 satır altında kalma | Diğer gerçek scope'u incele; gerekirse danışmanla kaynak/protokol değişikliği | Görkem |
| Kısa geçmişten abartılı sonuç | 6 aylık testin yıllık doğruluk diye sunulması | Rapor ve UI'da horizon ayrımı | Görkem + Elif |
| Veri sızıntısı | Future actual değişince tahminin değişmesi | T04 başarısızsa model yayınını durdur | Görkem |
| CSV import bellek/süre sorunu | Tam veride OOM/time-out | Chunk/staging/bulk insert ölç; atomikliği koru; gerekirse async import için açık ADR | Koray |
| Worker işi kaybetme/iki kez yayınlama | Stale Processing veya duplicate completion | Claim, attempt ownership, recovery ve atomik finalize | Koray |
| UI ve API'nin farklı varsayımı | Entity/target/tarih alanlarının uyuşmaması | Ortak OpenAPI/fixture ve erken E2E | Koray + Elif |
| Mock-up'ın gerçek sanılması | Statik puan/tarih/ID kalması | Demo öncesi örnek veri denetimi | Elif |
| Opsiyonellerin çekirdeği geciktirmesi | Login/cloud/SARIMA'ya erken geçiş | M4 öncesi opsiyonel iş açmama | Tüm ekip |
| Tek kişinin bilgisine bağımlılık | Başka kişi sistemi başlatamıyor | Temiz kurulum ve çapraz demo | Tüm ekip |
| Son hafta yazılan rapor | Deney logu/karar gerekçesi yok | Her aşamada kanıt ve rapor bölümü güncelle | Tüm ekip |

Takvim sıkışırsa önce quantity hedefi, gelişmiş görsel cilalar, ekstra grafikler ve bütün Could özellikleri ertelenir. Dört scope davranışı, ileri model gereksiniminin çözümü, doğru değerlendirme, atomik import, provenance ve temel kabul testleri açıkça tamamlanmadan final ilan edilmez.

## 15. Çalışma düzeni ve tamamlanma tanımı

### 15.1 Bir işin akışı

1. İş kimliği ve beklenen davranışla issue/iş kaydı aç.
2. Ön koşulu ve dokunulacak modülleri yaz.
3. Küçük bir değişiklik uygula; farklı kapsamları tek değişiklikte birleştirme.
4. İlgili birim/entegrasyon testini çalıştır.
5. Başka ekip üyesi sözleşme ve iş kuralını gözden geçirsin.
6. İlgili README, karar veya API örneğini güncelle.
7. Kabul kanıtını ekle; sonra bu dosyada işi işaretle.

### 15.2 Ortak Definition of Done

- [ ] İstenen davranış gerçek uygulama akışında çalışıyor.
- [ ] İlgili hata/boş/uygunsuz veri yolu tanımlı ve doğrulanmış.
- [ ] Veri, model ve tahmin kimlikleri doğru bağlanıyor.
- [ ] Değişiklikle ilgili testler, type-check/lint/build kontrolleri geçiyor.
- [ ] Gizli bilgi ve büyük veri yanlışlıkla depoya eklenmemiş.
- [ ] API veya veri sözleşmesi değiştiyse tüketicileri güncellenmiş.
- [ ] Sonuç/karar belgesi ve kanıt bağlantısı eklenmiş.
- [ ] Açık kritik hata bırakılmamış; kalan sınırlamalar kayıtlı.

### 15.3 Haftalık kısa durum kaydı

```text
Hafta / tarih:
Tamamlanan iş kimlikleri:
Çalışan demo akışı:
Geçen / kalan kabul testleri:
Engeller ve karar sahibi:
Takvim sapması:
Bir sonraki haftanın üç somut çıktısı:
Kanıt/release bağlantıları:
```

## 16. Teslim kontrol listesi

### Uygulama

- [ ] Geçerli CSV tam yükleniyor; hatalı CSV hiçbir satış kaydı yazmıyor.
- [ ] Aynı veri tekrar yüklenince çift sayılmıyor.
- [ ] Şirket/ülke/ürün/müşteri geçmişi doğru ve kapsam bilgili.
- [ ] Trend/mevsimsellik analizi verinin izin verdiği sınırlar içinde sunuluyor.
- [ ] Baseline ve uygun gelişmiş model deneyleri gerçek sonuçlarla kayıtlı.
- [ ] Validation/test ayrımı ve leakage kontrolleri geçiyor.
- [ ] Dört forecast scope'u uygun veriyle çalışıyor; uygun olmayan seri açık hata veriyor.
- [ ] Standart run tam 12 aylık tarihlenmiş tahmin içeriyor.
- [ ] Model/run/dataset ilişkileri ve checksum doğrulanıyor.
- [ ] Kayıtlı tahmin yeniden açıldığında aynı değerler dönüyor.
- [ ] Eğitim API okuma isteklerini bloke etmiyor.
- [ ] UI gerçek backend verisini gösteriyor; mock-up skorları kalmamış.

### Operasyon ve kanıt

- [ ] T01–T12 sonuçları ve açık hata listesi tamam.
- [ ] Temiz kurulum farklı ekip üyesi tarafından uygulanmış.
- [ ] DB/model birlikte yedeklenmiş ve geri yüklenmiş.
- [ ] README, OpenAPI, lock dosyaları ve migration'lar release ile uyumlu.
- [ ] Kaynak veri hazırlama adımları ve manifestler yeniden üretilebilir.
- [ ] Eğitim/performans süreleri ölçülmüş; tahmin edilerek yazılmamış.
- [ ] Local/demo erişim sınırı ve portlar kontrol edilmiş.

### Akademik teslim

- [ ] Rapor, gerçek uygulama mimarisiyle aynı şeyi anlatıyor.
- [ ] Altı aylık test ile 12 aylık demo ayrımı açık.
- [ ] Veri kısıtları, başarısız adaylar ve baseline'ın üstün kaldığı durumlar raporlanmış.
- [ ] Kaynak/atıf/lisans kayıtları eklenmiş.
- [ ] Final kaynak paketi, poster, sunum ve demo akışı hazırlanmış.
- [ ] Her ekip üyesi bütün sistemi ve kendi katkısını açıklayabiliyor.

## 17. Kaynaklar ve karar kaydı

### 17.1 Yerel kaynak dizini

Klasördeki dosyalara göre başvuru sırası:

1. `Hocanın Önerisi.txt` — çekirdek proje amacı.
2. `AI_Based_Sales_Forecasting_RAD_Updated (1).docx` — özellikle 3.2 gereksinimler, 3.3 NFR ve 4. bölüm iş paketleri/takvim.
3. `AI_Based_Sales_Forecasting_Use_Case_Scenarios.docx` — UC-01–UC-11 normal/alternatif/hata akışları.
4. `SDD_REVISED_FINAL (1).docx` — 3.1–3.7 mimari/persistence/control; 4.1 API; 4.4 veri; 4.5 model; 4.6 test; 4.7 UML.
5. `output/pdf/AI_Based_Sales_Forecasting_Navigable_Mockups.pdf` — ekran/durum referansı; örnek sonuçlar gerçek ölçüm değildir.
6. `SDD_22COMP1028_22COMP1032_21COMP1035/PlantUML_Diyagramlar/` — 01–12 kaynak diyagramlar.
7. `Bitirme Projesi.txt` ve `Sorular ve Cevaplar - ai'lı.txt` — eski fikirler ve rol bağlamı; güncel SDD ile karşılaştırılarak kullanılır.

SDD kopyalarının doğrulanan SHA-256 değeri: `561cc89bbe2f59dffa93e8f331c07379ebe70b9ff1c358262336e2d3d4ab9678`.

### 17.2 Dış teknik kaynak kontrolü

5 Kasım 2026 tarihli plan hazırlığında UCI veri sayfası, FastAPI Background Tasks, PostgreSQL SELECT locking ve XGBoost Python API resmi kaynakları kontrol edildi; ilgili kararların yanında bağlantıları verildi. Bu kontrol uygulamanın paket sürümlerinin kurulup test edildiği veya ders takviminin doğrulandığı anlamına gelmez.

### 17.3 Karar kaydı şablonu

```text
Karar ID: ADR-...
Tarih:
Konu:
İlgili FR/UC/SDD maddesi:
Mevcut seçenekler:
Seçilen yaklaşım ve gerekçe:
Veri/deney/kabul üzerindeki etkisi:
Karar sahibi ve gerekli akademik teyit:
Uygulama işleri:
Doğrulama kanıtı:
Durum: Öneri / Kabul / Uygulandı / Yerine yeni karar geldi
```

### 17.4 Bu dosyanın değişiklik geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| 1.0 | 5 Kasım 2026 | Yerel belge, senaryo, mock-up ve UML incelemesine dayalı ilk ayrıntılı geliştirme yol haritası; mevcut durum, karar farkları, 14 aşama, iş listeleri, test matrisi ve teslim takvimi. |

**Sonraki güncelleme:** F00 kararları ve ilk beş çalışma günü tamamlandıktan sonra durum tablosu, gerçek süreler ve kabul kanıtlarıyla 1.1 sürümü hazırlanacak.
