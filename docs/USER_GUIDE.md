# Satış tahmini nasıl hazırlanır?

Ana sayfada **Örnek tahmini aç** ile doğrudan sentetik şirket tahminine geçebilirsiniz. İlk açılışta model eğitilir. Aylık grafikte bir sütuna dokunun veya önceki ve sonraki ay düğmelerini kullanın. Gelecek aylar geçen yılın aynı ayıyla karşılaştırılır. Dönem menüsünde bir doğrulama yılı seçerseniz o tarihteki tahminle gerçekleşen satış ve mutlak hata gösterilir.

Performans kartları tüm doğrulama aylarını özetler. ±%10 göstergesi, tahminin gerçekleşen tutardan en fazla %10 saptığı ayların oranıdır. Gerçekleşen tutar sıfırsa yalnız sıfır tahmini başarılı sayılır. Bu gösterge model seçimini etkilemez. Ayrı son kontrol yılı bu orana katılmaz.

**Uzun demoyu aç** seçeneği, 2016–2023 arasında 96 aylık sentetik satış içerir. Otomatik eğitimde şirket için beş doğrulama yılı kullanılır. 2023, seçim sonrası kontrol için ayrılır. Ürün kapsamında C kodunu seçerek üç ayda bir görülen talepte hangi yöntemlerin etkinleştiğini inceleyin. Örneği [üretim betiği](../scripts/build_automl_demo.py) ile yeniden oluşturabilirsiniz. Bu veriden gerçek satış başarısı çıkarılamaz.

1. [Kurulumu](REPRODUCIBILITY.md) tamamlayın. **Demoyla başla** seçeneğini kullanın veya **Kendi satış dosyamı yükle** üzerinden kanonik CSV ve eşleşen JSON dosyasını seçin. Örnekler [data/fixtures](../data/fixtures) altındadır. Şema pozitif GBP satışlarını kabul eder. Dosya boyutu sınırı 128 MiB'dir.
2. **Satış geçmişini aç** ile tarihleri, tam ve kısmi ayları, eksik müşteri ve ülke bilgilerini kontrol edin. Satış kaydı eksik bir ayı metadata içinde tam göstermeyin. Tam ayda kayıt yokluğu sıfır satış anlamına gelebilir.
3. **AutoML ile karşılaştır** bağlantısına girin. Şirket toplamıyla başlayabilir veya ek ayarlarda bir ülke, ürün veya müşteri seçebilirsiniz. **Seri özellikleri ve model uygunluğu** hangi yöntemlerin neden devre dışı olduğunu açıklar.
4. **Otomatik eğitim** önerilen başlangıçtır. Hızlı mod kısa demo için uygundur. Kapsamlı mod daha fazla doğrulama ve uygun geçmişte parametre taraması yapar. Manuel mod seçtiğiniz yöntemi deneysel kaydeder. SES için yeni gözlem ağırlığını 0,1–0,9 arasında seçebilirsiniz. Klasik eğitim eski araştırma akışını kullanır.
5. **Tahmini hazırla** düğmesiyle başlayın. Tamamlanan aday sayısı worker kayıtlarından gelir. **Model değerlendirmesini aç** ile sonuçları sıralayın, süzün ve adayın durum hücresini açın. WAPE toplam satışa göre mutlak hata oranıdır. MAE ortalama tutar hatasıdır. RMSE büyük sapmalara daha çok ağırlık verir. Pozitif bias fazla, negatif bias düşük tahmin demektir.
6. **Önerilen yöntem** boşsa yeterli kanıt yoktur. Demo yalnız bir başlangıç sunar. En düşük hatalı yöntem ile bu kayıt için kullanılan yöntem farklı olabilir. **Model sürümleri** etkin kaydı gösterir. Manuel seçim için doğrulama sorusunu okuyun. Önceki sağlam sürüme dönebilirsiniz.
7. **12 aylık tahmini aç** ile son tam aydan sonraki 12 tutarı inceleyin. **Kayıtlı tahminler** üzerinden daha sonra aynı kayda dönün. Aynı veri ve ayarlarda yeniden eğitim işaretlenmediyse uygun kayıt tekrar kullanılır.
8. Yeni dosyada aynı kaynak kimliğini ve eski geçmişi koruyun. Veri kalitesi ekranındaki izlemeyi veya eski tahminde **Yeni satışlarla performansı izle** bölümünü kullanın. Uyarı varsa yeni veriyle eğitimi inceleyin. [İzleme eşikleri](MODEL_DEPLOYMENT.md).

Sunum rehberini açmak için ana sayfa adresinin sonuna `?sunum=1` ekleyin. Savunmada önce veri kapsamını, sonra tek başlangıçtan 12 ayın nasıl üretildiğini, son olarak en düşük WAPE ile terfi kararı arasındaki farkı gösterin.
