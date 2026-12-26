/** Sentetik veri laboratuvarı. Parametre değişince yalnızca önizleme yenilenir.
 * Kaydet düğmesi aynı CSV ve üst veriyi normal içe aktarma yoluna gönderir.
 */
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { ApiError, request, post } from "../api";
import "./lab.css";

const fields = {
  years:["Geçmiş (yıl)",3,10,5], products:["Ürün sayısı",1,50,5], volume:["Ürün başına adet / ay",10,1000,100],
  growth:["Yıllık talep değişimi (%)",-30,40,8],season:["Mevsim etkisi (±%)",0,100,35],peak:["Zirve ayı",1,12,12],
  noise:["Rastgele sapma (%)",0,80,10],gaps:["Satışsız ürün-ayı olasılığı (%)",0,85,0],
  promo:["Kampanya olasılığı (%)",0,50,0],lift:["Kampanya artışı (%)",0,300,80],
  shift:["Test yılında talep değişimi (%)",-90,150,0],price:["İlk ürün fiyatı (£)",1,500,20],
  inflation:["Yıllık fiyat değişimi (%)",-10,40,0],seed:["Rastgelelik tohumu",0,999999,42]
} as const;
type Config=Record<keyof typeof fields,number>;
// Her alanın dördüncü elemanı form ilk açıldığında kullanılacak değerdir.
const defaults = Object.fromEntries(
  Object.entries(fields).map(([key, field]) => [key, field[3]])
) as Config;
const flat = { ...defaults, growth: 0, season: 0 };
const presets: Record<string, Config> = {
  "Mevsimsel": { ...defaults, growth: 0 },
  "Düzenli": { ...flat, noise: 3 },
  "Büyüyen": { ...flat, growth: 30 },
  "Seyrek": { ...flat, products: 1, gaps: 65 },
  "Kampanyalı": { ...flat, promo: 20, lift: 180 },
  "Ani düşüş": { ...defaults, shift: -50 },
};
const models: Record<string, string> = {
  naive: "Son değer",
  seasonal_naive: "Geçen yılın aynı ayı",
  moving_average: "3 aylık ortalama",
  weighted_average: "Ağırlıklı ortalama",
  holt: "Holt",
  theta: "Theta",
  sba: "SBA",
  tsb: "TSB",
  drift: "Doğrusal eğilim",
  median_12: "12 aylık medyan",
};
type Result = {
  csv: string;
  metadata: { coverage: { complete_months: string[] } };
  units: number[];
  revenue: number[];
  scores: Record<"units" | "revenue", Record<string, number | null>>;
};
const PREVIEW_DELAY_MS = 180;

// BÖLÜM | YAPAY VERİ
// Senaryo değişince /synthetic adresinden yeni bir önizleme ister.
// Önceki isteği iptal ederek eski sonucun ekrana gelmesini önler.
export function Lab(){
  const [config,set]=useState(defaults);
  const [metric,choose]=useState<"units"|"revenue">("units");
  const [reference,pin]=useState<{config:Config,scores:Result["scores"]}>();
  const format=(v:number|null)=>v===null?"—":"%"+v.toLocaleString("tr-TR",{maximumFractionDigits:2});
  const [result,show]=useState<Result>();
  const [error,fail]=useState("");
  const [busy,save]=useState(false);
  const navigate=useNavigate();
  useEffect(()=>{
    const controller=new AbortController();
    show(undefined);fail("");
    // Kısa aralıklı girişleri birleştir. Önceki yanıt yeni senaryonun üstüne yazılmamalı.
    const timer = setTimeout(() => {
      const { signal } = controller;
      post<Result>("/synthetic", config, signal)
        .then(preview => {
          if (!signal.aborted) show(preview);
        })
        .catch(error => {
          if (!signal.aborted) fail(error.message);
        });
    }, PREVIEW_DELAY_MS);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [config]);

  // Aynı CSV daha önce kaydedildiyse hata yanıtındaki kimlikle mevcut geçmişi aç.
  // BÖLÜM | YAPAY VERİ KAYDI
  // Önizlemedeki CSV ve veri açıklamasını /datasets/import adresine gönderir.
  // Dönen veri seti kimliğiyle satış geçmişini açar.
  async function saveDataset(preview: Result) {
    save(true);fail("");
    const form=new FormData();
    form.set("file",new Blob([preview.csv],{type:"text/csv"}),"synthetic.csv");
    form.set("metadata",JSON.stringify(preview.metadata));
    try{
      const res=await request<{dataset_id:string}>("/datasets/import",{method:"POST",body:form});
      navigate("/history?dataset="+res.dataset_id)
    }catch(e){
      if(e instanceof ApiError && e.details?.dataset_id)navigate("/history?dataset="+e.details.dataset_id);
      else fail("Aktarım yapılamadı. "+(e as Error).message)
    }finally{save(false)}
  }
  const values=result?.[metric]??[],max=Math.max(1,...values);
  const months=result?.metadata.coverage.complete_months??[];
  return <div className="lab"><Link to="/">← Veri seç</Link><h1>Sentetik veri üretme merkezi</h1>
    <p>Bir senaryo seç veya ayarları değiştir. Aynı tohum ve ayarlarla aynı satışlar üretilir.</p>
    <div className="presets">{Object.entries(presets).map(([name,p])=><button key={name} disabled={busy} aria-pressed={JSON.stringify(config)===JSON.stringify(p)} onClick={()=>set(p)}>{name}</button>)}</div>
    <div className="lab-grid"><fieldset className="panel" disabled={busy}><h2>Satış özellikleri</h2>
    {(Object.keys(fields) as (keyof Config)[]).map(k=>{
      const [label,min,max]=fields[k];
      return <label key={k}>{label}<output>{config[k]}</output><input type={k==="seed"?"number":"range"} min={min} max={max} value={config[k]} onChange={e=>set({...config,[k]:Math.min(max,Math.max(min,Math.round(+e.target.value)))})}/></label>
    })}</fieldset>
    <div className="panel results"><select aria-label="Hedef" value={metric} onChange={e=>choose(e.target.value as typeof metric)}><option value="units">Satış adedi</option><option value="revenue">Ciro (£)</option></select>
    <h2>Aylık toplam</h2>
    {error&&<p role="alert">{error}</p>}
    {result?<><div className="bars">{values.map((v,i)=><div key={i} title={months[i]+" · "+v.toLocaleString("tr-TR")} style={{height:100*v/max+"%",background:i>=values.length-12?"#078572":"#457ccc"}}/>)}</div>
    <p>{months[0]} – {months.at(-13)} eğitim · <b>{months.at(-12)} – {months.at(-1)} test</b></p>
    <h2>Model karşılaştırması</h2><p>Son 12 ay için tek seferde tahmin. WAPE ne kadar düşükse hata o kadar az.</p>
    {!values.slice(-12).some(Boolean)&&<p>Test döneminde satış yok. WAPE hesaplanamaz.</p>}
    <button className="sample" onClick={()=>pin(reference?undefined:{config,scores:result.scores})}>
      {reference?"Karşılaştırmayı kaldır":"Bu sonucu sabitle ve başka bir senaryo dene"}
    </button>
    {reference&&<details><summary>Sabitlenen ayarlar</summary>
      {(Object.keys(fields) as (keyof Config)[]).map(k=><div key={k}>{fields[k][0]} · {reference.config[k]}</div>)}
    </details>}
    <div className="score-head"><span>Model</span>{reference&&<span>Sabit</span>}<span>Şimdi</span></div>
    {Object.entries(result.scores[metric]).sort((a,b)=>Number(a[1])-Number(b[1])).map(([id,v])=>
      <div className="score" key={id}>
        <span>{models[id]}</span>
        {reference&&<span>{format(reference.scores[metric][id])}</span>}
        <strong>{format(v)}</strong>
      </div>)}
    <button disabled={busy||!values.some(Boolean)} onClick={()=>saveDataset(result)}>{busy?"Aktarılıyor…":"Veriyi kaydet ve satış geçmişine geç →"}</button>
    <small>Kaydedilen veri test dönemi dahil tüm ayları içerir. Satışlar ürün başına aylık tek işlem olarak kaydedilir.</small></>:!error&&<p>Hesaplanıyor…</p>}</div></div>
  </div>
}
