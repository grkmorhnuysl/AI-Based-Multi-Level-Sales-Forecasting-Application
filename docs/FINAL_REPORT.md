# Çok Seviyeli Satış Tahmini

Bitirme projesi teknik raporu · 21COMP1035, 22COMP1032, 22COMP1028

## Özet

Uygulama geçmiş satışları yükler, aylık ciro ve miktarı gösterir ve şirket, ülke, ürün ve müşteri kapsamında 12 aylık kayıtlı ciro tahminleri üretir. Online Retail II veri kümesinde 1.041.670 satış satırı canonical biçime aktarıldı. Ülke, ürün ve müşteri kapsamlarında XGBoost adaylarıyla aynı doğrulama kayıtlarında kıyaslanan seasonal naive yöntemi seçildi. Bağımsız altı aylık test, seçilen yöntemin hata düzeyini ölçtü. PostgreSQL ve model arşivi birlikte geri yüklendiğinde kayıtlı çalışmaya aynı kimlikle erişildi ve 12 tahmin değeri yeniden üretildi.

## Problem ve gereksinimler

Satış geçmişi farklı ayrıntı düzeylerinde incelenirken hangi verinin, modelin ve mali dönem seçiminin bir tahmini ürettiği izlenebilmelidir. Arayüz CSV ve kapsam metadata'sını kabul eder, reddedilen satırları bildirir ve aylık gerçekleşen satışları gösterir. Eğitim ve tahmin ayrı kalıcı işlerdir. Geçerli tahmin, arayüzde grafik ve tabloyla gösterilir ve doğrudan çalışma kimliğiyle açılabilir. Ciro GBP cinsindedir. Miktar geçmişte sorgulanabilir. Miktar tahmini ileri çalışma kapsamındadır. [Gereksinim izlenebilirliği](traceability.md)

## Mimari ve veritabanı

React ön yüzü FastAPI uçlarına bağlanır. API doğrulanmış satırları tek PostgreSQL işlemiyle kaydeder. PostgreSQL veri anlık görüntülerini, aktarım girişimlerini, eğitim kuyruğunu, model sürümlerini ve tahmin sonuçlarını tutar. Worker bir işi lease ile alır. Eğitim, checksum ile doğrulanabilen bir model dosyası üretir. Tahmin yazımında çalışma durumu ve 12 aylık noktalar aynı transaction içinde tamamlanır.

```mermaid
flowchart LR
    UI[React arayüzü] --> API[FastAPI]
    API --> DB[(PostgreSQL)]
    W[Worker] --> DB
    W --> M[(Model volume)]
```

```mermaid
erDiagram
    DATASET ||--o{ SALE : contains
    DATASET ||--o{ IMPORT_ATTEMPT : receives
    DATASET ||--o{ TRAINING_RUN : trains
    TRAINING_RUN ||--o{ MODEL_VERSION : publishes
    MODEL_VERSION ||--o{ EVALUATION : evaluates
    MODEL_VERSION ||--o{ FORECAST_RUN : generates
    FORECAST_RUN ||--o{ FORECAST_POINT : stores
```

Aktarım girişimi reddedildiğinde dataset bağlantısı boş olabilir. Eğitim, model ve tahmin için kapsam, hedef ve entity eşleşmesi doğrulanır. Tahmin kaydı model algoritmasını ve artifact SHA-256 değerini provenance içinde saklar. Compose, şemayı tek migration işiyle hazırlar. API ve worker bu iş başarıyla tamamlandıktan sonra başlar. [SQL migration dosyaları](../backend/app/migrations) · [API sözleşmesi](contracts/api-v1.md)

```mermaid
sequenceDiagram
    participant U as React
    participant A as FastAPI
    participant P as PostgreSQL
    participant W as Worker
    U->>A: POST forecast-runs
    A->>P: Model uyumunu kontrol et ve işi ekle
    A-->>U: 202 Pending ve çalışma kimliği
    W->>P: Lease ile işi al
    W->>W: Model checksum doğrula ve tahmin üret
    W->>P: 12 noktayı ve Completed durumunu yaz
    U->>A: GET forecast-runs/{id}
    A->>P: Kayıt ve tahmin noktalarını oku
    A-->>U: 12 nokta ve provenance
```

## Veri hazırlama

| İşlem | Satır |
| --- | ---: |
| Ham veri | 1.067.371 |
| İptal faturası | 19.494 |
| Pozitif olmayan miktar | 3.457 |
| Pozitif olmayan fiyat | 2.750 |
| Canonical çıktı | 1.041.670 |

Farklı kaynak sayfa ve satır anahtarları korunur. Aralık 2009–Kasım 2011 aralığı 24 tam aydır. Aralık 2011 kısmi aydır ve modelleme dönemlerine dahil edilmez. Eksik ülke ve müşteri kimlikleri için geçmiş API'si ayrı alt toplam verebilir. İsimli tahminler yalnız geçerli ve yeterli geçmişi olan kimliklere üretilir. [Veri manifesti ve sayımlar](evidence/F02.md)

## Yöntem ve deney

Naive son tam ayı, seasonal naive önceki yılın ilgili ayını temel alır. XGBoost deneyinde üç gecikme, üç aylık ortalama, takvim özellikleri ve eğitimden öğrenilen entity kodu kullanıldı. Yöntem seçimi doğrulamada yapıldı. Bağımsız testte kilitli seçim kullanıldı ve demo modeli ayrı eğitildi. [Deney sözleşmesi](contracts/experiment-v1.json) · [Pooled deney](evidence/F09.md)

| Aşama | Dönem |
| --- | --- |
| Geliştirme eğitimi | Aralık 2009–Kasım 2010 |
| Doğrulama | Aralık 2010–Mayıs 2011 |
| Bağımsız test | Haziran 2011–Kasım 2011 |
| Demo eğitimi | Aralık 2009–Kasım 2011 |
| Demo tahmini | Aralık 2011–Kasım 2012 |

Şirket serisinin altı aylık doğrulama MAE değeri naive için £719.675,94,
seasonal naive için £145.934,21 idi. [Şirket doğrulaması](evidence/F05.md)

| Kapsam | Doğrulama ve test gözlemi | Seasonal naive doğrulama MAE | En iyi XGBoost doğrulama MAE | Kilitli test MAE | Kilitli test RMSE |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ülke | 126 | £9.572,32 | £17.288,45 | £5.908,97 | £6.256,58 |
| Ürün | 14.418 | £171,10 | £190,59 | £169,24 | £726,62 |
| Müşteri | 2.370 | £610,57 | £637,21 | £675,93 | £2.376,41 |

Kilitli testte üç kapsamda da sıfır gerçekleşen değer bulunduğu için MAPE hesaplanmadı. Tam UCI değerlendirmesinde şirket için bağımsız test sonucu yayımlanmadı. Altı aylık holdout, 12 aylık demo tahmininin doğruluğunu ölçmez. Uygunluk eşiği kısa geçmişi olan müşteri ve ülkeleri dışarıda bırakır. Kapsam tahminleri bağımsızdır ve toplam şirket cirosunu vermek üzere birleştirilmez. [Şirket baseline deneyi](evidence/F05.md) · [Bağımsız test](evidence/F09.md)

## Uygulama doğrulaması

| Kontrol | Sonuç |
| --- | --- |
| Tam UCI aktarımı | 33,771 saniye, 1.041.670 yazılan satır |
| Kayıtlı tahmin okuma | 10 ısınma ve 100 ölçüm, p95 33,92 ms, sıfır hata |
| Gerçek API arayüz yürüyüşü | UC-01–UC-11, dokuz Chrome testi |
| PostgreSQL arıza ve toparlanma | HTTP 200, 503 ve 200 |
| Yedek geri yükleme | Aynı kayıt kimlikleri, model checksum ve 12 tahmin değeri |

Performans ölçümü tek yerel istemciyle ve Windows geliştirme bilgisayarında yapıldı. Canlı demo için sentetik veri kullanılır. Sonuçlar ölçülen koşullara ve değerlendirilen kohortlara aittir. [F10 ekran kanıtları](evidence/F10.md) · [F11 performans ve dayanıklılık](evidence/F11.md) · [F12 geri yükleme](evidence/F12.md)

![Gerçekleşen ciro ve kayıtlı demo tahmini](evidence/f10/uc-05-10-company-comparison.png)

## Kurulum ve kullanım

Yerel Compose ve ön yüz kurulumu [README](../README.md) dosyasındadır. Uçtan uca sunum sırası ve önceden hazırlanmış snapshot kullanımı [demo kılavuzunda](DEMO.md) yer alır. CSV aktarımı `POST /api/v1/datasets/import`, eğitim `POST /api/v1/training-runs`, tahmin `POST /api/v1/forecast-runs` ile başlar. Kayıtlı tahmine `GET /api/v1/forecast-runs/{id}` ile erişilir. [Çalıştırılabilir istekler](../README.md#csv-aktarımı)

## Sonuç ve ileri çalışmalar

Uygulama yükleme, geçmiş inceleme, dört kapsamda tahmin ve kayıtlı sonuçların izlenmesi akışını tamamlar. Ölçülen doğrulama penceresinde seasonal naive üç isimli kapsamda seçildi. Daha uzun bağımsız test penceresi, daha geniş kohortlar, miktar tahmini ve kapsamlar arası tutarlılık ileri çalışmalardır. Ekip üyesiyle temiz kurulum ve süre tutulan canlı sunum prova kayıtları teslimden önce tamamlanmalıdır.

Ürün cirosunda ay içi güncelleme yerel bir deney komutuyla çalışır. Ayın 21. günü kapanınca gerçekleşen ciro ile ayın kalanına ait tahmin birleştirilir. Böylece ay başı planına ek olarak ay sonu için güncel bir beklenti üretilir. Tarihsel kontrolde güncellemenin WAPE değeri %17,21 ve toplam sapması +%0,32 oldu. Bağımsız doğrulama açık. [Ay içi güncelleme deneyi](evidence/21-gun-ciro-guncellemesi.md)

## Kaynaklar ve araçlar

- Chen, D. (2012). *Online Retail II*. UCI Machine Learning Repository. DOI 10.24432/C5CG6D. CC BY 4.0. [Veri kümesi](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
- Geliştirme ve doğrulama araçları Python, FastAPI, psycopg, PostgreSQL, XGBoost, React, TypeScript, Vite, Docker Compose, pytest ve Playwright. Sürümler [Python kilidi](../backend/uv.lock) ve [npm kilidi](../frontend/package-lock.json) ile izlenir.
