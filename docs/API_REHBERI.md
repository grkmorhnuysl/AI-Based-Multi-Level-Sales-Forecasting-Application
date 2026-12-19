# API rehberi

Temel yol `/api/v1`. [FastAPI şeması](http://127.0.0.1:8000/docs) uygulama çalışırken açılır. Kimlik ve sağlık yolları dışındaki işlemlerde giriş çerezi gerekir. Çerez istemci tarafından aynı sunucuya geri gönderilir. Soru işareti isteğe bağlı alanı belirtir. Başarı kodu şemadaki varsayılandır.

| Yöntem ve yol | Yol, sorgu ve başlık | Gövde | Durum |
|---|---|---|---|
| `POST /auth/logout` | — | — | 200 |
| `GET /auth/session` | — | — | 200 |
| `POST /auth/{mode}` | path `mode` string | application/json Credentials | 200 |
| `GET /automl` | query `dataset_id` uuid, query `scope` company, country, product, customer, query `entity_id`? string / null, query `mode`? quick, auto, full, manual | — | 200 |
| `POST /datasets/import` | header `idempotency-key`? string / null | multipart/form-data `file`? string / null, `metadata`? string / null | 201 |
| `GET /datasets/ready` | — | — | 200 |
| `POST /datasets/ready/{key}` | path `key` string | — | 200 |
| `GET /datasets/{dataset_id}` | path `dataset_id` uuid | — | 200 |
| `POST /datasets/{dataset_id}/day21-revenue` | path `dataset_id` uuid | multipart/form-data `baseline` string, `complete_through`? date / null, `method`? day21_calendar_v1, day21_tempo_v1, early_tempo_v1, daily_tempo_v1, `month` string | 200 |
| `GET /datasets/{dataset_id}/eligibility` | path `dataset_id` uuid, query `cutoff` string, query `scope`? string = company, query `target`? string = revenue, query `entity_id`? string / null | — | 200 |
| `GET /datasets/{dataset_id}/entities` | path `dataset_id` uuid, query `scope` string, query `query`? string = , query `offset`? integer = 0, query `limit`? integer = 50 | — | 200 |
| `GET /datasets/{dataset_id}/quality` | path `dataset_id` uuid | — | 200 |
| `GET /datasets/{dataset_id}/sales` | path `dataset_id` uuid, query `start` string, query `end` string, query `scope`? string = company, query `target`? string = revenue, query `entity_id`? string / null, query `unknown`? boolean = False | — | 200 |
| `GET /datasets/{dataset_id}/series-coverage` | path `dataset_id` uuid, query `scope` string, query `cutoff` string | — | 200 |
| `GET /experiments/{version}` | path `version` string, query `dataset_id`? uuid / null | — | 200 |
| `GET /forecast-runs` | query `dataset_id`? uuid / null, query `scope`? company, country, product, customer / null, query `target`? revenue, quantity / null, query `offset`? integer = 0, query `limit`? integer = 50 | — | 200 |
| `POST /forecast-runs` | — | application/json ForecastRequest | 202 |
| `GET /forecast-runs/{run_id}` | path `run_id` uuid | — | 200 |
| `GET /forecasts/{run_id}/monitor` | path `run_id` uuid, query `dataset_id` uuid | — | 200 |
| `GET /health/live` | — | — | 200 |
| `GET /health/ready` | — | — | 200 |
| `GET /imports/{attempt_id}` | path `attempt_id` uuid | — | 200 |
| `POST /models/{model_id}/activate` | path `model_id` uuid | — | 200 |
| `GET /models/{model_id}/evaluation` | path `model_id` uuid | — | 200 |
| `POST /synthetic` | — | application/json Scenario | 200 |
| `POST /training-runs` | — | application/json TrainingRequest | 202 |
| `GET /training-runs/{run_id}` | path `run_id` uuid | — | 200 |

İsteğe bağlı Iowa araştırma ucu `GET /research/iowa/2021/{item}` yalnızca ASTRA_IOWA_2021_SHA256 ayarlandığında kaydolur. [Okuma ve bütünlük kontrolü](../backend/app/astra_research.py).

## JSON alanları

**Credentials** — `email` string maks. karakter 160, `password` string min. karakter 8 maks. karakter 128

**Scenario** — `gaps` integer ≥ 0.0 ≤ 85.0, `growth` integer ≥ -30.0 ≤ 40.0, `inflation` integer ≥ -10.0 ≤ 40.0, `lift` integer ≥ 0.0 ≤ 300.0, `noise` integer ≥ 0.0 ≤ 80.0, `peak` integer ≥ 1.0 ≤ 12.0, `price` integer ≥ 1.0 ≤ 500.0, `products` integer ≥ 1.0 ≤ 50.0, `promo` integer ≥ 0.0 ≤ 50.0, `season` integer ≥ 0.0 ≤ 100.0, `seed` integer ≥ 0.0 ≤ 999999.0, `shift` integer ≥ -90.0 ≤ 150.0, `volume` integer ≥ 10.0 ≤ 1000.0, `years` integer ≥ 3.0 ≤ 10.0

**TrainingRequest** — `algorithm`? string / null, `dataset_id` uuid, `entity_id`? string / null, `experiment_version` 1, `force`? boolean = False, `method`? median_12, adaptive_median / null, `mode`? quick, auto, full, manual / null, `params`? ModelParameters / null, `scope` company, country, product, customer, `target` revenue

**ModelParameters** — `alpha` number ≥ 0.1 ≤ 0.9

**ForecastRequest** — `dataset_id` uuid, `entity_id`? string / null, `fiscal_start` string, `model_id` uuid, `scope` company, country, product, customer, `target` revenue, quantity

## Örnek akış

1. `POST /auth/login` için örnek gövde `{"email":"analist@example.com","password":"Demo2026!"}`. Başarılı yanıt `{"email":"analist@example.com"}`. Kayıt için aynı alanları yeni bir e-posta ile `/auth/register` yoluna gönderin.
2. `GET /datasets/ready` iki demo dosyası varsa örneğin `{"items":["company-demo","automl-demo"]}` döndürür. `POST /datasets/ready/company-demo` yanıtındaki dataset_id değerini alın.
3. `POST /training-runs` için aşağıdaki örnek kimliği değiştirin. Otomatik seçim için mode alanını auto yapıp algorithm alanını çıkarın.

```json
{"dataset_id":"00000000-0000-4000-8000-000000000001","scope":"company","target":"revenue","experiment_version":"1","mode":"manual","algorithm":"theta"}
```

4. Örnek 202 yanıtı `{"id":"00000000-0000-4000-8000-000000000002","status":"Pending"}`. GET ile training-runs/{run_id} durumunu izleyin. Yeni tahmin için model kimliği ile eğitimi takip eden ayı kullanın.

```json
{"dataset_id":"00000000-0000-4000-8000-000000000001","model_id":"00000000-0000-4000-8000-000000000003","scope":"company","target":"revenue","fiscal_start":"2026-01-01"}
```

5. Bu gövdeyi `POST /forecast-runs` yoluna gönderin. Dönen iş kimliğiyle `GET /forecast-runs/{run_id}` içindeki points dizisini okuyun. Kimlikler temsilidir.

## Hatalar

401 oturum veya giriş sorunu, 409 yinelenen kayıt ya da çakışma, 422 alan veya veri doğrulaması, 503 veritabanı erişim sorunu olabilir. error.code ile uygulama kararını, request_id ile sunucu kaydını izleyin. Örnek dosyanın ikinci seçiminde mevcut kimlik dönebilir. CSV yüklemesindeki DuplicateImport durumunda error.details.dataset_id alanına bakın.
