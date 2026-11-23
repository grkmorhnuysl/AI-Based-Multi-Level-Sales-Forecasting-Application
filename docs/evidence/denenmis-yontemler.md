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
