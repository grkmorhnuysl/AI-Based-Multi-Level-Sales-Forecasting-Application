# Final performans raporu

30 Kasım 2026 · Windows native · PostgreSQL 16 · Loopback · Ayrı test veritabanı.

## Çok yıllı ham işlem aktarımı

2019 ve 2020 resmî Iowa kaynak dosyalarının hash'leri manifestle eşleşti. Yükleme için bütün kaynak işlem satırları, API'nin gerektirdiği yedi alana projekte edildi. Satır elemesi veya toplulaştırma yapılmadan iki CSV üyesi tek ZIP'e yazıldı. Azaltılan sütunlar uygulamanın bu akışta saklamadığı alanlardır.

| Özellik | Ölçüm |
| --- | ---: |
| 2019 ham satır | 2.380.345 |
| 2020 ham satır | 3.147.745 |
| Toplam ham satır | 5.528.090 |
| Birebir tekrar | 533.380 |
| Kabul edilen pozitif işlem | 4.994.710 |
| Geçerli ilçe eşlemesi olmayan kabul | 4.899 |
| Yedi alanlı ZIP / açılım | 67.871.699 / 286.492.734 bayt |
| Projeksiyon süresi | 29,006 sn |
| HTTP aktarım duvar süresi | 260,412 sn |
| Backend aktarımı | 259,917 sn |
| Aktarım içindeki aylık toplulaştırma | 19,969 sn |
| Aktarımdan sonra test DB boyutu | 1.018.788.887 bayt |

API aktarımı 201 ile tamamlandı. İlk denetim komutu kaynakta hiç birebir tekrar olmadığını varsaymıştı. Tarihsel 2020 kaynak makbuzu **533.380 tekrarı** doğruladı. Son kontrol, yeniden yükleme yapmadan arşiv hash'iyle kaydı buldu. 24 şirket ayının gerçekleşen USD cirosu, önceki geliştirme kaynak makbuzuyla sent düzeyinde eşleşti. 2025 test kayıtları bu işletim testinde kullanılmadı ve model eğitilmedi. [Aktarım kanıtı](multiyear-evidence.json)

## Kayıtlı sonuç gecikmesi, bellek ve CPU

Aynı test ortamında saklı özgün tahmin için 10 ısınma çağrısından sonra 100 GET ölçüldü. Medyan **70,36 ms**, p95 **112,24 ms**. Tek istemciye ve kullanılan sentetik gösterim kaydına aittir. RAD'ın 3 saniyelik yerel gösterim hedefi bu ölçümde karşılandı. [Gecikme kaydı](runtime-evidence.json)

Bu çok yıllı koşunun ilk kaynak örnekleri, son kontrolün arşiv tekrarı varsayımına takılması nedeniyle dışa aktarılmadı. İzlenebilir CPU ve bellek örnekleri önceki ayrı **2.587.992 işlemli 2024** koşusuna aittir. O koşuda API/worker örneklenen tepe çalışma kümesi 97,34 MiB, PostgreSQL süreç grubu 373,73 MiB ve gözlenen toplam CPU süreleri sırasıyla 21 ve 29 saniyeydi. Paylaşılan PostgreSQL bellek sayfaları birden çok süreçte sayılabilir. [Önceki yerel performans kaydı](../PERFORMANCE-REPORT.md)

## Ölçüm sınırı

Gerçek 2019–2020 ham satırları uygulama üzerinden tek seferde işlendi. Tam çok yıllı kaynak arşivini bütün kolonlarıyla yükleme, farklı iş yüklerinin eşzamanlı çalışması ve Linux/Compose performansı ayrı doğrulama gerektirir. Tek yürütüm sonuçları kapasite vaadi oluşturmaz.
