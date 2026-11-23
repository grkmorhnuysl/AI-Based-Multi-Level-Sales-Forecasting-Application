# D09.01 — Regresyon ve geri yükleme

23 Kasım 2026, kaynak: `ec66f80`.

| Kontrol | Sonuç |
| --- | --- |
| Python 3.12 backend, PostgreSQL 16 ile | 98 geçti, 0 atlandı. Önceki oturumda atlanan 22 DB testi dahil. |
| Ruff lint ve format | Başarılı. |
| Node sözleşme testleri ve frontend üretim derlemesi | 6 test geçti, build başarılı. |
| Playwright Chromium | 9 geçti. Canlı CSV → API → worker → kayıtlı tahmin, hata ve polling akışları dahil. |
| Compose yedekleme ve geri yükleme | PostgreSQL ve model dosyaları boş bir Compose projesine geri yüklendi. Kayıtlı 12 aylık tahminin HTTP yanıt gövdesi birebir eşleşti. |

Testler yalıtılmış Compose projelerinde sentetik demo verisiyle çalıştı.
Bu kayıt bağımsız model doğruluğu veya ekip üyesiyle teslim provası kanıtı değildir.
