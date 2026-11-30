# Performans raporu

Windows native, PostgreSQL 16 ve localhost API. Ayrı finalizasyon veritabanı kullanıldı. Girdi, yereldeki 2024 resmî Iowa ZIP kopyasıdır. SHA-256 `3217c0d6abdbdbfe3e267a8a1c8cf004873d4552198b56a055bc834b1877ad69`.

| Ölçüm | Sonuç |
| --- | ---: |
| Arşiv | 551.568.920 bayt |
| Okunan satır | 2.590.975 |
| Kabul edilen pozitif işlemler | 2.587.992 |
| Pozitif satış dışı | 2.983 |
| Birebir tekrar | 0 |
| İlçe eşleşmesi eksik, şirket kapsamına dâhil | 422 |
| HTTP aktarım ve doğrulama toplamı | 170,923 sn |
| Backend aktarım süresi | 167,723 sn |
| Bu süre içinde aylık toplulaştırma | 10,715 sn |
| Şirket seasonal naive eğitim hesaplaması | 0,011 sn |
| Eğitim işini açma ve sonuç alınması | 0,539 sn |
| 12 aylık tahmin kaydı | 99,89 ms |
| Geçmiş API isteği | 67,98 ms |
| Kayıtlı sonuç API p95, 40 ölçüm | 102,54 ms |
| Chrome, gerçek veri geçmiş grafiğinin görünmesi | 1.228 ms |
| Test veritabanı, aktarım öncesi → sonrası | 13.573.143 → 432.847.895 bayt |

## İşlem kaynakları

Aynı hash ile yeni boş test DB’sinde ikinci ölçüm 58,823 sn HTTP aktarımı ve 4,825 sn aylık toplulaştırma verdi. İşlem ağacı 65,274 saniyede 67 kez örneklendi.

| Ölçüm | Sonuç |
| --- | ---: |
| API ve worker toplam CPU süresi | 21,00 sn |
| PostgreSQL gözlenen toplam CPU süresi | 29,00 sn |
| Gözlenen ortalama tek çekirdek eşdeğeri | %76,59 |
| API ve worker gözlenen tepe çalışma kümesi | 97,34 MiB |
| PostgreSQL süreç grubu gözlenen tepe çalışma kümesi | 373,73 MiB |
| İkinci koşu kayıtlı sonuç API p95, 40 ölçüm | 176,37 ms |

Çalışma kümesi RSS toplamıdır. PostgreSQL süreçleri arasında paylaşılan sayfalar birden çok kez sayılabilir. Kısa ömürlü sorgu süreçleri ve örnekler arasındaki tepeler eksik ölçülebilir. İki koşunun süreleri kendi kanıtlarıyla tutuldu. [Makine okunabilir kayıt](performance.json)

Tek arşiv testinde şirket seasonal naive yöntemi 2025-01 başlangıcında çalıştırıldı. 2025 gerçekleşmeleri yüklenmedi. Bu ölçümler yerel aktarım ve API kapasitesini gösterir.

## Gerçek geliştirme paneliyle model eğitimi

2019-01–2023-12 döneminin 270.702 pozitif aylık gözlemi, korunan geliştirme panelinden ayrı PostgreSQL test veritabanına COPY ile 4,016 saniyede alındı. Panel SHA-256 `8a9efc65877457d31f2e7c0e863e29efdfd8b7006f4b12f7832bea67eccde9d6`. Şirket reel modeli için 2023-12-31 ALFRED CPIAUCNS vintagesi kullanıldı. Başlangıç 2024-01-01. Dört model fallback kullanmadan tamamlandı.

| Kapsam | Yöntem | Seri | Eğitim | 12 aylık bir seri, kaydet ve oku |
| --- | --- | ---: | ---: | ---: |
| Şirket | Sönümlü reel düzey | 1 | 0,102 sn | 4,41 ms |
| İlçe | Takvimli CatBoost | 99 | 0,234 sn | 3,91 ms |
| Ürün | Takvimli CatBoost | 2.953 | 3,130 sn | 57,56 ms |
| Mağaza | Satış tabanlı CatBoost | 1.931 | 1,646 sn | 33,02 ms |

Model süresi worker kaydındaki değerdir. Kaydetme ve okuma süreleri servis katmanı üzerinden ölçüldü. 2024 gerçekleşmeleri bu çalışmaya alınmadı. Beş yıllık ham satırların tek UI yüklemesi ve eşzamanlı kullanıcı yükü ölçülmedi.
