# Gereksinim ve kabul kanıtları

Eşlemeler yol haritasının 11.2 bölümünü izler. Sorumlu, beklenen ve
gözlenen sonuç ile fixture veya fixture üreten kaynak SHA-256 değerleri
[T01–T12 kayıt dosyasındadır](evidence/test-register.json). Son RAD sürümü
ekip teyidine tabidir.

| Gereksinim | Kabul | Kanıt |
| --- | --- | --- |
| FR-01–03 · UC-01/02 | T01/T02 | [Aktarım](evidence/F03.md), [tarayıcı yürüyüşü](evidence/F10.md) |
| FR-04/05 · UC-03 | T03/T09 | [Aylık geçmiş](evidence/F04.md), [tarayıcı yürüyüşü](evidence/F10.md) |
| FR-06 | T04 | [Zaman sınırları ve özellikler](evidence/F09.md) |
| FR-07/08 · UC-04 | T04/T05/T07 | [Deney](evidence/F09.md), [iş kuyruğu](evidence/F06.md) |
| FR-09/10 · UC-05 | T06 | [Şirket tahmini](evidence/F07.md), [dört kapsam](evidence/F08.md) |
| FR-11 · UC-06 | T03/T06 | [Ülke tahmini](evidence/F08.md), [tarayıcı yürüyüşü](evidence/F10.md) |
| FR-12 · UC-07 | T03/T06 | [Ürün tahmini](evidence/F08.md), [tarayıcı yürüyüşü](evidence/F10.md) |
| FR-13 · UC-08 | T03/T06 | [Müşteri tahmini](evidence/F08.md), [tarayıcı yürüyüşü](evidence/F10.md) |
| FR-14/15 · UC-09 | T07/T08 | [Kalıcı işler](evidence/F06.md), [kayıt değişmezliği](evidence/F11.md) |
| FR-16 · UC-10 | T09 | [Karşılaştırma ekranı](evidence/F10.md) |
| FR-17 · UC-11 | T05/T09 | [Metrikler](evidence/F09.md), [değerlendirme](evidence/F10.md) |
| FR-18 | T01–T12 | [Test kaydı](evidence/test-register.json), [temiz Compose ve restore](evidence/F12.md). Ekip üyesiyle kurulum açık. |
| FR-19/20 | İleri çalışma | İlk teslim kapsamı dışında. |
| NFR-01 | T09 | [Arayüz ve klavye kontrolleri](evidence/F10.md) |
| NFR-02/10/11 | T02/T04/T06/T07/T08 | [Test kaydı](evidence/test-register.json) |
| NFR-03 | T10 | [Yerel performans](evidence/F11.md) |
| NFR-04/05/06/08/12 | Sözleşme testleri ve T12 | [Dayanıklılık](evidence/F11.md), [geri yükleme](evidence/F12.md) |
| NFR-07/09 | T11 ve atıf | [Veri lisansı](evidence/F02.md), [girdi ve log denetimi](evidence/F11.md) |
