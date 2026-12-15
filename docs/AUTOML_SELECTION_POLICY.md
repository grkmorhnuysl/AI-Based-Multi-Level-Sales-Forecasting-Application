# automl-v1 seçim ve terfi politikası

## Karşılaştırma

Her iş tek bir varlık, aylık GBP ciro ve tek başlangıçtan üretilen 12 ay içindir. İlk satış öncesi dönemler dışarıda kalır. İlk satıştan sonra satış kaydı olmayan ay yalnız metadata tam kapsam beyan ediyorsa sıfırdır. Kısmi veya bilinmeyen aylar dolguya girmez. Arada boşluk varsa sondaki kesintisiz bölüm kullanılır.

| Tam ay | Kullanılabilir kanıt |
|---|---|
| 0–11 | Eğitim reddedilir |
| 12–23 | Yalnız uyum ve tahmin, doğrulama yok |
| 24–35 | Bir tam doğrulama, ayrılmış test yok |
| 36 ve üstü | Son 12 ay seçimden ayrılır. Yalnız karar kilitlendikten sonra geriye dönük kontrol yapılır |
| 60 ve üstü | En az üç örtüşmeyen başlangıç mümkün |
| 72 ve üstü | İlk eğitim kesiti en az 24 ay, iç doğrulama ve ağaçlar mümkün |

Ayrılmış blok çıkarıldıktan sonra sondan 12'şer ay geri gidilir. En az 12, kalan tarihçe 60 aya ulaştığında en az 24 eğitim ayı bırakılır. Hızlı mod en fazla 3, otomatik ve manuel 5, kapsamlı 8 başlangıç kullanır. Eğitim başlangıcı sabit, bitişi ileri doğru genişler. Doğrulama hedefleri örtüşmez. Aynı seriye ait olduklarından bağımsızlık varsayılmaz.

Uygunluk ilk eğitim kesitinde sabitlenir. Sonraki fiyat, adet, satış veya kampanya gerçekleşmeleri girdi olamaz. Ağaçlar yalnız kapanmış hedeflerden öğrenir, ileri adım girdilerini kendi tahminleriyle günceller. Parametre ve karışım ağırlıkları sadece o kesit içinde bitmiş alt pencerelerden öğrenilir. Dağılımı gösteren tam geçmiş profili karar eşiklerini ayarlamaz. Son blokla hiperparametre ayarı yapılmaz. Veriyi tanıyan bir kullanıcı manuel olarak tekrar denediğinde sonuç bağımsız sayılmaz.

## En düşük hata ve öneri

Hata tahmin eksi gerçekleşendir. Birleşik WAPE, mutlak hatalar toplamının toplam satışa oranıdır. Ortalama WAPE başlangıç yüzdelerine eşit ağırlık verir. Bias işaretli hatalar toplamının toplam satışa oranıdır. MAE hatanın mutlak değerini, RMSE kareler üzerinden büyük hataların etkisini gösterir. MASE ve RMSSE ölçekleri her eğitim kesitindeki ardışık ay farklarından hesaplanır. Sıfır paydalı yüzde ve ölçekler tanımsız kalır.

**Kazanan** hesaplanabilir en küçük birleşik WAPE'ye sahip adaydır. **Öneri** aşağıdaki koşulların tümünü geçenler arasında aynı sıralamayla belirlenir. Eşitlikte kayıt sırası korunur.

- En az üç başlangıç, her birinde tanımlı WAPE, hem ortalama hem birleşik WAPE en çok %30.
- Mutlak toplam bias en çok %10. %25 WAPE ve %5 mutlak bias ideal hedeflerdir.
- Başlangıçların en az %80'inde WAPE en çok %30. Başlangıç WAPE'lerinin popülasyon standart sapması en fazla 10 yüzde puanı. Son sınır bu sürümün ihtiyatlı proje tercihidir.
- Mevsimsel naife ve varsa korunan AutoML yöntemine karşı ayrı ayrı en az %5 MAE azalışı, RMSE artışı yok. Sıfır referans MAE'sinde terfi yok.

Öneri yoksa referans korunur. İlk 24 aylık şirket serisinde klasik seçimin ilk altı doğrulama ayındaki MAE kuralı, eşitlikte mevsimsel naif uygulanır. Bu kural yalnız yedek seçimi içindir. AutoML tablosundaki ufuk 12 ay kalır. Manuel seçim deneysel kaydedilir. Kullanıcı geri dönüşle deneysel sürüm etkinleştirirse bu işlem yeni başarı kanıtı üretmez.

**Kanıt sınırı** — Üretim işareti aynı seri için uygulama eşiğinin sonucudur. [D01](decisions/D01-evaluation-policy.md) kapsamındaki bütün ürün kohortu, segment bozulum sınırları ve bağımsız test kabulü ayrı bir araştırma kararıdır. AutoML bu kabulü vermez. Son blok seçimi değiştirmez ve bağımsız test olarak sunulmaz. UK MMO 2025, Iowa 2022 sonrası ve tüketilmiş Iowa 2021 bu iş akışında kullanılmadı. Kaynak kimliğinde Iowa veya UK-MMO bildirilen veri reddedilir. Yanlış etiketli dosyaların soyunu sistem kendiliğinden kanıtlayamaz.

En az beş doğrulama başlangıcında her ufuk için gerçekleşen eksi tahmin kalıntılarının sıfırı da kapsayan alt ve üst uçları yeni nokta tahminine eklenir. Alt sınır sıfırda kesilir. Bu tarihsel hata bandına olasılık veya kapsama garantisi verilmez.
