# D08 — Değerlendirme ve yerel izleme

V1 değerlendirme API'si deney sürümünü, gözlem sınıfını, birimi ve seri
sayısını açıkça döndürür. Ekranda v1 testleri tarihsel test olarak gösterilir.
Yeni eğitim sonuçlarında WAPE ve bias kaydedilir. Gerçekleşen toplam sıfırsa
gerekçe gösterilir. Eski kayıtlarda bu metrikler yoksa kaydedilmemiş gösterilir.
Kapsama ve segment karşılaştırmasının canlı ekrana bağlanması açık.

`python -m app.monitor_report INPUT.json OUTPUT.json` yerel, elle başlatılan
izleme koşusudur. INPUT, `monitor` fonksiyonunun parametreleri ve
`points` listesiyle oluşturulur. Her noktada `entity`, `month`,
`prediction` bulunur. `actuals` ay bazında seri/tutar eşlemesidir.
Kapanışı `closed_through`, doğrulanmış ayları `complete_months` taşır.
Düzeltilen veri yeni `snapshot_sha256` ile yeni çıktı dosyasına yazılır.
Tahmin girdisi ve eski raporlar güncellenmez. `known_entities` eğitimde
bilinen seri kümesini vermek için kullanılır. İnceleme kayıtları eksik ay,
WAPE/bias sınırı ve yapılandırılmış yeni seri payı eşiği için üretilir.
Veritabanından otomatik snapshot üretimi ve periyodik tetikleyici açık.

`--saved-run SAVED.json` accepts the unchanged response from
`GET /api/v1/forecast-runs/{id}` for a completed revenue forecast.
Run identity and forecast values come from that export; the input contains
only actuals, snapshot and review parameters. Run the command after month
close with a new output file for each actuals revision.

`known_entities`, `previous_new_series_percent` ve
`max_new_series_increase` yeni seri payı artışı için inceleme kaydı
üretir. Eşik yüzde puanı cinsindendir. Ardışık kapanmış aylarda önceki
ölçüm taşınır. Bu işlem eğitim veya terfi başlatmaz.
