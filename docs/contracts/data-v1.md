# Canonical veri sözleşmesi v1

Kaynak: yol haritası F00.03–05, §7; SDD ayrıntılarının uygulama sözleşmesi.
Ana hedef aylık gross positive-sale revenue, para birimi GBP. İadeler düşülmüş net gelir değildir.
quantity ikinci hedeftir; ilk demo kapsamına dahil değildir.

## Kapsam

company için entity_id null; country/product/customer için boş olmayan string gerekir.
country kaynak ülke etiketidir; müşteri ikamet veya teslimat ülkesi olarak yorumlanmaz.
Eksik customer_id/country şirket ve ürün toplamlarından satır düşürmez; ilgili boyut toplamı daha küçük olabilir.
Kimlikler string kalır; product_id başındaki sıfırlar korunur.

## CSV

UTF-8 (BOM kabul edilir), virgül ayırıcı, standart çift tırnak escaping, tek başlık satırı.
Kolon sırası: sale_date,invoice_no,product_id,customer_id,country,quantity,unit_price,revenue,source_sheet,source_row,description.
description kolonu bulunur, değeri boş olabilir. customer_id/country boş hücreleri null'dır; "null"/"Unknown" üretilmez.
Diğer alanlar zorunludur. String kenar boşlukları canonical üretimde temizlenir; iç boşluklar korunur.
sale_date tam YYYY-MM-DD biçiminde geçerli takvim tarihidir. Adapter kaynak yerel takvim tarihini korur; UTC kaydırması yapmaz.
quantity ve source_row pozitif tamsayıdır. C/c ile başlayan iptal faturaları canonical dosyada reddedilir.
source_sheet + source_row dataset içinde benzersizdir; source_row fiziksel kaynak satırıdır.
Farklı kaynak anahtarına sahip aynı içerikli işlemler korunur.

Para politikası positive-sales-gbp-v1: noktalı, üssüz pozitif decimal; en fazla 4 ondalık basamak.
unit_price/revenue DB hedefi NUMERIC(20,4); en fazla 16 tam sayı basamağı.
revenue = quantity × unit_price tam decimal eşitliği; sessiz yuvarlama yok.
Kaynakta 4 haneden yüksek fiyat hassasiyeti görülürse adapter durur, profil sonrası politika sürümlenir.
Canonical üretim 4 basamak yazar; importer 0–4 basamak kabul eder. API decimal değerleri string döndürür.

## Metadata ve atomiklik

Multipart file yanında metadata JSON:
schema_version, policy_version, canonical_sha256, currency, date_convention, source, coverage.
source: kind (synthetic/generic/uci), raw_sha256 (nullable), url/citation/license (nullable), adapter_version (nullable), exclusion_manifest (nullable).
Genel CSV için UCI kaynağı veya hash uydurulmaz. Sunucu canonical_sha256'yı yüklenen byte'lardan doğrular.
coverage: complete_months, partial_months, unknown_months (YYYY-MM dizileri); kümeler çakışamaz.
Bu listeler dışında kalan aylar unknown sayılır; sadece satır yokluğundan sıfır ay çıkarılmaz.
UCI ay kapsamı ve sayfa kesişimi [F02 profilinde](../evidence/F02.md) doğrulandı.
Dataset snapshot/policy/coverage değişmez.

Tek hatalı satırda bütün dosya reddedilir: committed_count=0; valid_count ayrı raporlanır.
Aynı canonical hash tekrarında 409 DuplicateImport; var olan dataset referansı döner.
Aynı dataset içinde yinelenen kaynak anahtarı ValidationFailure'dır.
Dataset, satışlar ve başarı özeti tek PostgreSQL transaction'ında yazılır. Yazma hatasında snapshot geri alınır ve başarısız deneme ayrı transaction ile kaydedilir. Aynı CSV hash'i eşzamanlı gönderimde de tek snapshot oluşturur.
