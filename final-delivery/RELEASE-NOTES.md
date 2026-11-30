# Yerel finalizasyon sürüm notları

- Orijinal Online Retail II API’si ve varsayılan uygulama akışı korunur. Satış geçmişine açıklayıcı trend ve takvim ayı karşılaştırması eklendi.
- Iowa USD ve ilçe profili `ENABLE_IOWA=1` ile açılır. CSV/ZIP doğrulama, PostgreSQL COPY, eğitim kuyruğu, sabit tahmin, varsa aralık, koşullu senaryo ve kaydedilmiş dashboard akışını kullanır.
- PostgreSQL `006_iowa_extension.sql` eklemeli migration’dır. Mevcut GBP kayıtları ve model tabloları korunur. Yayından önce DB ve model volume yedeği alın. Geri dönüş için Iowa flag’ini kapatıp önceki API/worker/frontend sürümünü başlatın. Veri kaybını önlemek için yeni tabloları otomatik silmeyin.
- Mühürlü araştırma çalışmaları ve ham veri Git dışı kanıttır. Ekip incelemesi bu dalda devam eder. Push ve merge açık onaydan sonra yapılabilir.
