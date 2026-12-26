/** Forecast grafiğinde aynı ayın tahmin ve karşılaştırma değerlerini ortak ölçekte çizer. */
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { errorMessage, post, useQuery, waiting, type Run } from "../api";
import type { ModelEvaluation } from "./Evaluation";
import { useActiveDataset } from "./ActiveDataset";
import { QueryNotice } from "./Notice";
import "./months.css";

type DemoRun = Run & { forecast_id?: string; progress?: {completed:number;total:number} };

// BÖLÜM | DEMO BAŞLATMA
// Hazır demo verisini seçer ve eğitimi başlatır.
// Eğitim kaydına forecast_id eklenince ilgili tahmin ekranına geçer.
export function DemoLaunch() {
  const navigate = useNavigate();
  const { selectDataset } = useActiveDataset();
  const [run, setRun] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const query = useQuery<DemoRun>(run ? "/training-runs/" + run : null, waiting);
  const data = query?.data;
  useEffect(() => {
    if (data?.forecast_id) navigate("/forecast/" + data.forecast_id);
  }, [data?.forecast_id, navigate]);

  async function launch() {
    setBusy(true);
    setRun("");
    setError("");
    try {
      const {dataset_id} = await post<{dataset_id:string}>("/datasets/ready/automl-demo", {});
      selectDataset(dataset_id, "AutoML demosu");
      const job = await post<Run>("/training-runs", {
        dataset_id, target:"revenue", scope:"company", experiment_version:"1", mode:"auto",
      });
      setRun(job.id);
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  const failure = error || query?.error || (data?.status === "Failed" && (data.reason || "Eğitim başarısız."));
  const pending = busy || (!!run && !failure);
  return <section className="demo-launch">
    <div><small>SENTETİK ÖRNEK  ·  96 AY</small>
      <h2>Satış tahminini ay ay keşfet</h2>
      <p>Beş yıllık doğrulama sonuçlarını incele, bir ay seç ve tahminle gerçekleşen satışı karşılaştır.</p>
      {failure && <p role="alert">{failure}</p>}
    </div>
    <button disabled={!!pending} onClick={launch}>{pending ?
      data?.progress ? "Modeller değerlendiriliyor · " + data.progress.completed + "/" + data.progress.total : "Örnek hazırlanıyor…"
      : "Örnek tahmini aç →"}</button>
  </section>;
}

type Point = { target_month:string; value:string };
type Actual = { actual:string|null; coverage:string };
const monthNames = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split(" ");
function label(month:string) {
  return monthNames[Number(month.slice(5,7))-1] + " " + month.slice(0,4);
}
function shift(month:string, by:number) {
  const index = Number(month.slice(0,4))*12 + Number(month.slice(5,7))-1+by;
  return String(Math.floor(index/12)).padStart(4,"0")+"-"+String(index%12+1).padStart(2,"0")+"-01";
}
const gbp = new Intl.NumberFormat("tr-TR",{style:"currency", currency:"GBP",maximumFractionDigits:2});
const percent = new Intl.NumberFormat("tr-TR",{style:"percent", maximumFractionDigits:2});
const money = (v?:number|null) => v == null ? "—" : gbp.format(v);
const pct = (v?:number|null) => v == null ? "—" : percent.format(v/100);

// BÖLÜM | AYLIK SATIŞ İNCELEME
// Doğrulamada tahmini aynı ayın gerçekleşen satışıyla karşılaştırır.
// Gelecek aylar için varsa önceki yılın aynı ayını gösterir.
export function MonthExplorer({modelId,points,history}:{
  modelId:string; points:Point[]; history:Map<string,Actual>;
}) {
  const query = useQuery<ModelEvaluation>("/models/"+encodeURIComponent(modelId)+"/evaluation");
  const model = query?.data;
  const report = model?.automl;
  const selected = report?.results[report.selected];
  const validation = model?.evaluations?.find(e=>e.partition==="validation");
  const metrics = selected?.metrics ?? (model && validation?.metrics[model.algorithm]);
  const name = report?.registry.find(r=>r.id===report.selected)?.name ?? model?.algorithm;
  const [period,setPeriod] = useState("future");
  const [index,setIndex] = useState(0);
  const blocks = [...(selected?.folds ?? []).map(f=>({...f,kind:"Doğrulama"})),
    ...(report?.audit?.folds ?? []).map(f=>({...f,kind:"Son kontrol"}))];
  const block = blocks.find(b=>b.origin===period);
  const rows = points.map(({target_month,value},i)=>{
    const previous = history.get(shift(target_month,-12));
    return {
      month:block ? shift(block.origin,i+1) : target_month,
      prediction:block ? block.predicted[i] : Number(value),
      comparison:block ? block.actual[i] : previous?.coverage==="complete" && previous.actual!=null ? Number(previous.actual) : null,
    };
  });
  const max = Math.max(1,...rows.flatMap(r=>[r.prediction,r.comparison??0]));
  const row = rows[index];
  const diff = row.comparison==null ? null : row.prediction-row.comparison;
  const comparison = block ? "Gerçekleşen" : "Geçen yıl aynı ay";
  const horizons = selected?.horizon_mae;
  const band = report?.uncertainty;
  // Use disjoint validation targets only. The post-selection audit stays separate.
  const errors = selected?.folds?.flatMap(f => f.actual.map((actual,i) => ({
    actual, absolute: Math.abs(f.predicted[i]-actual),
  }))) ?? [];
  const hits = errors.filter(e => e.absolute <= e.actual * 0.1).length;
  return <section className="mx">
    <div className="mx-top">
      <h2>Modelin geçmiş performansı</h2>
      <Link to={"/evaluation?model="+encodeURIComponent(modelId)}>Tüm modelleri karşılaştır →</Link>
    </div>
    <QueryNotice query={query} loading="Doğrulama sonuçları alınıyor…" />
    {model && <>
      <p><b>{name}</b> · {metrics?.observations ?? 0} doğrulama ayı{report && " · "+report.origins.length+" başlangıç"}</p>
      {metrics?.observations ? <>
        <div className="mx-stats">
          {[
            ["WAPE",pct(metrics.wape_percent),"Toplam satışa göre hata"],
            ["MAE",money(metrics.mae_gbp),"Ortalama mutlak hata"],
            ["RMSE",money(metrics.rmse_gbp),"Büyük hatalara duyarlı"],
            ["Bias",pct(metrics.bias_percent),"Artı fazla, eksi eksik tahmin"],
          ].map(([k,v,n])=><div key={k}><b>{k}</b><strong>{v}</strong><small>{n}</small></div>)}
        </div>
        {errors.length>0 && <div className="mx-hits">
          <div><b>{errors.length} ayın {hits} tanesinde</b> tahmin, gerçekleşen satışın ±%10 sınırında kaldı.</div>
          <strong>{percent.format(hits/errors.length)}</strong>
          <progress aria-label="Yüzde 10 sapma sınırındaki aylar" value={hits} max={errors.length}/>
          {errors.some(e=>e.actual===0) && <small>Sıfır satışlı aylarda yalnız sıfır tahmini bu sınıra girer.</small>}
        </div>}
        <p>WAPE düştükçe hata azalır. Bu ölçüler geçmiş doğrulamaya aittir. Gelecek ayların doğruluğu satışlar kapandığında ölçülebilir.</p>
      </> : <p>Bu model için yeterli doğrulama verisi yok.</p>}
    </>}
    <figure className="forecast-comparison">
      <div className="mx-top">
        <figcaption>Aylık ciro (GBP) · Tahmin başlangıcı {rows[0].month.slice(0,7)}</figcaption>
        {blocks.length>0 && <select aria-label="İncelenen dönem" value={period} onChange={e=>setPeriod(e.target.value)}>
          <option value="future">Tahmin · {label(points[0].target_month)} – {label(points[points.length-1].target_month)}</option>
          {blocks.slice().reverse().map(b=><option key={b.origin} value={b.origin}>
            {b.kind} · {label(shift(b.origin,1))} – {label(shift(b.origin,12))}
          </option>)}
        </select>}
      </div>
      <div className="mx-key"><span>Tahmin</span><span>{comparison}</span>
        {block && <b>Dönem WAPE {pct(block.wape_percent)}</b>}</div>
      <div className="mx-body">
        <div className="mx-chart" role="group" aria-label="Ay seç">
          {rows.map(({month,prediction,comparison:actual},i)=>{
            const forecastTitle = `Tahmin · ${label(month)} · ${money(prediction)}`;
            const actualMonth = block ? month : shift(month,-12);
            const actualTitle = `${comparison} · ${label(actualMonth)} · ${money(actual)}`;
            return <button key={month} aria-label={label(month)} aria-pressed={i===index} onClick={()=>setIndex(i)}
              aria-description={forecastTitle+"; "+actualTitle}>
              <span>
                <i title={forecastTitle} style={{height:100*prediction/max+"%"}}/>
                <i title={actualTitle} style={{height:100*(actual??0)/max+"%"}}/>
              </span>
              {label(month).slice(0,3)}
            </button>;
          })}
        </div>
        <div className="mx-focus" aria-live="polite">
          <div className="mx-top">
            <button aria-label="Önceki ay" disabled={!index} onClick={()=>setIndex(index-1)}>‹</button>
            <b>{label(row.month)}</b>
            <button aria-label="Sonraki ay" disabled={index===rows.length-1} onClick={()=>setIndex(index+1)}>›</button>
          </div>
          <small>Tahmini ciro</small><strong>{money(row.prediction)}</strong>
          <div>{comparison}<b>{money(row.comparison)}</b></div>
          <div>{block ? "Mutlak hata" : "Yıllık değişim"}<b>{diff==null ? "—" : block ? money(Math.abs(diff)) : row.comparison ? percent.format(diff/row.comparison) : "—"}</b></div>
          {block && <div>Mutlak hata oranı<b>{row.comparison && diff!=null ? percent.format(Math.abs(diff)/row.comparison) : "—"}</b></div>}
          {!block && horizons?.length===12 && <div>{index+1}. adım MAE<b>{money(horizons[index])}</b></div>}
          {!block && band && <small>Geçmiş hata bandı · {money(band.lower[index])} – {money(band.upper[index])}</small>}
        </div>
      </div>
      <p>Bir aya dokun veya oklarla ilerle. {block ? "Hata oranı, gerçekleşen satış sıfırsa hesaplanamaz." : "Yıllık değişim, tahmin ile geçen yılın aynı ayındaki satış arasındaki farkı gösterir."}</p>
    </figure>
  </section>;
}
