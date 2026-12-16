type Note = [string, string, string];
type Guide = { title: string; intro: string; notes: Note[] };

const guides: Record<string, Guide> = {
  home: {
    title: "Veriyle başla",
    intro: "Aynı satış kayıtlarından şirket, ülke, ürün ve müşteri düzeyinde farklı sorulara yanıt arıyoruz.",
    notes: [
      ["Hazır veri setleri", "Şirket demosuyla akışı hızlıca göster. Online Retail II gerçek perakende kayıtlarını içerir ve ilk açılışı uzun sürebilir.", "[data-ready=company-demo]"],
      ["Gerçek satışlar", "Gerçek veri setinde hareketler düzensiz olabilir. Kapsamı ve tam ayları satış geçmişinde kontrol et.", "[data-ready=online-retail-ii]"],
      ["Kendi verin", "Satış satırları ve dosyayı tanımlayan bilgiler ayrı yüklenir. Böylece yanlış dosya çiftleri kontrol edilebilir.", "a[href='/upload']"],
      ["Hızlı sunum", "Daha önce hesaplanmış bir sonucu açarak eğitim süresini beklemeden grafiği anlatabilirsin.", ".page-links a:last-child"],
    ],
  },
  upload: {
    title: "Dosyaları doğrula",
    intro: "Tahminin güvenilirliği, satışların aynı biçimde okunmasıyla başlıyor.",
    notes: [
      ["Satış CSV’si", "Canonical, uygulamanın beklediği ortak sütun düzenidir. Her satır bir satış kaydını temsil eder.", "[name=file]"],
      ["Metadata JSON", "Verinin tanımını ve CSV’nin dijital özetini taşır. SHA-256, dosyanın değişip değişmediğini kontrol eder.", "[name=metadata]"],
      ["İçe aktarma", "İki dosyayı birlikte gönder. Hata çıkarsa bildirilen satır ve alanı kontrol et. Başarılı yüklemeden sonra satış geçmişini aç.", "button"],
    ],
  },
  history: {
    title: "Geçmişi oku",
    intro: "Önce neyi ölçtüğümüzü ve hangi ayların karşılaştırılabilir olduğunu kontrol ediyoruz.",
    notes: [
      ["Kayıt ve tam ay", "Kayıt sayısı satış satırlarını, tam ay sayısı verisi eksiksiz dönemleri gösterir. Eksik kayıt, sıfır satış anlamına gelmez.", ".summary"],
      ["Kapsam ve hedef", "Filtrelerden şirket, ülke, ürün veya müşteri seç. Kimlik tek seriyi belirler. Ciro sterlin (GBP), miktar satılan adettir. Başlangıç ve bitiş aylarını uygula.", "details:has([name=start])"],
      ["Aylık tablo", "Veri durumunu tutarla birlikte oku. Kısmi ayı tam ayla kıyaslamak yanıltabilir. Ardından uygun tahmin yöntemini seç.", ".table-scroll"],
    ],
  },
  "forecast-guide": {
    title: "İki farklı soru",
    intro: "Tahmin anında elimizde hangi bilgilerin bulunduğu, hangi yöntemi kullanabileceğimizi belirliyor.",
    notes: [
      ["Yıllık planlama", "Tek başlangıçta 12 aylık tahmin üretilir. Sonraki ayların gerçekleşmeleri bu tahmini değiştirmez.", ".forecast-goal:first-child"],
      ["Ay sonu güncellemesi", "Ay başladıktan sonra gözlenen satışlarla kalan günleri tahmin ederiz. Bu sonucun hatasını yıllık modelle karşılaştırmayız.", ".forecast-goal:last-child"],
      ["Uygunluk kontrolü", "Bir amaç ve veri seti seç. Yıllık akış eğitim aralığını, ay sonu akışı uygun ayları gösterir. Dosya onayı için gerçekten ay başında hazırlanmış tahmin gerekir.", ".guide-panel, .forecast-guide > .guide-data"],
    ],
  },
  training: {
    title: "Modeli hazırla",
    intro: "Geçmişteki başarısını ölçmeden daha karmaşık bir yöntemin daha iyi olduğunu varsaymıyoruz.",
    notes: [
      ["Kapsam", "Varsayılan şirket cirosudur. Ayarlardan başka bir düzey ve ilgili kimliği seçebilirsin. Uygun seri sayısı yeterli geçmişi bulunan kodları gösterir.", "details:has([name=scope])"],
      ["AutoML ve baseline", "AutoML uygun adayları otomatik karşılaştırır. Baseline, daha karmaşık modellerin aşması gereken basit referanstır. Manuel mod deneysel sonuç üretir.", "select[name=mode]"],
      ["Hazırlığı başlat", "Eğitim geçmişi modeli kurar, doğrulama dönemi yöntemleri karşılaştırır. Hazırlama düğmesi bir çalışma başlatır. Durum otomatik yenilenir.", "form button"],
    ],
  },
  trainingRun: {
    title: "Çalışmayı izle",
    intro: "Modelin hazırlanması ve gelecek aylara tahmin üretmesi iki ayrı işlem.",
    notes: [
      ["Durum", "Sırada veya çalışıyor durumunda bekle. Başarısız olursa açıklamayı kontrol edip ayarları gözden geçir.", ".guide-panel"],
      ["Model hazırsa", "AutoML sonraki 12 ayın tahminini başlatır. Klasik eğitimde başlangıç yılını sen seçersin.", ".actions"],
      ["Geçmiş performans", "Değerlendirmeyi açarak hangi yöntemlerin hangi dönemde karşılaştırıldığını göster.", "a[href^='/evaluation']"],
    ],
  },
  forecast: {
    title: "Başlangıcı sabitle",
    intro: "Bu ekranda mali yıl aralıkta başlıyor ve izleyen kasımda bitiyor.",
    notes: [
      ["Yıl seçimi", "Örneğin 2011 seçilirse Aralık 2011’den Kasım 2012’ye kadar 12 ayrı ay hesaplanır.", "input[type=number],select[name=year]"],
      ["Veri ve model", "Model kimliği eğitim sonucunu, veri kimliği satış kaynağını belirtir. Kapsamın ve ürün ya da müşteri kimliğinin modelle eşleştiğini kontrol et.", "details:has([name=model])"],
      ["Hesaplama ve kayıt", "Hazır modeli kullanarak ayrı bir tahmin kaydı oluştur. Aynı kaydı daha sonra Diğer işlemler menüsünden açabilirsin.", "form button"],
    ],
  },
  result: {
    title: "Sonucu yorumla",
    intro: "Önce kapsamı ve yöntemi, ardından toplamı ve aylara nasıl dağıldığını gösteriyoruz.",
    notes: [
      ["Yöntem ve toplam", "Toplam, aynı başlangıçtan üretilen 12 aylık tahminlerin toplamıdır. Yöntem açıklaması modelin hangi geçmişi kullandığını gösterir.", ".forecast-total"],
      ["Grafik ve büyüme", "Bir ay seç ve ciro ayrıntılarına bak. AutoML dönem menüsünden geçmiş tahminleri incele. Büyüme, tahmini toplamın önceki tam mali yıla göre değişimidir. Tahmin doğruluğunu ölçmez.", ".forecast-comparison"],
      ["Tablo ve ayrıntılar", "Aylık değerleri tabloda karşılaştır. Gerçekleşmesi henüz bilinmeyen ayları sıfır sayma. Ayrıntılardan modelin geçmiş hata ölçülerine geç.", ".table-scroll"],
    ],
  },
  "saved-forecasts": {
    title: "Bir sonucu yeniden aç",
    intro: "Kaydedilen tahminle aynı başlangıca ve aynı model çıktısına geri dönebiliriz.",
    notes: [
      ["Filtreler", "Veri kimliği kaynağı, kapsam kimin veya neyin tahmin edildiğini, hedef ise ciro ya da miktarı belirler.", "details:has([name=dataset_id])"],
      ["Sonuç listesi", "Başlangıç sütunu ilk tahmin ayıdır. Aç bağlantısı mevcut sonucu getirir. Önceki ve Sonraki ile sayfalar arasında gez.", ".table-scroll"],
      ["Doğrudan erişim", "Tahmin kimliği tek hesaplamayı, model kimliği ise onu üreten eğitimi belirtir. Bu alanda tahmin kimliğini kullan.", "details:has([name=id])"],
    ],
  },
  evaluation: {
    title: "Hatayı açıkla",
    intro: "Bir yöntemi ancak aynı ürünler, aynı dönem ve aynı tahmin ufkunda karşılaştırabiliriz.",
    notes: [
      ["Validation ve overfitting", "Doğrulama, geçmiş bir tarihte kurulan modelin sonraki aylarda denenmesidir. Geçmişi ezberleyip yeni aylarda başarısız olmak aşırı uyumdur. Bağımsız test için seçimde hiç görülmemiş veri gerekir.", "form"],
      ["Kapsam ve gözlem", "Kohort, önceden seçilmiş seri grubudur. Cutoff, kullanılabilen verinin son tarihidir. Gözlem sayısı ölçülen tahminleri gösterir. Altı aylık sonucu 12 aya genelleme.", ".summary"],
      ["MAE ve RMSE", "MAE ortalama mutlak hatayı GBP olarak verir. RMSE büyük hatalara daha çok ağırlık verir. İkisinde de düşük değer daha iyidir.", ".table-scroll"],
      ["WAPE, MAPE ve bias", "WAPE toplam mutlak hatayı toplam gerçekleşene böler. MAPE tek tek yüzde hataların ortalamasıdır ve sıfırda tanımsızdır. Pozitif bias fazla, negatif bias eksik tahmindir.", ".table-scroll thead"],
    ],
  },
  "day21-revenue": {
    title: "Ayı güncelle",
    intro: "Bilinen satışları sabit tutuyor, yalnız kalan günler için tahmin yapıyoruz.",
    notes: [
      ["Ay ve başlangıç dosyası", "Ay başında üretilen ürün tahminlerini yükle. CSV örneğini açarak tutar ölçeğini kontrol et. Hata değerlendirmesi için geçerli forecast_run_id gerekir.", ".month-update-format"],
      ["Takvim ve tempo", "Takvim gün dağılımını, tempo yakın satış hızını kullanır. Yönteme göre 17, 21 veya 15–28 arasındaki doğrulanmış gün ve önceki üç ay kontrol edilir.", "[name=method]"],
      ["Sonucu oku", "Çubuk gerçekleşen ve tahmini kısmı ayırır. Ay kapandıysa doğrulanmış kayıtlarda WAPE ve sapmayı incele. Ürün koduyla ayrıntılara in.", ".month-update-total"],
    ],
  },
};

export function guideFor(path: string) {
  const [, page, id] = path.split("/");
  if (id && page === "forecast") return guides.result;
  if (id && page === "training") return guides.trainingRun;
  return guides[page] ?? guides.home;
}
