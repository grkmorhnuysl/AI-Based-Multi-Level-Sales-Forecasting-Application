import { useEffect, useRef, useState } from "react";
import { guideFor } from "./presentationNotes";
import "./presentation.css";

const storageKey = "sales.presentation";
export function usePresentation() {
  const [active, setActive] = useState(() => {
    if (new URLSearchParams(location.search).get("sunum") === "1") return true;
    try { return sessionStorage.getItem(storageKey) === "on"; } catch { return false; }
  });
  useEffect(() => {
    try { sessionStorage.setItem(storageKey, active ? "on" : "off"); } catch { /* Private browsing */ }
    if (!active) return;
    function close(ev: KeyboardEvent) {
      if (ev.key === "Escape" && !document.querySelector("dialog[open]") && !ev.defaultPrevented) setActive(false);
    }
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [active]);
  return { active, toggle: () => setActive(value => !value) };
}

export function PresentationButton({active, toggle}: ReturnType<typeof usePresentation>) {
  return <button className="present-switch" type="button" aria-pressed={active} onClick={toggle}>
    <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M2 4h20M4 4v12h16V4M12 16v4m-4 1 4-2 4 2M8 12l3-3 2 2 3-3"/>
    </svg>
    Sunum modu
    <span aria-hidden="true" />
  </button>;
}

const slides = [
  {
    topic:"Araştırma sorusu", title:"Gelecek 12 ayda ne kadar satacağız?",
    lead:"Tek bir tarihte, her ay için ayrı ciro tahmini üretiyoruz.",
    points:[["Şirket ve ülke","Toplam bütçe ile pazarların seyrini izliyoruz."],["Ürün ve müşteri","Tek tek serilerde satış aralıkları ve büyük siparişler daha fazla değişiyor."]],
  },
  {
    topic:"Uygulama akışı", title:"Satış kaydından tahmine",
    lead:"Önce verinin kapsamını, sonra modelin hangi tarihe kadar bilgi sahibi olduğunu belirliyoruz.",
    points:[["01  Veri seç","Demoyu aç veya CSV ve JSON dosyalarını birlikte yükle."],["02  Geçmişi incele","Tam ayları ve seçilen ürünün satışlarını kontrol et."],["03  Tahmin oluştur","Yıllık yöntemi seç, modeli hazırla ve başlangıç yılını belirle."]],
  },
  {
    topic:"Model seçimi", title:"Basit bir yöntem yeterli mi?",
    lead:"Önce geçen yılın aynı ayını tekrarlayan mevsimsel tahminle karşılaştırıyoruz.",
    points:[["Uygulama","Şirket akışında son ay ve mevsimsel referans geçmiş veride karşılaştırılır. Seçilen yöntem sonuçta görünür."],["Iowa araştırması","XGBoost geçmiş ciroyu, mağaza sayısını ve takvimi kullanır. Önceki tahmin hataları, her ürün için model ve mevsimsel referansın ağırlıklarını belirler."]],
  },
  {
    topic:"Zaman ve veri sızıntısı", title:"Tahmin anında ne biliyoruz?",
    lead:"Örnek bir ocak başlangıcında önceki aralık sonuna kadar kapanmış veriler kullanılabilir.",
    points:[["Yıllık tahmin","Ocaktan aralığa 12 değer birlikte çıkar. Mart satışı açıklandığında nisan tahmini değişmez."],["Ay sonu güncellemesi","Ay içinde kaydedilen satışlarla kalan günleri tahmin ederiz. Bu akışın başarısını ayrı raporlarız."]],
  },
  {
    topic:"Hata ölçüleri", title:"Toplam doğruysa tahmin de doğru mu?",
    lead:"Örnek olarak iki ürünün her biri 100 £ satıyor. Tahminler 80 £ ve 120 £ olsun.",
    points:[["Bias %0","Toplam tahmin ve gerçekleşme 200 £. Eksik ve fazla tahmin birbirini dengeliyor."],["WAPE %20","Mutlak hatalar 20 + 20 = 40 £. Toplam satışa böldüğümüzde 40 / 200 = %20 elde ediyoruz."],["MAE ve RMSE 20 £","MAE ortalama mutlak hata. RMSE karelerin ortalamasının karekökü. Hatalar farklı büyüklükteyse RMSE büyük hataları daha fazla yansıtır."]],
  },
  {
    topic:"Araştırma sonucu · Iowa", title:"Üç başlangıçta da WAPE %30’un altında",
    lead:"2018–2020 yıllarında sabit 2.166 ürünün toptan sipariş cirosu (USD). Her ocakta yeni bir 12 aylık tahmin.",
    points:[["%24,78 → %22,61","Ortalama WAPE düştü. Birleşik bias −%4,07 oldu."],["MAE %8,75 azaldı","RMSE de %7,35 düştü. Bu sonuç yalnız Iowa’daki sabit ürün grubu için geçerli."]],
  },
  {
    topic:"Sınırlar ve sonraki adım", title:"Hangi sonuçları genelleyebiliriz?",
    lead:"Ürün seçimi, tahmin süresi ve para birimi değiştiğinde başarıyı yeniden ölçmek gerekiyor.",
    points:[["Kapsam","Sabit grup 2020 cirosunun %74,7’sini kapsıyor. Yeni ürünler aynı geçmişe sahip değil."],["Bağımsızlık","2018–2020 artık görülmüş dönemler. Yeni yöntemlerin aynı yıllardaki sonuçlarını geliştirme kanıtı olarak sunuyoruz."],["Canlı gösterim","Uygulamada seçili yöntemi ve para birimini göster. Iowa araştırma sonuçlarını ekrandaki GBP tahminine atfetme."]],
  },
];

function Evidence() {
  return <div className="evidence" aria-label="Yıllara göre WAPE">
    <div className="bar-key"><span>Mevsimsel</span><span>Iowa modeli</span></div>
    {[[2018,20.68,19.27],[2019,22.45,19.89],[2020,31.22,28.67]].map(([year,...pair]) =>
      <div className="bar-pair" key={year}><strong>{year}</strong>
        <div>{pair.map((v,i) => <div key={i}><i style={{width: (v/36*100)+"%"}}/>%{v.toFixed(2).replace(".",",")}</div>)}</div>
      </div>)}
  </div>;
}

export function Deck({offline=false}:{offline?:boolean}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [index,setIndex] = useState(0);
  const slide = slides[index];
  function move(delta:number) {
    setIndex(i => Math.max(0,Math.min(slides.length-1,i+delta)));
    dialog.current?.scrollTo(0,0);
  }
  return <>
    <button type="button" className="deck-start" onClick={() => { setIndex(0); dialog.current?.showModal(); dialog.current?.scrollTo(0,0); }}>
      <span aria-hidden="true">▶</span> Slayt turunu başlat
    </button>
    <dialog ref={dialog} className="presentation-deck" aria-label="Proje sunumu" onKeyDown={e=>{
      if (e.key==="ArrowRight" || e.key==="ArrowLeft") { e.preventDefault(); move(e.key==="ArrowRight"?1:-1); }
    }}>
      <div className="deck-top"><span>Satış Tahmini &nbsp; / &nbsp; {index+1} · {slides.length}</span>
        <button type="button" onClick={()=>dialog.current?.close()}>Turu kapat ×</button>
      </div>
      <div className="deck-progress">{slides.map((s,i)=><button type="button" key={s.topic} title={s.topic} aria-label={s.topic}
        aria-current={index===i?"step":undefined} onClick={()=>move(i-index)} />)}</div>
      <div className="deck-body" aria-live="polite">
        <span className="deck-topic">{slide.topic}</span>
        <h2>{slide.title}</h2><p>{slide.lead}</p>
        {index===5 && <Evidence/>}
        <div className="deck-points">{slide.points.map(([title,text])=><div key={title}><strong>{title}</strong>{text}</div>)}</div>
      </div>
      <div className="deck-actions">
        <button type="button" disabled={!index} onClick={()=>move(-1)}>← Geri</button>
        <small>← → ile ilerle · Esc ile çık</small>
        <button type="button" onClick={()=>index===slides.length-1?dialog.current?.close():move(1)}>
          {index===slides.length-1?(offline?"Kapağa dön":"Uygulamaya dön"):"İleri →"}
        </button>
      </div>
    </dialog>
  </>;
}

export function PresentationGuide({path,close}:{path:string;close:()=>void}) {
  const guide=guideFor(path);
  const [step, setStep] = useState(0);
  const [available, setAvailable] = useState<number[]>([]);
  const main = () => document.getElementById("main-content");
  useEffect(() => {
    const root = main();
    if (!root) return;
    function refresh() {
      const indices = guide.notes.flatMap((note,i) => main()?.querySelector(note[2]) ? [i] : []);
      setAvailable(prev => prev.join() === indices.join() ? prev : indices);
    }
    refresh();
    const observer = new MutationObserver(refresh);
    observer.observe(root, { childList: true, subtree: true });
    return () => observer.disconnect();
  }, [guide]);

  const current = available.includes(step) ? step : available[0];
  const position = available.indexOf(current);
  const selector = guide.notes[current]?.[2];
  function reveal(index: number) {
    setStep(index);
    const el = main()?.querySelector<HTMLElement>(guide.notes[index][2]);
    if (!el) return;
    for (let node: HTMLElement | null = el; node; node = node.parentElement) {
      if (node instanceof HTMLDetailsElement) node.open = true;
    }
    el.scrollIntoView({
      block: el.offsetHeight > window.innerHeight * .7 ? "start" : "center",
      behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth",
    });
  }
  useEffect(() => {
    if (!selector) return;
    const el = main()?.querySelector<HTMLElement>(selector);
    el?.classList.add("guide-highlight");
    return () => el?.classList.remove("guide-highlight");
  }, [selector, current]);
  return <aside className="presentation-guide" aria-label="Sunum rehberi">
    <div className="guide-heading"><div><span>Sunum rehberi</span><h2>{guide.title}</h2></div>
      <button type="button" aria-label="Rehberi kapat" onClick={close}>×</button></div>
    <p className="speaker">{guide.intro}</p>
    {position >= 0 ? <>
      <div className="guide-controls">
        <button type="button" disabled={position === 0} onClick={() => reveal(available[position-1])}>← Geri</button>
        <span aria-live="polite">{position+1} / {available.length}</span>
        <button type="button" onClick={() => reveal(available[(position+1)%available.length])}>
          {available.length === 1 ? "Göster" : position === available.length-1 ? "Başa dön" : "İleri →"}
        </button>
      </div>
      {available.map((i,n) => {
        const [title,body] = guide.notes[i];
        return <button className="guide-note" aria-current={current===i?"step":undefined}
          type="button" key={title} onClick={() => reveal(i)}>
          <span>{n+1}</span><span><strong>{title}</strong>{body}</span>
        </button>;
      })}
    </> : <p className="guide-help">Veri veya işlem sonucu açıldığında ilgili adımlar burada görünecek.</p>}
    <Questions/>
    <details className="guide-questions"><summary>Araştırma sonuçları ve slaytlar</summary><Deck/></details>
  </aside>;
}

const questions = [
  ["WAPE %20 ise doğruluk %80 mi?", "WAPE, toplam mutlak hatanın toplam gerçekleşen ciroya oranıdır. %100’ü aşabilir. Doğru tahmin edilen ürün oranını göstermez."],
  ["Bias neden tek başına yetmez?", "Fazla ve eksik tahminler birbirini götürür. Sapmayı WAPE ile birlikte okuruz. Toplam gerçekleşme sıfırsa iki oran da tanımsızdır."],
  ["MAE, RMSE ve MAPE nasıl ayrılır?", "MAE ortalama mutlak tutar hatasıdır. RMSE büyük hataları öne çıkarır. MAPE her gözlemin yüzde hatasına eşit ağırlık verir. Sıfır satışta tekil yüzde hesaplanamaz."],
  ["Neden her zaman XGBoost kullanılmıyor?", "XGBoost önceki ağaçların hatalarını azaltmayı öğrenen karar ağaçları kurar. Kısa geçmişte karmaşık model ezberleyebilir. SARIMA trend ve mevsimsel bağımlılıkları geçmişten öğrenir. Her yöntemi geçmişte aynı koşullarda sınarız."],
  ["Veri sızıntısını nasıl önlüyoruz?", "Eğitimde yalnız tahmin tarihinden önce kapanmış hedefleri kullanırız. Gelecekteki satışlar değiştirilince tahminin aynı kaldığını test ederiz."],
  ["Farklı başlangıçlar neden önemli?", "Her başlangıçta geçmişi genişletip sonraki dönemi tahmin ederiz. Bir iyi yıl yeterli olmaz. Hedef ayları örtüşen denemeler bağımsız sayılmaz."],
  ["Ürünler neden şirket toplamına eşit değil?", "Kohort, önceden belirlenen ürün grubudur. Yeni ürünler ve kimliği eksik satışlar kapsam dışında kalabilir. Her düzeyin kapsadığı ciroyu ayrıca kontrol ederiz."],
  ["Başarı için hangi eşikleri arıyoruz?", "Yıllık araştırma hedefi ortalama WAPE en çok %30, mutlak bias en çok %10, MAE kazancı en az %5 ve RMSE artışı olmaması. Ayrıca dönemlerin en az %80’inde WAPE sınırını ve bağımsız değerlendirmeyi kontrol ediyoruz."],
];

export function Questions() {
  return <details className="guide-questions">
    <summary>Jüri soruları ve terimler</summary>
    {questions.map(([question,answer])=><details key={question}>
      <summary>{question}</summary><p>{answer}</p>
    </details>)}
  </details>;
}
