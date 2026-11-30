# Bilinen sınırlamalar

- Iowa isteğe bağlı. İki profil farklı coğrafya, müşteri ve para birimi kurallarını korur. Profiller arası kur dönüşümü ve çapraz sonuç birleştirme açık.
- Model çıktısı belirli başlangıç için dondurulmuş nokta tahminleri ve provenance olarak saklanır. Daha yeni tarih için yeni model gerekir. Çalışan eski kayıt değişmez.
- CatBoost için 60 tam ay ve isteğe bağlı paketler gerekir. Şirket reel modelinde başlangıçtan önce bilinebilen, kapsayıcı CPI snapshot’ı gerekir. Eksiklikler satış referansı ve sebep koduyla saklanır.
- Aralıklar iki uygun geliştirme penceresi olduğunda üretilir. Kullanımda görülen 2018, 2024 ve 2025 tarihleri yeni bağımsız puanlama veya aralık kalibrasyon hedefi sayılmaz.
- Siyasi/jeopolitik kriz ve afet senaryoları koşulludur. Bu olayların tahmin katkısı veya olasılığı doğrulanmış özellik olarak sunulmaz.
- Iowa yükleme sınırı 700 MiB sıkıştırılmış gövde, 4 GiB açılım ve 16 milyon satır. Raporlanan gerçek ölçek için [performans raporuna](PERFORMANCE-REPORT.md) bakın.
- Kullanıcı rol yönetimi ve düzenli otomatik yeniden eğitim RAD’ın isteğe bağlı gereksinimleridir. Ekip ve danışman [karar kaydını](../docs/finalization/DECISIONS.md) incelemeli.
