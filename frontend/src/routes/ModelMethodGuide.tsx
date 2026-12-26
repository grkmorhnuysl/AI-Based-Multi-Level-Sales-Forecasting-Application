/** AutoML satırının soru işareti. modelGuideSignals işaretlerini yönteme özel açıklamayla gösterir. */
import type { modelGuideSignals } from "./modelGuideSignals";

type Signals = ReturnType<typeof modelGuideSignals>;
type Rule = readonly [text: string, signal?: keyof Signals];
type Guide = { calculation: string; good: Rule[]; bad: Rule[] };

const guides: Record<string, Guide> = {
  theta: {
    calculation: "Ciroları üstel olarak yumuşatır. Tüm geçmişe uydurulan doğrunun eğiminin yarısını kullanıp düzeltilmiş satış seviyesini ileriye taşır.",
    good: [
      ["Satışlar uzun süredir kabaca doğrusal ilerliyorsa, tüm geçmişten hesaplanan eğim tek bir aya fazla bağlanmaz.", "fullTrend"],
      ["Hızlı bir çıkışın geçici olabileceği durumlarda, eğimin yarısını taşımak daha temkinli bir tahmin üretir."],
    ],
    bad: [
      ["Son dönemde satış yönü değiştiyse, tüm geçmişin eğimi eski yönü tahmine taşımaya devam edebilir.", "reversal"],
      ["Her yıl benzer aylarda zirve ve dip varsa, düz trend bu aylara ayrı tepki vermez.", "seasonal"],
    ],
  },
  holt: {
    calculation: "Ciro seviyesini ve eğimini her ay ayrı ayrı günceller. Son eğimi, tahmin edilen her ek ay için son seviyeye tekrar ekler.",
    good: [
      ["Yeni eğilim birkaç aydır sürüyorsa, güncellenen eğim yakın dönemin hareketine uyum sağlayabilir.", "recentTrend"],
      ["Uzun dönem eğiliminin yönü değişmiş ve yeni yön kalıcıysa, son gözlemler yeni eğimin hesaplanmasına katılır.", "reversal"],
    ],
    bad: [
      ["Son ay geçici sıçradıysa hem seviye hem eğim bundan etkilenebilir. Eğimin hatası ileriki aylarda büyür.", "lastJump"],
      ["Belirli aylarda tekrarlanan zirveler varsa, Holt bazen bunların bir kısmını trend olarak ileri taşır.", "seasonal"],
    ],
  },
  weighted_average: {
    calculation: "Son üç ayı eskiden yeniye 1, 2 ve 3 ile ağırlıklandırıp ortalar. Son ay toplam ağırlığın yarısını alır ve tahmin her ay aynı kalır.",
    good: [
      ["Son üç ay yeni bir satış seviyesinin çevresinde toplanıyorsa, eski düzeyin tahmini aşağı veya yukarı çekmesi önlenir.", "recentShift"],
      ["Son üç ay birbirine yakınsa, son aya verilen yüksek ağırlık aylık tahmini fazla oynatmaz.", "recentStable"],
    ],
    bad: [
      ["Son ay tek başına sıçradıysa, bu ayın %50 ağırlığı geçici hareketi bütün tahmin aylarına taşır.", "lastJump"],
      ["Yakın dönem belirgin biçimde yükseliyor veya düşüyorsa, sabit tahmin bu hareketi ileriki aylara uzatmaz.", "recentTrend"],
    ],
  },
  naive: {
    calculation: "Son tam ayın cirosunu gelecek her ay için aynen kullanır.",
    good: [
      ["Son ay bir süredir korunan satış seviyesini temsil ediyorsa, önceki ayları hesaba katmadan o seviyeyi korur.", "recentStable"],
    ],
    bad: [
      ["Son ay geçici sıçrama ya da düşüşse, bu sapma hiç yumuşatılmadan 12 aya kopyalanır.", "lastJump"],
      ["Mevsimsel zirve ve dipler varsa, tek ayın cirosu yılın diğer aylarına uygun olmayabilir.", "seasonal"],
    ],
  },
  moving_average: {
    calculation: "Son üç ayın cirosuna eşit ağırlık verir. Üç aylık ortalamayı her hedef aya yazar.",
    good: [
      ["Son üç ayın satış seviyesi benzerse, küçük aylık dalgalanmaları üç ay arasında dağıtır.", "recentStable"],
      ["Sadece son ayda geçici bir sapma varsa, eşit ortalamada o ay tahminin yalnızca üçte birini belirler.", "lastJump"],
    ],
    bad: [
      ["Satışlar düzenli yükseliyorsa ortalama bugünkü seviyenin gerisinde, düşüyorsa üzerinde kalabilir.", "recentTrend"],
      ["Yeni satış seviyesi üç aydan kısa süre önce oluştuysa, eski düzeydeki aylar ortalamaya karışır."],
    ],
  },
  extra_trees: {
    calculation: "Son ay, üç ay ve on iki ay önceki cirolar gibi geçmiş özelliklerle 24 karar ağacı kurar. Ağaçları ortalar ve çıkan tahmini bir sonraki ayın girdisi olarak kullanır.",
    good: [
      ["Birden çok satış döngüsü varsa, ağaçlar gecikmeli satışlar ve ortalamaların birlikte nasıl çalıştığını daha çok örnekte görebilir.", "longHistory"],
      ["Aynı aylara ait geçmiş satışlar bilgi taşıyorsa, 12 ay gecikmeli ciro ağaçlara kullanılabilir bir ipucu verebilir.", "seasonal"],
    ],
    bad: [
      ["Satış seviyesi geçmişte gördüğü aralığın dışına çıkarsa, ağaç yapraklarındaki geçmiş ortalamalar bu yükselişi uzatamaz."],
      ["Geçmiş oynaksa ilk aylardaki büyük tahmin sapmaları daha olasıdır. Sonraki aylar bu tahminleri girdi olarak kullandığından hata yayılabilir.", "volatile"],
    ],
  },
  ses: {
    calculation: "Her ay tahmini seviyeyi varsayılan olarak %30 yeni satış ve %70 önceki seviye ile günceller. Son seviyeyi bütün hedef aylara yazar.",
    good: [
      ["Ciro bir seviye etrafında küçük dalgalar yapıyorsa, her gözlemi doğrudan kopyalamadan seviyeyi izler.", "stable"],
      ["Son ay farklıysa, varsayılan ayarla farkın yalnızca %30’u o güncellemede seviyeye girer.", "lastJump"],
    ],
    bad: [
      ["Aylık desen her yıl yineleniyorsa, tek seviyeli tahmin zirve ve dip aylarını ayrı hesaplayamaz.", "seasonal"],
      ["Satış yönü birkaç aydır belirginse, düzleştirilmiş tek seviye trendin devamını göstermez.", "recentTrend"],
    ],
  },
  drift: {
    calculation: "İlk ve son ayın ciro farkını aradaki ay sayısına böler. Son ayın cirosundan başlayarak bu aylık farkı ileri taşır.",
    good: [
      ["İlk ve son ay uzun dönemdeki doğrusal hareketi temsil ediyorsa, iki uçtan hesaplanan eğim işe yarar.", "fullTrend"],
    ],
    bad: [
      ["Son ay olağan dışıysa aynı değer hem başlangıç seviyesini hem aylık eğimi bozar.", "lastJump"],
      ["Seri son dönemde ters yöne döndüyse, iki uç arasındaki ortalama eğim bu dönüşü saklayabilir.", "reversal"],
    ],
  },
  ensemble: {
    calculation: "Mevsimsel naif, 12 aylık medyan ve üstel düzeltmeyi birleştirir. İç doğrulamada daha az mutlak hata yapan bileşene daha çok ağırlık verir.",
    good: [
      ["Birkaç geçmiş doğrulama dönemi varsa, ağırlıklar tek bir yılın hatasına daha az bağımlı kalabilir.", "longHistory"],
      ["Bir bileşen mevsimsel ayları, diğerleri güncel seviyeyi daha iyi yakalıyorsa, karışım bu katkıları bir araya getirebilir."],
    ],
    bad: [
      ["Yakın dönemde satış yönü değiştiyse, eski doğrulama pencerelerinde işe yarayan ağırlıklar geçerliliğini yitirebilir.", "reversal"],
      ["Yıla özgü zirve çok keskinse, iki seviye tahmini ile karıştırmak zirveyi aşağı çekebilir."],
    ],
  },
  seasonal_naive: {
    calculation: "Son 12 ayın cirosunu aynı takvim ayı sırasıyla gelecek 12 aya kopyalar.",
    good: [
      ["Yıllar arasında aynı aylar benzer hareket ediyorsa, geçen yılın zirve ve dip zamanlarını korur.", "seasonal"],
      ["Fiyat, müşteri tabanı ve satış hacmi geçen yılla benzer düzeylerdeyse, tutarları taşımak daha anlamlıdır."],
    ],
    bad: [
      ["Aynı ayların yıllık benzerliği düşükse, bir yılın aylık deseni sonraki yılı temsil etmeyebilir.", "weakSeasonality"],
      ["Satış seviyesi son dönemde kalıcı biçimde kaydıysa, yöntemin yıllık tutarlara büyüme veya düşüş düzeltmesi yoktur.", "recentShift"],
    ],
  },
  adaptive_median: {
    calculation: "İç doğrulamada geçen yılın aynı ayını kullanma ile son 12 ayın medyanını kullanmayı yarıştırır. Daha düşük mutlak hata veren yolu seçer.",
    good: [
      ["Birden fazla yıllık kesit varsa, tekrar eden aylık desen ile sabit orta seviyeyi geçmişte kıyaslayabilir.", "longHistory"],
      ["Yıllık desen zayıfsa, geçmişte daha iyi çalışması halinde tekrar yerine medyana dönebilir.", "weakSeasonality"],
    ],
    bad: [
      ["Her iki aday da kalıcı bir yeni eğilimi doğru uzatamıyorsa, aralarından seçim yapmak sorunu çözmez.", "recentTrend"],
      ["Doğrulama sonrasında satış seviyesi değiştiyse, geçmişte kazanan kural yeni döneme uymayabilir.", "recentShift"],
    ],
  },
  half_seasonal_median: {
    calculation: "Her hedef ayda geçen yılın aynı ayı ile son 12 ayın ortanca cirosunu yarı yarıya birleştirir.",
    good: [
      ["Yıllık desen bilgi taşıyorsa, geçen yılın değerinin yarısını kullanmak zirve ve diplerin zamanını kısmen korur.", "seasonal"],
      ["Geçen yıl olağan dışı aylar içeriyorsa, medyanla karıştırmak bunların gelecek tahmine etkisini yarıya indirir.", "outliers"],
    ],
    bad: [
      ["Geçen yılın deseni tekrar etmiyorsa, karışımın yarısı yine geçmişteki o desenden gelir.", "weakSeasonality"],
      ["Yıllık zirveler aynı büyüklükte yineleniyorsa, %50 medyan payı zirveleri gereğinden fazla bastırabilir."],
    ],
  },
  calendar: {
    calculation: "Son 12 ayın her birinde ciroyu takvim günü sayısına böler. Bulduğu 12 günlük ciro ortalamasının medyanını hedef ayın gün sayısıyla çarpar.",
    good: [
      ["Günlük ortalama ciro kararlıysa, model 28 ve 31 günlük aylarda farklı toplam üretebilir."],
    ],
    bad: [
      ["Aylar arasında takvim uzunluğuyla açıklanamayacak büyük dalgalanmalar varsa, sabit günlük hız yetersiz kalır.", "volatile"],
      ["Hafta sonu, tatil veya kampanya farkları önemliyse, model bu günleri sıradan bir günle aynı sayar."],
    ],
  },
  median_12: {
    calculation: "Son 12 ayın ortanca cirosunu bütün gelecek aylara yazar.",
    good: [
      ["Az sayıda aşırı yüksek ya da düşük ay varsa, ortancanın bu ayların büyüklüğünden etkilenmesi ortalamaya göre daha sınırlıdır.", "outliers"],
    ],
    bad: [
      ["Yeni satış seviyesi son üç ayda oluştuysa, 12 aylık ortanca hâlâ daha çok eski ayları temsil eder.", "recentShift"],
      ["Yıl içinde gerçek ve tekrar eden zirveler varsa, ortanca onları sıradan aylarla aynı seviyeye çeker.", "seasonal"],
    ],
  },
  sba: {
    calculation: "Pozitif satış büyüklüğünü ve satışlar arası süreyi yumuşatır. Satış büyüklüğünü aralığa bölüp Croston yanlılık düzeltmesi uygular.",
    good: [
      ["Satışlar aralıklıysa ve talep aralıkları kabaca aynı kalıyorsa, sıfırlar ile pozitif satış büyüklüklerini ayrı değerlendirir.", "sparse"],
    ],
    bad: [
      ["Son satıştan beri uzun süre geçtiyse, yeni pozitif satış gelene kadar aralık tahmini güncellenmez.", "inactive"],
      ["Her ay satış varsa, aralık yaklaşık bir ay olacağı için model normal satış trendini açıklamakta sınırlı kalır.", "regular"],
    ],
  },
  tsb: {
    calculation: "Satış olasılığını her ay, satış büyüklüğünü yalnızca pozitif aylarda günceller. İkisini çarpar.",
    good: [
      ["Uzayan satışsız dönemde olasılığın düşmesi isteniyorsa, her sıfır ay modelin beklentisini aşağı çeker.", "inactive"],
      ["Pozitif satışlar seyrekse, satış gelme olasılığını sipariş büyüklüğünden ayrı tutmak işe yarayabilir.", "sparse"],
    ],
    bad: [
      ["Seyrek ama her yıl aynı dönemde geri gelen satışlarda, sezon öncesi sıfır aylar olasılığı fazla düşürebilir.", "seasonal"],
      ["Satış olasılığı zaten her ay yüksekse, model satış tutarındaki büyümeyi ayrı bir trendle izlemez.", "regular"],
    ],
  },
  hurdle: {
    calculation: "Son 12 ayda satış yapılan ay oranını, bu ayların ortanca cirosuyla çarpar.",
    good: [
      ["Son 12 aydaki sıfır aylar tipik satış sıklığını temsil ediyorsa, bu sıklık tahminin seviyesini düşürür.", "sparse"],
      ["Pozitif ayların birkaçında çok büyük sipariş varsa, pozitif ortanca bu siparişlerin tahmini sürüklemesini sınırlar."],
    ],
    bad: [
      ["Son aylarda satış durduysa, önceki pozitif aylar 12 aylık pencerenin içinde kaldıkça tahmin yüksek kalabilir.", "inactive"],
      ["Satış sadece belli aylarda bekleniyorsa, ortalama olasılık alelade bir hedef ay ile sezon ayına aynı uygulanır.", "seasonal"],
    ],
  },
  tuned_ses: {
    calculation: "Beş üstel düzeltme katsayısını iç doğrulamada dener. En düşük mutlak hatayı veren katsayıyla bulunan seviyeyi hedef aylara taşır.",
    good: [
      ["Birden fazla iç doğrulama dönemi varsa, yeni gözleme hızlı mı yoksa yavaş mı tepki vermenin işe yaradığını kıyaslayabilir.", "longHistory"],
      ["Seviyenin genel olarak dengeli kalması, katsayı seçildikten sonra sabit 12 aylık tahmini daha anlamlı kılar.", "stable"],
    ],
    bad: [
      ["Geçmişte seçilen katsayı yeni bir satış yönüne denk gelirse, katsayı değişse bile tahmin yapısı eğim ekleyemez.", "reversal"],
      ["Her yıl benzer zirveler oluşuyorsa, katsayı taraması modele ayrı ay etkileri kazandırmaz.", "seasonal"],
    ],
  },
  quantity_price: {
    calculation: "Geçen yılın aynı ayındaki satış adedini, son yılda satış yapılan ayların ortanca birim geliriyle çarpar.",
    good: [
      ["Ürünün adet deseni yıllar arasında tekrarlanıyor ve birim gelir kararlıysa, hacim ile fiyatı ayrı hesaplamak işe yarayabilir."],
    ],
    bad: [
      ["Sınırlı geçmiş varsa, geçen yılın adet deseninin tekrar edip etmediğini karşılaştırmak için az gözlem vardır.", "shortHistory"],
      ["Fiyat yakın zamanda kalıcı değiştiyse veya kampanyada her ay değişiyorsa, tek ortanca fiyat hedef ayı yansıtmayabilir."],
    ],
  },
  half_mean_3: {
    calculation: "Son üç ayın ortalama cirosunu yarıya indirir ve aynı tutarı bütün hedef aylara yazar.",
    good: [
      ["Satışsız aylar sık ve yakın dönem ortalaması beklenen talep için yüksekse, yarıya indirme düşük tahmin senaryosu sunar.", "sparse"],
    ],
    bad: [
      ["Her ay satış devam ediyorsa, dağılıma bakmadan %50 kesinti yapmak tahmini gereğinden fazla düşürebilir.", "regular"],
      ["Son üç ay kalıcı bir seviyeye oturduysa, model bu seviyenin yarısını öngörür.", "recentStable"],
    ],
  },
};

export function evaluateModelGuide(algorithm: string, signals: Signals) {
  if (!Object.hasOwn(guides, algorithm)) return null;
  const { calculation, good, bad } = guides[algorithm];
  const resolve = (rules: Rule[]) => rules.map(([text, signal]) => ({
    text, evidence: signal ? signals[signal] ?? null : null,
  }));
  const favorable = resolve(good);
  const risks = resolve(bad);
  const green = favorable.filter(rule => rule.evidence).length;
  const red = risks.filter(rule => rule.evidence).length;
  const gray = favorable.length + risks.length - green - red;
  const total = green + gray + red;
  const greenEnd = 100 * green / total;
  const grayEnd = 100 * (green + gray) / total;
  return {
    calculation, favorable, risks,
    summary: `${green} yeşil, ${gray} gri, ${red} kırmızı`,
    background: `linear-gradient(to right, var(--ml-guide-green) 0 ${greenEnd}%, var(--ml-guide-gray) ${greenEnd}% ${grayEnd}%, var(--ml-guide-red) ${grayEnd}% 100%)`,
  };
}

type EvaluatedGuide = ReturnType<typeof evaluateModelGuide>;

function Conditions({ rules, favorable }: {
  rules: NonNullable<EvaluatedGuide>["favorable"]; favorable: boolean;
}) {
  return <div>
    <h4>{favorable ? "İyi sonuç verebileceği koşullar" : "Zorlanabileceği koşullar"}</h4>
    <ul>{rules.map(({ text, evidence }) =>
      <li key={text} className={evidence ? (favorable ? "ml-guide-good" : "ml-guide-risk") : undefined}>
        {text}
        {evidence && <strong>{favorable ? "Uyumlu belirti" : "Risk belirtisi"} · {evidence}</strong>}
      </li>,
    )}</ul>
  </div>;
}

// BÖLÜM | MODEL REHBERİ
// Yöntemin nasıl hesaplandığını ve hangi koşullarda risk taşıdığını açıklar.
// Renkler veri özelliklerini, WAPE ölçülen hatayı gösterir.
export function ModelMethodGuide({ guide, name }: { guide: EvaluatedGuide; name: string }) {
  return <section className="ml-method-guide" aria-label={name + " yöntem rehberi"}>
    <h3>{name} nasıl hesaplıyor?</h3>
    {guide ? <>
      <p>{guide.calculation}</p>
      <p className="form-hint">{guide.summary}. Renkler gözlenen koşulları, WAPE doğrulamada ölçülen hatayı gösterir.</p>
      <div className="ml-guide-conditions">
        <Conditions rules={guide.favorable} favorable />
        <Conditions rules={guide.risks} favorable={false} />
      </div>
    </> : <p>Bu kayıt için yöntem açıklaması bulunamadı.</p>}
  </section>;
}
