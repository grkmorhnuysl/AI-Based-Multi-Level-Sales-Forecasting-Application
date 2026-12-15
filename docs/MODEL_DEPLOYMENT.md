# Model yayınlama ve geri dönüş

Varsayılan kurulum tek makinede, yalnız yerel ağ arayüzünde çalışan bir uygulamadır. İnternete doğrudan açmak için tasarlanmadı. Üretim sunucusunda kimlik doğrulama, müşteri ayrımı, TLS, yedekleme ve erişim denetimi ayrıca sağlanmalıdır.

## Sürüm yaşam döngüsü

- Veri SHA-256'sı, kapsam ve varlık, mod, istenen algoritma, parametreler, politika, kod özetleri ve etkin kıyas sürümü eğitimin tekrar kullanılmasını belirler. Aynı çalışan iş paylaşılır. Sağlam tamamlanmış iş yeniden kullanılabilir. Zorunlu eğitim yeni sürüm ekler.
- Worker tek işte aday başına kontrol noktası yazar. Süresi biten AutoML işi en çok iki kez yeniden kuyruğa döner. Yeni deneme başarılı adayları tekrar kullanır. Kod değişmişse eski kontrol noktasıyla birleştirme yapılmaz. API ve worker aynı imajdan kurulmalıdır.
- Tahmin dosyası sabit başlangıçta eğitilmiş yöntemin 12 adet 1/10000 GBP değerini, algoritma ve tarih kimliğini içeren JSON'dur. Başka tarihte çalıştırılabilir genel bir ağaç veya Python nesnesi saklanmaz. Parametreler, girdiler, bağımlılıklar, tohum, süre, ölçümler ve karar PostgreSQL kaydında bulunur. Sonraki başlangıçta yeniden eğitim gerekir.
- Worker model dosyasını geçici addan taşır. SHA-256, isim, algoritma, dönem, ufuk ve değerleri doğrular. PostgreSQL yayını başarısızsa etkin model değişmez. Tahmin sırasında tekrar doğrulanır. API dosyalara salt okunur erişir.
- Etkinlik aynı veri, kapsam, hedef ve varlık için tekildir. Manuel eğitim kendiliğinden etkinleşmez. İlk otomatik eğitimde hiçbir aday geçemezse deneysel etiketli referans kullanılabilir. Önceki sağlam etkin sürüm otomatik olarak deneysel sürümle değiştirilmez. Başka bir kullanıcının eğitim sırasında yaptığı geri dönüş önceliklidir.
- Model değerlendirmesinde **Model sürümleri → Bu sürüme dön** ile seçim yapılır. Eski tahminler silinmez. Etkin sürümün **Eğitim kaydı** altından kendi tahminine ulaşılır. Hasarlı dosyada geri dönüş reddedilir. Sağlam sürümü seçin veya eğitim ekranında yeniden eğitimi işaretleyin.

## İşletim

`docker compose --profile web ps` ve `docker compose logs --tail 100 worker api` ile kontrol edin. `docker compose --profile web down` kalıcı verileri korur. Veritabanı ve model volume'larını birlikte yedekleyin. `down -v` verileri silebilir. Worker üst sınırı iki CPU ve 2 GiB bellektir. Süreler duvar saati, aday belleği Python tahsislerinin tepe değeridir. İşletim sistemi RSS ölçümü değildir.

## İzleme

Aynı kaynağa ait güncellemelerde metadata içinde aynı `source.series_source_id` değerini kullanın. Yeni dosya eski eğitim geçmişini de içermelidir. Veri kalitesi ekranı eşleşen etkin modellerin en yeni beş tamamlanmış tahminini kontrol eder. Kaynak kimliği yoksa kayıtlı tahmin ekranında açıkça yeni veri kimliği seçilebilir. Önceki tam ayların aylık ciroları aynı olmalıdır. Kısmi veya bilinmeyen aylar puanlanmaz. En az üç ölçülebilir aydan sonra WAPE %30 veya mutlak bias %10 üstündeyse yeniden eğitim bağlantısı görünür. Toplam ciro sıfırsa oranlar tanımsızdır. Otomatik silme, yeniden yazma veya arka planda sınırsız eğitim yapılmaz.
