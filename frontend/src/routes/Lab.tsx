import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { Link, useNavigate } from "react-router";
import { ApiError, request } from "../api";
import "./lab.css";

const User = createContext("");
const post = (data:unknown) => ({method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
type Session = {email:string|null};
export function Gate({children}:{children:ReactNode}){
  const [email,setEmail]=useState<string|null>();
  const [register,setRegister]=useState(false);
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  useEffect(()=>{
    request<Session>("/auth/session").then(s=>setEmail(s.email)).catch(()=>{setEmail(null);setError("Sunucuya bağlanılamadı.")});
  },[]);
  async function enter(data:unknown){
    setBusy(true);setError("");
    try{setEmail((await request<Session>(register?"/auth/register":"/auth/login",post(data))).email)}
    catch(e){setError((e as Error).message)}finally{setBusy(false)}
  }
  if(email===undefined)return <main>Oturum kontrol ediliyor…</main>;
  if(email)return <User.Provider value={email}>{children}</User.Provider>;
  return <main className="gate"><div className="login-box">
    <div className="intro"><strong>Satış Tahmini</strong><h1>Satışların nasıl değişecek?</h1>
    <p>Kendi verinle çalış veya bir senaryo oluşturup tahmin modellerini karşılaştır.</p>
    <svg viewBox="0 0 320 120" aria-hidden="true">{[28,40,35,56,45,58,77,68,93,84,101,114].map((v,i)=><rect key={i} x={i*27} y={120-v} width="18" height={v} rx="4" fill={i<8?"#679de7":"#68e2c1"}/>)}</svg></div>
    <div className="panel"><h2>{register?"Hesap oluştur":"Giriş yap"}</h2>
    <form onSubmit={e=>{e.preventDefault();void enter(Object.fromEntries(new FormData(e.currentTarget)))}}>
      <label>E-posta<input type="email" name="email" required maxLength={160} autoComplete="email"/></label>
      <label>Parola<input type="password" name="password" placeholder="En az 8 karakter" minLength={8} maxLength={128} required autoComplete={register?"new-password":"current-password"}/></label>
      {error&&<span role="alert">{error}</span>}
      <button disabled={busy}>{register?"Kayıt ol":"Giriş yap"}</button>
    </form>
    <button className="plain" disabled={busy} onClick={()=>{setRegister(!register);setError("")}}>{register?"Hesabım var, giriş yap":"Yeni hesap oluştur"}</button>
    {!register&&<><h3>Örnek hesapla dene</h3>{["analist","planlama"].map(name=><button className="sample" disabled={busy} key={name} onClick={()=>enter({email:name+"@example.com",password:"Demo2026!"})}>{name}@example.com →</button>)}</>}
    <small>Tüm hesaplar aynı çalışma alanını paylaşır.</small></div>
  </div></main>
}
export function Account(){
  return <button className="plain" onClick={async()=>{try{await request("/auth/logout",post({}));location.assign("/")}catch{alert("Çıkış yapılamadı.")}}}>{useContext(User)} · Çıkış yap</button>
}

const fields = {
  years:["Geçmiş (yıl)",3,10,5], products:["Ürün sayısı",1,50,5], volume:["Ürün başına adet / ay",10,1000,100],
  growth:["Yıllık talep değişimi (%)",-30,40,8],season:["Mevsim etkisi (±%)",0,100,35],peak:["Zirve ayı",1,12,12],
  noise:["Rastgele sapma (%)",0,80,10],gaps:["Satışsız ürün-ayı olasılığı (%)",0,85,0],
  promo:["Kampanya olasılığı (%)",0,50,0],lift:["Kampanya artışı (%)",0,300,80],
  shift:["Test yılında talep değişimi (%)",-90,150,0],price:["İlk ürün fiyatı (£)",1,500,20],
  inflation:["Yıllık fiyat değişimi (%)",-10,40,0],seed:["Rastgelelik tohumu",0,999999,42]
} as const;
type Config=Record<keyof typeof fields,number>;
const defaults=Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,v[3]])) as Config;
const flat={...defaults,growth:0,season:0};
const presets:Record<string,Config>={"Mevsimsel":{...defaults,growth:0},"Düzenli":{...flat,noise:3},"Büyüyen":{...flat,growth:30},"Seyrek":{...flat,products:1,gaps:65},"Kampanyalı":{...flat,promo:20,lift:180},"Ani düşüş":{...defaults,shift:-50}};
const models:Record<string,string>={naive:"Son değer",seasonal_naive:"Geçen yılın aynı ayı",moving_average:"3 aylık ortalama",weighted_average:"Ağırlıklı ortalama",holt:"Holt",theta:"Theta",sba:"SBA",tsb:"TSB",drift:"Doğrusal eğilim",median_12:"12 aylık medyan"};
type Result={csv:string,metadata:{coverage:{complete_months:string[]}},units:number[],revenue:number[],scores:Record<string,Record<string,number|null>>};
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
    const timer=setTimeout(()=>request<Result>("/synthetic",{...post(config),signal:controller.signal}).then(r=>{if(!controller.signal.aborted)show(r)}).catch(e=>{if(!controller.signal.aborted)fail(e.message)}),180);
    return ()=>{clearTimeout(timer);controller.abort()};
  },[config]);
  async function useData(r:Result){
    save(true);fail("");
    const form=new FormData();
    form.set("file",new Blob([r.csv],{type:"text/csv"}),"synthetic.csv");
    form.set("metadata",JSON.stringify(r.metadata));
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
    <button disabled={busy||!values.some(Boolean)} onClick={()=>useData(result)}>{busy?"Aktarılıyor…":"Veriyi kaydet ve satış geçmişine geç →"}</button>
    <small>Kaydedilen veri test dönemi dahil tüm ayları içerir. Satışlar ürün başına aylık tek işlem olarak kaydedilir.</small></>:!error&&<p>Hesaplanıyor…</p>}</div></div>
  </div>
}
