# Ürün cirosu tahmini — tekrar denenmeyecek ayarlar

Online Retail II, 2.403 ürün. Bir ay ilerisi için hedef en fazla %25 WAPE ve ±%5 toplam sapma. Aşağıdaki kararlar aynı veri, tahmin ufku ve ayarlar için geçerli. Aralık 2010–Mayıs 2011 seçim, Haziran–Kasım 2011 daha önce görülmüş kontrol dönemi.

| Denenen yöntem | Neden aynı şekilde tekrarlamıyoruz? |
|---|---|
| Üç ve altı aylık basit ortalama, TSB (0,20) | Bir ay ileriye ürün doğrulamasında WAPE sırasıyla %81,51, %90,17 ve %83,05. |
| Son 12 ay medyanı | Aylık kontrolde %56,02 WAPE. Kıyas modeli olarak yeterli, %45,82 veren referansın gerisinde. |
| Geçen yılın ürün payı ve stok koduna göre varyant grupları | Ürün payı seçimde %53,30 verdi, kontrolde %45,86 ile referansı geçemedi. Varyant gruplaması seçimde daha zayıftı. |
| Sekiz haftalık satış düzeyi, dört haftalık ürün payı, adet × geçmiş fiyat | En iyi seçim WAPE’si sırasıyla %53,72, %55,28 ve %56,01. Hiçbiri ürün payı adayını geçmedi. |
| Büyük faturaları ayırma ve geçmiş müşteri sepetine dağıtma | Yüksek cirolu ürünlere uygulandı. Tüm ürünlerde kontrol WAPE’si sırasıyla %46,01 ve %46,69 oldu. |
| Büyük faturaları ayırıp tekrar alışveriş ve günlük hareketleri ekleme | Kontrol %45,77. Referansa göre yalnızca 0,05 yüzde puan kazanç. bağımsız doğrulama yok. Küçük kazanç kayıtta tutuldu. |
| Ürün açıklamalarındaki ortak kelimelerle benzer ürünleri eşleştirme | En fazla 12 benzer üründen mevsimsellik aktarıldı. Kontrol %46,77 WAPE, sapma −%3,56. Referanstan 0,95 yüzde puan kötü. |
| Son 12 haftanın günlere göre satış dağılımıyla takvim düzeltmesi | Referans %45,82’den %45,79’a indi, sapma −%3,79. Tek başına önceki %45,77 sonucunu geçemedi. |
| Son on işlem günündeki satış sıklığı artışını ileri taşıma | Kontrol WAPE’si tek başına %46,16, satış arasıyla birlikte %45,98. Önceki %45,73 düzeyini geçemedi. |
| Son 15 işlem günündeki satışlı gün cirosunu ileri taşıma | Kontrol %47,95. Sıklık ve satış arasıyla birlikte %48,84. Geçici yüksek tutarlar nedeniyle oluşmuş olabilecek fark ayrıca doğrulanmadı. |
| Ürün hatasını tam kuvvetle düzeltme veya medyan hatayı tutar olarak ekleme | Üç ve altı aylık tam düzeltme kontrolde %45,04 ve %45,68 verdi. Tutar ekleme %45,58, mevcut yöntemle eşit karışımı %44,86. Üç aylık ölçülü düzeltme %44,76 verdi. |
| Altı aylık hata yönü ve toplam cirodaki yakın dönem kayması | Eşit ağırlıkla kontrol %44,82. Yakın aylara ağırlıkla %44,75 elde edildi ama seçim WAPE’si %52,27 ile referansın %51,91 değerinden kötüydü. Toplam kayma eklenince kontrol %44,82 oldu. |
| Tahmini ciro dilimine göre ağırlıklı medyan düzeltmesi | Seçim %51,85 ile biraz iyileşti. Kontrol %44,81 ile önceki %44,76 düzeyinden kötüydü. |
| Hacim ve seyreklik segmenti seçimi, tek çarpanlı medyan | Altı ayı tek seferde tahmin ederken ürün kontrolü %62,31 ve %62,69. düz medyan %61,56. |
| Altı ayı tek seferde tahmin ederken seriye göre medyan veya mevsimsel yöntem seçme | Ürün kontrolünde %70,88 WAPE. sabit medyan %61,56 verdi. Bu sonuç farklı tahmin ufkuna ait. |

Yeni bir denemede kullanılan ek bilgi veya değişen varsayım ile aynı dönem ve ufuktaki karşılaştırmayı kaydet. WAPE ile birlikte toplam sapmayı da yaz.

Deney kayıtları → [Aylık ürün deneyleri](buyer-revenue.md) · [Sabit başlangıçlı medyan karşılaştırması](forecast-promotion.md) · [Günlük satış sinyalleri](recency-revenue.md) · [Ortalama ve TSB](revenue-exploration.md) · [Segment seçimi](D04-baseline-comparison.md).

24 Kasım ek deneyleri — Haftalık başlangıçlarla ciro/adet eğitimi, müşteri-ürün sipariş aralığı ve katalog sözcüklerine dayalı mevsimsel endeks denendi. Aynı ayarlarla yeniden deneme gerekçesi bulunmadı. [Ölçümler](aylik-urun-yeni-adaylar.md)

## Ayın yedinci gününde ay sonu ciro tahmini · 25 Kasım 2026

Online Retail II, 2.403 ürün ve Haziran–Kasım 2011 döneminde 14.418 ürün-ay. Aralık–Mayıs arşivi veya ilgili tahmin anından önce kapanmış aylar aday seçiminde kullanıldı. Kontrol dönemi önceki deneylerde de incelendi. Beş puanlık hedefin sabit referansı **%32,367343 WAPE**. Kabul koşulu **en fazla %27,367343 WAPE ve ±%5 toplam sapma**. Aşağıdaki kararlar aynı veri, kesim ve ayarlar için geçerli. [Sonuçlar ve tekrar üretim komutları](../WAPE_30_ARASTIRMA_VE_DENEY_PLANI.md)

| Denenen yöntem | Sonuç ve tekrar deneme kararı |
|---|---|
| İlk 481 üründe büyük fatura payı ve alıcı takvimiyle işaretli hata düzeltmesi | Birleşik aday %32,3267 WAPE ve −%7,9596 sapma verdi. Toplamı koruyan dağıtım %32,8054, diğer ürünlere aktarım %32,9854 verdi. |
| İlk haftası sessiz ürünlerde 7 ve 14 günlük satış olasılığı ile pozitif tutar | %32,5753 WAPE ve −%4,2393 sapma. Satış sıklığına göre ayırıp eski iki parçalı modelin ek katkısını da sınayan seçim %32,4962 ile Huber’i geçemedi. |
| Sessiz düzenli ve seyrek ürünlere ayrı toplam çarpanları | %32,3686 WAPE, ortak çarpan %32,3673. Ayrı çarpanlar ek katkı sağlamadı. |
| Haftalık kesimlerden ortak XGBoost ve LightGBM, ürün kodu, yakın dönem ağırlığı ve kantil dağıtımı | XGBoost seçimi %32,3976 verdi. Kategorik ürün kodlu ve kantilli koşularda geçmişe dayalı seçim temel tahmini korudu. Yüksek cirolu ürünlerle sınırlanan düzeltme %32,4047 verdi. |
| 60 arşiv tahminini geçmiş hataya göre karıştırma | Geçmiş kapanışlarla seçilen karışım %32,3938 WAPE verdi. Kontrol gerçekleşmelerini kullanan tanısal karışım bile ±%5 sapma içinde %32,2658 verdi. |
| Katalog komşularıyla yıllık büyüme ve geçen yılın aynı haftalarındaki ürün sezonu | En düşük pozitif düzeltmeler sırasıyla %32,8931 ve %33,0914 WAPE. Geçmiş ay seçimi her iki koşuda sıfır ağırlık verdi. |
| İlk hafta temposuyla aylık toplamı yeniden tahmin etme | Sapma −%4,91’den −%4,52’ye yaklaştı, ürün WAPE’si %32,5087’ye yükseldi. Ay, hacim dilimi ve ilk hafta satış durumuna göre 100 gruba sonradan en uygun çarpanı veren tanı %31,5382’de kaldı. |
| Tekrar siparişlerde sepet benzerliği ve büyük alıcıların satın alma döngüsü | Sepet benzerliği %32,4548 WAPE verdi. Satın alma döngüsüne geçmiş ay seçimi sıfır ağırlık verdi. |
| Düzenli ve diğer alıcılarda satış temposu | %33,1494 WAPE. İlk 100 üründe, tanımlanan düzenli alıcıların kalan ciro payı aylara göre %16,60–%21,96 aralığında. |
| Büyük faturaların geliş aralığı ve ürün bazında fiyat-adet tepkisi | Büyük fatura aralığına geçmiş ay seçimi ağırlık vermedi. Ürünün geçmiş fiyat-adet ilişkisini kullanan aday %32,4183 verdi. |
| Satış kesintisi sonrası toparlanma ve ilk hafta günlük desen eşleştirmesi | Sırasıyla %32,4442 ve %32,4739 WAPE. Mevcut tahmin daha düşük hata verdi. |
| Yurt içi, yurt dışı ve kimliği eksik alıcılar için ayrı ürün takvimi | %32,3129 WAPE. Ortak takvimli %32,2798 adayının gerisinde. |
| Ürünler arası ortak talep hareketi ve arşiv modellerinin ayrışmasına dayalı hata düzeltmesi | Sırasıyla %32,5511 ve %32,6592 WAPE. İki düzeltme de güncel takvimli tahmini geçemedi. |
| Stok kodu ailesinde ilk hafta payının kalıcılığı | 576 ürün kapsandı. Öğrenilen aile katsayısı ve ortak katsayı için en iyi pozitif ayarlar sırasıyla %32,2904 ve %32,2871 verdi. Seçim sıfır ağırlık verdi. |
| Sıra dışı haftalara sınırlı ağırlık veren yerel seviye modeli | Seçilen aday %33,4697 WAPE. Yalnız sıra dışı hafta etkisinin eklenmesi iki erken tahmin arşivinde de sıfır ağırlık aldı. Kontrol aylarından sonra görülen %32,1908 yeni doğrulanmış aday sayılmadı. |
| Ürün hatası medyanı, işaret tutarlılığı ve ardışık ay hatası | Medyanın seçilen ayarı %32,8992, öğrenilen ardışık ay düzeltmesi %32,3129 WAPE verdi. İşaret tutarlılığı filtresi de referansı geçemedi. |
| İlk hafta alıcı sayısı ve alıcı başına tutarı ayırma | Seçilen aday %32,2823 WAPE, referans %32,2798. Sonradan görülen %32,2739 seçilen ayara ait değildi. |
| Fatura sıklığı ve fatura başına tutarın kalıcılığını ayrı öğrenme | İki erken arşiv sıfır ağırlık seçti. Sonradan görülen %32,1568, kontrol öncesi seçimle desteklenmedi. |

**Korunan zincir.** Huber tahmini %32,4960 WAPE verdi. Sessiz ürünlere ortak ciro payı düzeltmesiyle %32,3673, tekrar sipariş adediyle %32,3283 ve alıcıya özgü fiyatla %32,3236 elde edildi. Haftanın günü ve ayın son beş günü düzeltmesiyle en iyi tarihsel aday **%32,2798 WAPE ve −%4,9149 toplam sapma** verdi. Bu ayarlar karşılaştırma zinciri olarak kayıtta tutuluyor.

**Açık sipariş deneyi veri bekliyor.** Gelecekte kesilen faturaları örnekleyen kapsama simülasyonu tanı amaçlı tamamlandı. Gerçek tahmin deneyi için aynı perakendecinin Aralık 2010–Kasım 2011 dönemine ait tarih damgalı açık sipariş geçmişi ve aylık kapsam dosyası gerekiyor. [Veri sözleşmesi](aylik-ciro-acik-siparis.md)
