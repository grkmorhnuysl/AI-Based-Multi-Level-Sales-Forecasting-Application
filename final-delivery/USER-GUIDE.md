# Kullanıcı kılavuzu

## Online Retail II

Kanonik GBP satış CSV’si ve metadata JSON’unu **Veri Yükleme** sayfasından aktarın. Satır hataları varsa düzeltip yeniden deneyin. **Satış Geçmişi** bölümünde ay, kapsam, kimlik ve ciro/adet ölçüsünü seçin. Trend ve mevsimsellik kartı yalnız tamamlanmış gözlemleri kullanır. Model eğitimini başlatın, **Tahmin Gezgini** üzerinden şirket, ülke, ürün veya müşteri ve mali yıl seçin. Sonuçlar kayıtlı tahminlerde ve CSV dışa aktarımında bulunur.

**Model Eğitimi** menüsündeki XGBoost seçeneği, uygun bir ülke, ürün veya müşteri seçildiğinde aynı kapsamın kohortunda iki baseline ile karşılaştırma yapar. En az 20 uygun seri ve 100 eğitim satırı gerekir. Tamamlanan işin **Model değerlendirmesini aç** bağlantısı aday ve baseline metriklerini gösterir. **Mali yıl tahmini oluştur** bağlantısı yayımlanmış demo modelini kullanır. Adayın doğrulama sonucu bağımsız test performansı olarak kullanılamaz.

## İsteğe bağlı Iowa

1. Menüde **Iowa** sekmesini açın. Kaynak sürümü ve veri kümesi adıyla CSV ya da ZIP seçin. Yayıncı veya ekip manifestindeki SHA-256’yı girin.
2. Veri kümesini, şirket/ilçe/SKU/mağaza kapsamını ve başlangıç ayını seçin. Alt kapsamlarda seri kimliğini arayın. İlçe FIPS ve mağaza kimliği kaynak etiketleridir.
3. Seasonal naive, naive veya Aşama 5 yöntemiyle eğitimi başlatın. Worker kuyruğu tamamlanınca gerçek yöntem, varsa fallback, eğitim dönemi, model sürümü ve ölçülebilen geliştirme metrikleri görünür.
4. 1–12 ay seçip tahmini kaydedin. Gerçekleşen USD satışları ve kaydedilmiş tahmin birlikte grafikte açılır. Var olan kayıtlar yeniden seçilebilir. Aralıklar yeterli geliştirme kalibrasyonu varsa görünür ve belirsizliği ifade eder.
5. Bir senaryo seçin. Talep ve fiyat değişimini yüzdeyle, sınırlı bölge istiyorsanız Iowa FIPS kodlarıyla girin. Koşullu sonuç ayrı saklanır. Baz tahmin ve CSV aynı kalır.

Daha yeni gerçekleşmelerle güncellemek için yeni bir başlangıç ve model kaydı oluşturun. Eski başlangıç ve tahmin kayıtları kendi tarihçesinde kalır. Uygulamadaki geliştirme skoru, mühürlü araştırma testinden ayrı gösterilir. [Bilinen sınırlar](KNOWN-LIMITATIONS.md)
