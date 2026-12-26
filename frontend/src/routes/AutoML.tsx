/** Training için aday uygunluğu ve parametreler, Evaluation için hata sıralaması. Kararı backend verir. */
import { Fragment, useId, useState } from "react";
import { Link } from "react-router";
import { errorMessage, post, useQuery } from "../api";
import { GuideHint } from "./GuideHint";
import { Notice, QueryNotice } from "./Notice";
import { useActiveDataset } from "./ActiveDataset";
import { evaluateModelGuide, ModelMethodGuide } from "./ModelMethodGuide";
import { guideHistoryPath, modelGuideSignals, type GuideHistoryPoint } from "./modelGuideSignals";
import "./automl.css";

type Metric = number | null;
interface Profile {
  start: string | null; end: string | null; months: number; zero_percent: Metric;
  adi: Metric; cv2: Metric; trend: Metric; seasonality: Metric; volatility: Metric;
  warnings: string[]; outliers: number; inactive_months: number; sparse: boolean;
}
interface Capability {
  id: string; name: string; enabled: boolean; reason: string; min_history: number; cost: string; version: string;
}
interface Saved {
  id: string; algorithm: string; created_at: string; active: boolean; experimental: boolean;
  fit_end: string; training_run_id: string; integrity: boolean;
}
interface Plan { profile: Profile; registry: Capability[]; models: Saved[] }
interface Result {
  status: "success" | "failed";
  metrics?: Record<string, Metric>;
  reasons?: string[]; error?: string;
  folds?: { origin: string; wape_percent: Metric; actual: number[]; predicted: number[] }[];
  horizon_mae?: number[]; seconds?: number;
  prediction_seconds?: number; peak_python_bytes?: Metric;
}
export interface AutoReport extends Omit<Plan, "models"> {
  results: Record<string, Result>; winner: string | null; recommended: string | null;
  selected: string; reason: string; production: boolean; origins: string[]; reference: string;
  audit?: Result | null; refit_seconds: number; version: string;
  training_seconds?: number;
  uncertainty?: { lower: number[]; upper: number[]; origins: number; point?: number[] } | null;
}
const fmt = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 3 });
const num = (v?: Metric, suffix = "") => typeof v === "number" ? fmt.format(v) + suffix : "—";
const pct = (v?: Metric) => num(v, "%");

/** Formdaki mod ve varsa algoritma parametresini TrainingRequest alanlarına dönüştürür. */
// BÖLÜM | MODEL SEÇİMİ
// Eğitim modunu isteğe ekler. Manuel seçimde algoritmayı, basit üstel düzeltmede (SES) güncel
// verinin ağırlığı olan alfa değerini gönderir.
export function trainingOptions(mode: string, form: FormData) {
  if (!mode) return {};
  const algorithm = form.get("algorithm");
  return {
    mode, force: form.has("force"),
    ...(mode === "manual" && { algorithm }),
    ...(algorithm === "ses" && { params: { alpha: Number(form.get("alpha")) } }),
  };
}

export function usePlan(dataset: string | null, scope: string, entity: string, mode: string) {
  const params = new URLSearchParams({ dataset_id: dataset ?? "", scope, mode });
  if (entity) params.set("entity_id", entity);
  return useQuery<Plan>(dataset && mode && (scope === "company" || entity) ? "/automl?" + params : null);
}

function Quality({ profile: p, registry }: Pick<Plan, "profile" | "registry">) {
  return <>
    <div className="ml-summary">
      <strong>{p.start} – {p.end} · {p.months} ay</strong>
      <p>{p.sparse ? "Seyrek talep" : "Düzenli veya yoğun talep"} · Sıfır satış {pct(p.zero_percent)} · {p.outliers} aykırı değer</p>
      {p.warnings.map(w => <p key={w} className="notice">{w}</p>)}
    </div>
    <details className="more-options">
      <summary>Seri özellikleri ve model uygunluğu · {registry.filter(r => r.enabled).length} / {registry.length}</summary>
      <dl className="summary">
        <div><dt>Talep aralığı (ADI)</dt><dd>{num(p.adi, " ay")}</dd></div>
        <div><dt>Talep değişkenliği (CV²)</dt><dd>{num(p.cv2)}</dd></div>
        <div><dt>Aylık eğilim (GBP)</dt><dd>{num(p.trend)}</dd></div>
        <div><dt>12 ay gecikmeli korelasyon</dt><dd>{num(p.seasonality)}</dd></div>
        <div><dt>Oynaklık (CV)</dt><dd>{num(p.volatility)}</dd></div>
        <div><dt>Son satıştan sonra</dt><dd>{num(p.inactive_months, " ay")}</dd></div>
      </dl>
      <ul className="ml-list">{registry.map(r => <li key={r.id}>
        <strong>{r.name}</strong> · {r.version} · {r.enabled ? "Uygun" : "Devre dışı"} {r.reason}
        <small>En az {r.min_history} ay · Maliyet {({ low: "düşük", medium: "orta", high: "yüksek" } as Record<string, string>)[r.cost] ?? r.cost}</small>
      </li>)}</ul>
    </details>
  </>;
}

export function AutoPlan({ mode, query }: { mode: string; query: ReturnType<typeof usePlan> }) {
  const [method, setMethod] = useState("");
  const plan = query?.data;
  return <>
    <GuideHint title="AutoML ve baseline">AutoML uygun modelleri geçmişte aynı aylarda dener. Baseline, yeni yöntemin geçmesi gereken basit referans tahmindir.</GuideHint>
    <QueryNotice query={query} loading="Seri seçimini bekliyor veya uygunluk hesaplanıyor…" />
    {plan && <>
      <Quality {...plan} />
      {mode === "manual" && <>
        <label>Deneysel algoritma
          <select required name="algorithm" value={method} onChange={e => setMethod(e.target.value)}>
            <option value="">Bir yöntem seç</option>
            {plan.registry.map(r => <option key={r.id} value={r.id} disabled={!r.enabled}>{r.name}{!r.enabled && " · " + r.reason}</option>)}
          </select>
        </label>
        {method === "ses" && <label>Yeni gözlemin ağırlığı (α)<input required type="number" name="alpha" min="0.1" max="0.9" step="0.1" defaultValue="0.3" /></label>}
      </>}
      <p className="form-hint">Son eğitim ayından sonraki 12 ay tek seferde tahmin edilir. Aynı ayarlarla kaydedilmiş sağlam bir model varsa yeniden kullanılır.</p>
      {plan.models.length > 0 && <>
        <label className="ml-force"><input type="checkbox" name="force" /> Yeniden eğit ve yeni sürüm kaydet</label>
        <details className="more-options"><summary>Kayıtlı modeller ve geri dönüş</summary><Versions models={plan.models} /></details>
      </>}
    </>}
  </>;
}

function Versions({ models }: { models: Saved[] }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [active, setActive] = useState(models.find(m => m.active)?.id);
  // BÖLÜM | MODEL ETKİNLEŞTİRME
  // Kullanıcı onay verince model kimliğini /models/{id}/activate adresine gönderir.
  // Ekranı sunucunun döndürdüğü etkin sürümle günceller.
  async function activate(id: string) {
    if (!window.confirm("Seçilen sürüm bu seri için etkinleştirilsin mi? Önceki tahminler korunur.")) return;
    setBusy(true);
    setError("");
    try {
      const response = await post<{ id: string }>("/models/" + id + "/activate", {});
      setActive(response.id);
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }
  return <>
    {error && <Notice kind="failed">{error}</Notice>}
    <ul className="ml-list">{models.map(m => <li key={m.id}>
      <Link to={"/evaluation?model=" + m.id}>{m.algorithm} · {new Date(m.created_at).toLocaleString("tr-TR")}</Link>
      {m.id === active && <strong> · Aktif model</strong>}{m.experimental && " · Deneysel"}
      <small>Eğitim sonu {m.fit_end.slice(0, 7)} · <Link to={"/training/" + m.training_run_id}>Eğitim kaydı</Link></small>
      {!m.integrity ? <span className="notice">Dosya eksik veya bozuk. Yeniden eğit.</span> :
        m.id !== active && <button className="secondary-button" type="button" disabled={busy} onClick={() => activate(m.id)}>Bu sürüme dön</button>}
    </li>)}</ul>
  </>;
}

type Bar = [string, Metric | undefined];
function Bars({ title, data, suffix = "" }: { title: string; data: Bar[]; suffix?: string }) {
  const max = Math.max(1, ...data.map(([, value]) => value ?? 0));
  if (!data.some(([, value]) => typeof value === "number")) return null;
  return <figure className="ml-bars">
    <figcaption>{title}</figcaption>
    {data.map(([label, value]) => <div key={label}>
      <span>{label}</span><span className="ml-track">{value != null && <i style={{ width: (100 * value / max) + "%" }} />}</span>
      <span>{num(value, suffix)}</span>
    </div>)}
  </figure>;
}

// BÖLÜM | MODEL BAŞARISI
// Her doğrulama döneminde model yalnızca o tarihe kadarki veriyi görür.
// WAPE değerlerinin standart sapması, hatanın dönemden döneme ne kadar değiştiğini gösterir.
function Diagnostics({ result }: { result: Result }) {
  const folds = result.folds ?? [];
  const [index, setIndex] = useState(folds.length - 1);
  const fold = folds[index];
  const m = result.metrics;
  if (!fold) return <p>Bu yöntem için doğrulama penceresi yok.</p>;
  return <>
    <dl className="summary">
      <div><dt>MASE</dt><dd>{num(m?.mase)}</dd></div>
      <div><dt>RMSSE</dt><dd>{num(m?.rmsse)}</dd></div>
      <div><dt>Medyan hata (GBP)</dt><dd>{num(m?.median_error)}</dd></div>
      <div><dt>Mutlak bias</dt><dd>{pct(m?.abs_bias_percent)}</dd></div>
      <div><dt>Ortalama WAPE</dt><dd>{pct(m?.mean_wape_percent)}</dd></div>
      <div><dt>Tahmin süresi</dt><dd>{num(result.prediction_seconds == null ? null : result.prediction_seconds * 1e6, " µs")}</dd></div>
      <div><dt>Tepe Python belleği</dt><dd>{num(result.peak_python_bytes == null ? null : result.peak_python_bytes / 1024, " KiB")}</dd></div>
      <div><dt>En yüksek WAPE</dt><dd>{pct(m?.worst_wape_percent)}</dd></div>
      <div><dt>WAPE standart sapması</dt><dd>{num(m?.std_wape_percent, " puan")}</dd></div>
      <div><dt>WAPE ≤ %30 olan başlangıçlar</dt><dd>{pct(m?.success_rate_percent)}</dd></div>
    </dl>
    <div className="ml-grid">
      <Bars title="Ufka göre MAE (GBP)" data={(result.horizon_mae ?? []).map((v, i) => [(i + 1) + ". ay", v])} />
      <Bars title="Eğitim bitişine göre WAPE" suffix="%" data={folds.map(f => [f.origin, f.wape_percent])} />
    </div>
    <label>Eğitim bitiş ayı
      <select value={index} onChange={e => setIndex(Number(e.target.value))}>
        {folds.map((f, i) => <option key={f.origin} value={i}>{f.origin}</option>)}
      </select>
    </label>
    <Bars title="İzleyen aylarda gerçekleşen ve tahmin edilen ciro (GBP)"
      data={fold.actual.flatMap((v, i): Bar[] => [[(i+1) + ". ay · Gerçek", v], [(i+1) + ". ay · Tahmin", fold.predicted[i]]])} />
  </>;
}

function ErrorBand({ band }: { band: NonNullable<AutoReport["uncertainty"]> }) {
  const max = Math.max(1, ...band.upper, ...(band.point ?? []));
  const x = (index: number) => 25 + 50 * index;
  const y = (value: number) => 166 - value * 152 / max;
  const points = (values: number[]) => values.map((value, i) => x(i) + "," + y(value));
  return <figure className="forecast-comparison">
    <figcaption>Gelecek 12 ay · Geçmiş hatalara göre tahmin aralığı (GBP)</figcaption>
    <p>{band.origins} doğrulama başlangıcındaki en düşük ve en yüksek hata, her ay için ayrı kullanılır. Bu bant belirli bir güven düzeyini garanti etmez.</p>
    <svg aria-hidden="true" viewBox="0 0 600 200">
      <polygon fill="#bfd6f7" points={[...points(band.upper), ...points(band.lower).reverse()].join(" ")} />
      {band.point && <polyline className="chart-forecast" points={points(band.point).join(" ")} />}
      {band.lower.map((_, i) => <text key={i} x={x(i)} y="188" textAnchor="middle">{i+1}. ay</text>)}
    </svg>
    <details className="more-options">
      <summary>Aylık tutarları göster</summary>
      <table><thead><tr><th>Ay</th><th>Alt</th><th>Tahmin</th><th>Üst</th></tr></thead>
        <tbody>{band.lower.map((v, i) => <tr key={i}>
          <th scope="row">{i+1}</th><td>{num(v)}</td><td>{num(band.point?.[i])}</td><td>{num(band.upper[i])}</td>
        </tr>)}</tbody>
      </table>
    </details>
  </figure>;
}

const columns = ["Model adı", "WAPE", "MAE", "RMSE", "Bias", "Süre", "Durum"];
/** En iyi ölçüm ile üretime önerilen aday farklı olabilir. Sunucu gerekçelerini koru. */
// BÖLÜM | MODEL KARŞILAŞTIRMA
// automl.py içindeki rank_candidates, en düşük WAPE’li adayı winner olarak döndürür.
// recommended ise tüm güvenilirlik kontrollerini geçenler arasındaki en düşük WAPE’li adaydır.
export function Comparison({ report: r, dataset, scope, entity }: {
  report: AutoReport; dataset: string; scope: string; entity: string;
}) {
  const versions = usePlan(dataset, scope, entity, "auto");
  const [filter, setFilter] = useState("");
  const [sort, setSort] = useState({ index: 1, direction: 1 });
  const [choice, setChoice] = useState(r.selected);
  const [openGuide, setOpenGuide] = useState<string | null>(null);
  const guideId = useId();
  const { start, end } = r.profile;
  const history = useQuery<{ points: GuideHistoryPoint[] }>(guideHistoryPath(start, end, dataset, scope, entity));
  const signals = modelGuideSignals(r.profile, history?.data?.points);
  const name = (id: string | null) => id ? r.registry.find(x => x.id === id)?.name ?? id : "Yok";
  const candidates = Object.entries(r.results).map(([id, result]) => {
    const m = result.metrics;
    const status = result.status === "failed" ? "Başarısız" : id === r.selected ? "Seçildi" : "Tamamlandı";
    const values = [name(id), m?.wape_percent, m?.mae_gbp, m?.rmse_gbp, m?.bias_percent, result.seconds, status];
    return { id, result, values, status };
  });
  const success = candidates.filter(c => c.result.status === "success");
  const rows = candidates.filter(c => (name(c.id) + " " + c.status + " " + c.id).toLocaleLowerCase("tr-TR").includes(filter.trim().toLocaleLowerCase("tr-TR")))
    .sort((a, b) => {
      const x = a.values[sort.index], y = b.values[sort.index];
      if (x == null || y == null) return Number(x == null) - Number(y == null);
      return sort.direction * (typeof x === "string" ? x.localeCompare(String(y), "tr") : x - Number(y));
    });
  return <>
    <section className="panel ml-report">
      <h2>Model karşılaştırması</h2>
      <div className="ml-grid">
        <div className="ml-summary">En düşük WAPE<strong>{name(r.winner)}</strong></div>
        <div className="ml-summary">Önerilen yöntem<strong>{name(r.recommended)}</strong></div>
        <div className="ml-summary">{r.production ? "Üretim" : "Deneysel"} · bu kayıt<strong>{name(r.selected)}</strong></div>
      </div>
      <p>{r.reason}</p>
      <p>Referans · {name(r.reference)} · {r.origins.length} başlangıç · 12 aylık doğrulama</p>
      <p>{r.version} · Eğitim ve doğrulama {num(r.training_seconds, " sn")} · Son eğitim {num(r.refit_seconds, " sn")}</p>
      {r.audit && <p>Seçimden sonra son 12 ayda kontrol · WAPE {pct(r.audit.metrics?.wape_percent)} · Bias {pct(r.audit.metrics?.bias_percent)}</p>}
      <p className="form-hint">Bağımsız test ve kalibre edilmiş tahmin aralığı yok. Çizgi, hesaplanamayan ölçümü gösterir. Karar koşullarını görmek için durum hücresini aç.</p>
      <GuideHint title="Validation ve overfitting">Doğrulamada geçmişin her kesiminden sonraki 12 ayı saklarız. Aşırı uyum, geçmişi çok iyi öğrenen bir modelin yeni aylarda aynı başarıyı sürdürememesidir. Bunun için farklı başlangıçları ve büyük hataları da inceleriz.</GuideHint>
      <div className="ml-tools">
        <strong>{success.length} başarılı · {candidates.length - success.length} başarısız</strong>
        <input aria-label="Modelleri filtrele" type="search" placeholder="Yöntem veya durum ara" value={filter} onChange={e => setFilter(e.target.value)} />
      </div>
      <div className="table-scroll" tabIndex={0} role="region" aria-label="Aday sonuçları">
        <table>
          <caption>Doğrulama sonuçları · Tutarlar GBP</caption>
          <thead><tr>{columns.map((label, i) => <th key={label} aria-sort={sort.index !== i ? "none" : sort.direction === 1 ? "ascending" : "descending"}>
            <button onClick={() => setSort({ index: i, direction: sort.index === i ? -sort.direction : 1 })}>{label}{sort.index === i && (sort.direction === 1 ? " ↑" : " ↓")}</button>
          </th>)}<th scope="col" className="ml-guide-column">Yöntem rehberi</th></tr></thead>
          <tbody>{rows.map(({ id, result, status }) => {
            const expanded = openGuide === id;
            const panelId = guideId + "-" + id;
            const guide = evaluateModelGuide(id, signals);
            return <Fragment key={id}>
              <tr className={id === r.selected ? "ml-selected" : ""}>
                <th scope="row">{name(id)}</th>
                <td>{pct(result.metrics?.wape_percent)}</td><td>{num(result.metrics?.mae_gbp)}</td>
                <td>{num(result.metrics?.rmse_gbp)}</td><td>{pct(result.metrics?.bias_percent)}</td>
                <td>{num(result.seconds, " sn")}</td>
                <td>{result.reasons?.length || result.error ? <details><summary>{status}</summary>{result.error ?? result.reasons?.join(" · ")}</details> : status}</td>
                <td className="ml-guide-column">
                  <button type="button" className="ml-guide-toggle" aria-label={name(id) + " yöntem rehberi"}
                    title={guide?.summary} aria-description={guide?.summary}
                    style={{ backgroundImage: guide?.background }}
                    aria-expanded={expanded} aria-controls={expanded ? panelId : undefined}
                    onClick={() => setOpenGuide(expanded ? null : id)}>?</button>
                </td>
              </tr>
              {expanded && <tr id={panelId}>
                <td colSpan={columns.length + 1} className="ml-guide-cell">
                  <ModelMethodGuide guide={guide} name={name(id)} />
                </td>
              </tr>}
            </Fragment>;
          })}</tbody>
        </table>
        {!rows.length && <p>Eşleşen yöntem bulunamadı.</p>}
      </div>
      <Bars title="Toplam WAPE · düşük değer daha iyi" data={rows.map(c => [name(c.id), c.result.metrics?.wape_percent])} suffix="%" />
      <Quality {...r} />
      {r.uncertainty && <ErrorBand band={r.uncertainty} />}
    </section>
    <section className="panel ml-report">
      <h2>Hata ve istikrar</h2>
      <label>İncelenen yöntem
        <select value={choice} onChange={e => setChoice(e.target.value)}>
          {success.map(c => <option key={c.id} value={c.id}>{name(c.id)}</option>)}
        </select>
      </label>
      {r.results[choice] && <Diagnostics key={choice} result={r.results[choice]} />}
    </section>
    <section className="panel">
      <h2>Model sürümleri</h2>
      <QueryNotice query={versions} loading="Sürümler kontrol ediliyor…" />
      {versions?.data && <Versions models={versions.data.models} />}
      <Link to={"/training?" + new URLSearchParams({ mode: "auto", dataset, scope, entity })}>Eğitim ayarlarını aç</Link>
    </section>
  </>;
}

export function Monitor({ run, scope, entity }: { run: string; scope: string; entity: string }) {
  const { dataset } = useActiveDataset();
  const [target, setTarget] = useState("");
  const query = useQuery<{ metrics: { wape_percent: Metric; bias_percent: Metric } | null; months: number; retrain: boolean; reason: string }>(
    target ? "/forecasts/" + run + "/monitor?dataset_id=" + encodeURIComponent(target) : null);
  const data = query?.data;
  return <details className="more-options">
    <summary>Yeni satışlarla performansı izle</summary>
    <form className="form" onSubmit={e => {
      e.preventDefault();
      setTarget(String(new FormData(e.currentTarget).get("target")).trim());
    }}>
      <label>Güncel veri seti kimliği<input name="target" defaultValue={dataset ?? ""} required /></label>
      <button>Gerçekleşenlerle karşılaştır</button>
    </form>
    {target && <QueryNotice query={query} loading="Ortak dönemler kontrol ediliyor…" />}
    {data && <p>{data.months} ay · WAPE {pct(data.metrics?.wape_percent)} · Bias {pct(data.metrics?.bias_percent)} · {data.reason}{" "}
      {data.retrain && <Link to={"/training?" + new URLSearchParams({ mode: "auto", dataset: target, scope, entity })}>Yeniden eğitimi planla</Link>}</p>}
  </details>;
}
