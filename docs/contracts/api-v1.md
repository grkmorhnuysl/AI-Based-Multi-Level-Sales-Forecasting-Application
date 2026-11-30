# API taslağı v1

Base path `/api/v1`. Aşağıdaki uçlar mevcut uygulamaya karşı kontrol edildi.
Ertelenen liste uçları tablonun altında kayıtlıdır.
UUID kaynak kimlikleri, ISO tarihleri, UTC created_at; decimal değerler JSON string.

| Metot | Yol | Sonuç |
|---|---|---|
| POST | /datasets/import | file + metadata multipart; 201; hatada 422; replay 409 |
| GET | /imports/{id} | counts, errors, dataset_id (başarısızsa null) |
| GET | /datasets/{id} | policy, coverage, dimensions, currency |
| GET | /datasets/{id}/sales | aylık actual + coverage |
| GET | /datasets/{id}/entities | scope, query ile entity seçimi |
| GET | /datasets/{id}/eligibility | scope, entity_id, target, cutoff; eligible + reasons |
| GET | /experiments/1 | Eğitim ve değerlendirme dönemleri, yöntemler ve deney politikası |
| POST | /training-runs | 202 + id/status |
| GET | /training-runs/{id} | durum, stage, reason, model_ids |
| GET | /models/{id}/evaluation | Demo eğitim dönemi, seçim gerekçesi, dönem metrikleri, varsa F09 kohortu ve isteğe bağlı XGBoost karşılaştırması |
| POST | /forecast-runs | 202 + id/status; uyumsuzluk 422/409 |
| GET | /forecast-runs/{id} | durum ve Completed ise değişmez noktalar |
| GET | /forecast-runs | Completed kayıtlar, dataset/scope/target filtreleri |

`GET /datasets` ve `GET /models` liste uçları ilk taslakta yer alır.
Uygulamada veri kümesi kimliği yükleme yanıtından, model kimliği
tamamlanan eğitim yanıtındaki `model_ids` alanından alınır.

Health: /health/live ve /health/ready; DB yoksa ready 503.
Listeler {items, offset, limit, total}; limit varsayılan 50, en fazla 100, offset >= 0.
Run/model/dataset sırası created_at DESC, id ASC; entity sırası entity_id ASC.
History start dahil, end hariç YYYY-MM-DD ay başları; points ay artan sıralı.
Yanlış filtre 400, olmayan kaynak 404, DB erişim hatası 503; eşleşmesiz liste 200 ve items=[].
Entity yanıtı {entity_id, label}; scope=company için entity seçimi uygulanmaz.
Eligibility endpoint'i ayrı tutulur; bir boyut yoksa UnsupportedDimension, bilinen boyutta kimlik yoksa UnknownEntity.

Training isteği: dataset_id, scope, target, experiment_version ve entity_id. Şirket için entity_id null, ülke/ürün/müşteri için zorunlu.
İsteğe bağlı `method: "median_12"`, yalnız değerlendirilen Online Retail II
canonical veri kümesindeki uygun ürün ve müşteri serilerine açılan
deneysel seçenektir. Uygun olmayan veri veya kapsam
`422 ExperimentalMethodUnavailable` döndürür. Alan boş bırakıldığında
otomatik model seçimi kullanılır.

`method: "xgboost"`, ülke, ürün ve müşteri kapsamlarında GBP ciro için
mevcut worker üzerinden kapsam adayı ile iki baseline'ı karşılaştırır.
Geliştirme kesiminde en az 20 uygun seri ve 100 özellik satırı gerekir.
Yetersiz tarihçe `422 InsufficientHistory` döndürür. Şirket baseline
yöntemlerini kullanır ve XGBoost isteği `422 ExperimentalMethodUnavailable` döndürür.

Bu çalışmanın değerlendirme yanıtındaki `xgboost_comparison` alanı ortak
doğrulama dönemi, kohort büyüklüğü, GBP metrikleri, aday hash'i, seçim
kararı ve `ValidationOnly` aday durumunu içerir. Mühürlü F09 seçiminden
ve mevcut demo modelinden ayrı kaydedilir. Doğrulama eşiği mevcut
sözleşmeye göre en iyi baseline'a karşı en az %5 MAE kazanımı, artmayan
RMSE ve sıfır olmayan baseline MAE gerektirir. Bağımsız test bu web
işinde yürütülmez. Aday, bu iş üzerinden tahmin modeli olarak yayımlanmaz.

Forecast isteği: dataset_id, model_id, scope, entity_id, target, fiscal_start.
company entity_id=null; diğer scope'larda zorunlu string. İlk hedef revenue.
fiscal_start Aralık ayının ilk günü ve fit_end'den sonraki ay veya daha ilerisi olmalı.
Ara aylar recursive tahmin edilir; returned_horizon=12, total_horizon köprü ayları dahil.
Model dataset/scope/target/currency uyumu sunucuda kontrol edilir.

Run durumları: Pending → Processing → Completed veya Failed.
Lease süresi dolan Processing işi Failed durumuna alınır ve LeaseExpired
kodu döner. Başka deneme, eski lease ile sonuç yazamaz.
Completed ve Failed terminaldir; yeniden deneme yeni run kimliğiyle yapılır.
Pending/Processing yanıtta points=null; Failed reason içerir; Completed tam 12 benzersiz aylık nokta içerir.
Sonuç metadata: dataset_id, model_id, scope, entity_id, target, fit_end, fiscal_start, returned_horizon, total_horizon, currency, created_at, provenance.
GET eğitim/tahmin tetiklemez.

Hata gövdesi:

```json
{"error":{"code":"InsufficientHistory","message":"Seçilen seri tahmin için yeterli geçmişe sahip değil.","details":{"required_months":12,"available_months":11}},"request_id":"<request-id>"}
```

Kodlar enums.json içinde. Her yanıtta X-Request-ID; istemci değeri güvenli biçimde doğrulanır veya yeni ID üretilir.
ValidationFailure detayında row, field, reason bulunur; ham müşteri verisi loglanmaz.
OpenAPI ve frontend tip üretimi F01/F03 implementasyonunda bu taslakla eşleştirilecek.

Canonical aktarımın `file` parçası CSV, `metadata` alanı JSON metnidir.
Dosya sınırı 128 MiB'dir. 201 yanıtı ve `GET /imports/{id}` aynı aktarım
özetini döndürür. Özette `id`, `dataset_id`, `canonical_sha256`,
`total_count`, `valid_count`, `invalid_count`, `issue_count`,
`committed_count`, `issues` ve `error_code` alanları bulunur.
`issues` ilk 250 bulguyla sınırlıdır. Hata yanıtında kaydedilen özet
`error.details` altındadır. Başarısız aktarımda `committed_count=0`.

`POST /datasets/import` isteğe bağlı `Idempotency-Key` başlığını kabul eder.
Geçerli CSV hash'i ve doğrulanmış metadata birlikte anahtara bağlanır.
Aynı anahtarla farklı geçerli içerik `409 IdempotencyConflict`, aynı içerik
`409 DuplicateImport` döndürür. Bir yazma işlemi geri alındığında yeni
anahtar kaydı da geri alınır. Doğrulanamayan yüklemeler anahtarı tüketmez.

### Aylık satış ve uygunluk

`GET /datasets/{id}/sales` için `start` dahil, `end` hariç ay sınırıdır.
`scope` varsayılan olarak `company`, `target` varsayılan olarak `revenue`.
Şirket dışındaki kapsamlar `entity_id` alır. Ülke ve müşteri geçmişinde
`unknown=true` eksik kimlik satırlarını seçer ve `entity_id` ile birlikte
kullanılmaz. Yanıt `target`, `currency` ve ay sıralı `points` içerir.
Her noktada `month`, `coverage` ve `actual` vardır. Şirket noktalarında
eksik kimliklere karşılık gelen `unattributed.country` ve
`unattributed.customer` alt toplamları da bulunur. Satışsız tam ayda değer
sıfır, kapsamı kısmi veya bilinmeyen ve satış gözlenmeyen ayda `null` olur.
Gözlenen değerler kapsam etiketiyle birlikte döner.

`GET /datasets/{id}/eligibility` için `cutoff`, son dahil ayın ilk günüdür.
İlk gözlem ile cutoff arasındaki tam kapsanan aylar sayılır.
Sonuç `eligible`, ilk gözlem ayı, gözlenen ve gereken ay sayıları ile
`reasons` alanlarını içerir. Ret nedenleri `InsufficientCoveredMonths`
ve `InsufficientNonzeroMonths` olabilir. Uygunluk 12 tam ay ve bunların
en az 6'sında pozitif değer gerektirir. Bilinmeyen kimlik grubu tarihsel
sorguya özgüdür.

`GET /datasets/{id}/entities` ülke, ürün veya müşteri `scope` değeri alır.
`query` büyük/küçük harf farkı gözetmeyen düz metin aramasıdır.
Eksik kimlikler listeye girmez. Sonuçlar `entity_id` sırasındadır ve
`offset`, `limit`, `total`, `items` döner.

Mali yıl tahmininde varsayılan toplam adım sınırı, köprü ayları dahil
120'dir. `MAX_FORECAST_HORIZON` ile değiştirilebilir. Fit ayı veya
öncesinde başlayan ve toplam adım sınırını aşan istekler
`400 InvalidFiscalStart` döndürür.

Dört scope için baseline eğitim hedefi `revenue` değeridir. İsimli serinin
geliştirme cutoff uygunluğu eğitim kabulünden önce kontrol edilir.
Model, dataset/scope/target/entity bileşimine bağlıdır. Uyuşmayan metadata
veya miktar hedefiyle ciro modeli kullanımı `409 IncompatibleModel` döndürür.
`GET /forecast-runs` tamamlanmış işleri `dataset_id`, `scope`, `target`
filtreleri ve `offset`, `limit` sayfalamasıyla döndürür. Sıralama
`created_at DESC, id ASC`.
