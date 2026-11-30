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
| Ülke | 126 | £9.572,32 | £17.288,45 | £5.908,97 | £15.256,58 |
| Ürün | 14.418 | £171,10 | £190,59 | £169,24 | £726,62 |
| Müşteri | 2.370 | £610,57 | £637,21 | £675,93 | £2.376,41 |

Kilitli testte üç kapsamda da sıfır gerçekleşen değer bulunduğu için MAPE hesaplanmadı. Tam UCI değerlendirmesinde şirket için bağımsız test sonucu yayımlanmadı. Altı aylık holdout, 12 aylık demo tahmininin doğruluğunu ölçmez. Uygunluk eşiği kısa geçmişi olan müşteri ve ülkeleri dışarıda bırakır. Kapsam tahminleri bağımsızdır ve toplam şirket cirosunu vermek üzere birleştirilmez. [Şirket baseline deneyi](evidence/F05.md) · [Bağımsız test](evidence/F09.md)

## Aynı başlangıçtan 6 ve 12 aylık tahmin doğruluğu

Online Retail II üzerinde mevsimsel yöntem Aralık 2009–Kasım 2010 döneminde eğitildi. Kasım 2010 sonunda seçilen seriler için Aralık 2010–Kasım 2011 tahminleri tek seferde üretildi. İlk 6 ay Aralık 2010–Mayıs 2011, 12 ay ise Aralık 2010–Kasım 2011 gerçekleşmeleriyle ölçüldü. WAPE, ilgili dönemdeki toplam mutlak hatanın toplam gerçekleşen ciroya oranıdır. MAE, bir seri ve ay başına GBP cinsinden ortalama mutlak hatadır.

- **Şirket (1 seri).** 6 ay WAPE %19,44, toplam sapma −%6,59 ve MAE 145.934,21 GBP. 12 ay WAPE %11,46, toplam sapma −%5,73 ve MAE 99.952,69 GBP.
- **Ülke (21 seri).** 6 ay WAPE %27,19, toplam sapma −%5,79 ve MAE 9.572,32 GBP. 12 ay WAPE %18,91, toplam sapma −%5,04 ve MAE 7.740,64 GBP.
- **Ürün (2.403 seri).** 6 ayda 14.418 ürün-ay üzerinden WAPE %95,15, toplam sapma +%35,52 ve MAE 171,10 GBP. 12 ayda 28.836 ürün-ay üzerinden WAPE %93,55, toplam sapma +%39,85 ve MAE 170,17 GBP.
- **Müşteri (395 seri).** 6 ay WAPE %98,76, toplam sapma +%28,92 ve MAE 610,57 GBP. 12 ay WAPE %93,25, toplam sapma +%20,74 ve MAE 643,25 GBP.

Bu skorlar daha önce incelenmiş aylar üzerinde yapılan tarihsel karşılaştırmaya aittir. Yukarıdaki 169,24 GBP ürün MAE’si, Mayıs 2011 sonunda başlayan ayrı altı aylık F09 testinden gelir. Ay başı ürün deneyinde her ay yeni satışlar modele eklenir. Bu bölümdeki iki ufuk, Kasım 2010 sonunda dondurulan aynı tahminlerden hesaplandı. [F09 testi](evidence/F09.md) · [Ay başı ürün deneyi](evidence/ay-basi-kayan-pencere.md)

Canonical CSV ve profil hazır olduğunda aşağıdaki komut sonuçları JSON olarak üretir.

```powershell
uv run --project backend --locked python -m app.fixed_horizon_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/fixed-horizon-revenue.json
```

### Ürün ve müşteride etkinlik düzeltmesi

Aynı 2.403 ürün ve 395 müşteri üzerinde son 12 ayın medyanını ve yakın dönem etkinliğine göre azaltılan tahminleri karşılaştırdık. Karışım adayı, ayın geçen yılki cirosuna %25 ve 12 aylık medyana %75 ağırlık verir. Son üç aydaki satış olan ay sayısı, önceki dokuz ayın üç aylık ortalamasına göre düşmüşse tahmin azaltılır. Yöntem, Kasım 2010 sonuna kadar bilinen satışlarla her iki ufku da tek seferde üretir.

- **Ürün.** Etkinlik düzeltmeli karışım, 6 ay WAPE’yi %95,15’ten %72,91’e ve 12 ay WAPE’yi %93,55’ten %73,69’a indirdi. 12 ayda toplam sapma +%13,83, MAE 134,04 GBP ve RMSE 541,87 GBP. Sadece etkinlik düzeltmeli medyan 6 ayda %72,41 WAPE, 12 ayda %74,40 WAPE ve +%6,94 toplam sapma verdi.
- **Müşteri.** Etkinlik düzeltmeli karışım, 6 ay WAPE’yi %98,76’dan %79,28’e ve 12 ay WAPE’yi %93,25’ten %75,57’ye indirdi. 12 ayda toplam sapma −%1,78, MAE 521,30 GBP ve RMSE 1.716,90 GBP. Sadece etkinlik düzeltmeli medyan 6 ayda %79,00 WAPE ve +%4,31 toplam sapma verdi.

Bu sonuçlar aynı tarihsel dönemdeki araştırma karşılaştırmasına ait. Ürün WAPE’si %25 hedefinin üzerinde ve 12 aylık karışımın ürün toplam sapması ±%5 sınırını aşıyor. Bağımsız dönem doğrulaması açık.

```powershell
uv run --project backend --locked python -m app.fixed_horizon_revenue data/canonical/online_retail_II.csv data/canonical/online_retail_II.profile.json docs/contracts/experiment-v1.json artifacts/evaluations/fixed-horizon-activity.json --compare-activity
```

Müşteri için alışveriş olasılığını ve alışveriş ayındaki harcamayı ayrı öğrenen RFM ve Hurdle adayları da aynı 395 müşteri üzerinde sınandı. Vade girdili koşullu medyan 12 ayda %92,80 WAPE verdi. Aylık toplamı koruyarak %25 ağırlıkla karıştırılan aday %75,84 WAPE verdi. Etkinlik düzeltmeli medyan karışımının 12 aylık %75,57 WAPE değeri araştırma referansı olarak korundu. [RFM ve Hurdle deneyi](evidence/customer-rfm-hurdle.md)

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
