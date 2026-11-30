# Sorun giderme

| Belirti | Kontrol ve toparlanma |
| --- | --- |
| API live çalışıyor, ready 503 | DB adresi, PostgreSQL rolü ve şifresi ile göçü yerel ayardan kontrol edin. `psql` için uygulamadaki POSTGRES_USER değeri tek başına rol seçmez. `PGUSER` veya `-U` belirtilir. |
| Kayıtlı tahminde 404 | Doğru profil, veri kümesi ve tahmin kimliğini seçin. Iowa feature flag API ve worker'da aynı olmalı. |
| Çalışma Pending kalıyor | Worker sürecini, aynı DB bağlantısını, logdaki iş kimliğini ve model konumunu kontrol edin. Tarihsel model klasörünü değiştirmeyin. |
| Iowa CSV veya ZIP 422 | Makbuzdaki hash, üye sayısı, kaynak kolonlar, tarih ve karantina sınırını doğrulayın. Okunamayan arşivi kaynak kopyadan temin edin. |
| Uygun tarihçe yok | Çekirdek model için tam ayı ve seri aktivitesini kontrol edin. Iowa Aşama 5 için 60 aylık uygun tarihçe veya reel yöntem için bilinebilir CPI gerekebilir. |
| Windows pytest uzun yol hatası | Yeni, kısa bir sistem geçici klasörünü `--basetemp` ile belirtin. Var olan araştırma veya kanıt yolunu seçmeyin. |
| Docker veya Linux testi yapılamıyor | Bunu BLOCKED kaydedin. Native kurulum yönergesiyle yerel demo koşulabilir. Temiz Compose koşusu yetkili bir ortamda ayrı doğrulanır. |

[Kurulum](../INSTALLATION-GUIDE.md) · [Kullanıcı kılavuzu](../USER-GUIDE.md) · [Geliştirici rehberi](DEVELOPER-GUIDE.md)
