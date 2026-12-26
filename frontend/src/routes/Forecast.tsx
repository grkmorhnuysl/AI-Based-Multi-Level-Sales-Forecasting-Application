/** AppRoutes tahmin ve arşiv ekranları. Model ve seri seçimini kaydedilen aylık noktalarla eşleştirir. */
import type { HistoryPoint } from "./PageShared";
import { MonthExplorer } from "./MonthExplorer";
import { GuideHint } from "./GuideHint";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { post, useQuery, waiting, type Run } from "../api";
import { Notice, QueryNotice } from "./Notice";
import { useActiveDataset } from "./ActiveDataset";
import { Monitor } from "./AutoML";
import { ForecastHistory, SeriesCoverageSummary, SeriesFields, TargetField, scopeLabels, seriesPayload, type Scope } from "./SeriesFields";
import { money, Page, MoreOptions, ActionError, Status, useAction, nextMonth, Lookup } from "./PageShared";

interface ForecastRun extends Run {
  dataset_id: string;
  model_id: string;
  scope: Scope;
  entity_id: string | null;
  returned_horizon: number;
  total_horizon: number;
  fiscal_start: string;
  fit_end?: string;
  currency: string;
  provenance?: { algorithm?: string } | null;
  points: { target_month: string; value: string }[] | null;
}

const forecastMethods: Record<string, { name: string; explanation: string }> = {
  seasonal_naive: {
    name: "Geçen yılın aynı ayı",
    explanation: "Model son 12 tam ayın cirosunu aynı ay sırasıyla tekrar eder. Trend veya büyüme tahmini eklemez.",
  },
  naive: {
    name: "Son tam ay",
    explanation: "Model son tam ayın cirosunu her tahmin ayı için kullanır.",
  },
  median_12: {
    name: "Son 12 ayın ortanca cirosu",
    explanation: "Model son 12 tam ayın ortanca cirosunu her tahmin ayı için kullanır.",
  },
};

export function Forecast() {
  const [params] = useSearchParams();
  const { id } = useParams();
  return <ForecastPage key={id ?? params.toString()} id={id} params={params} />;
}

// BÖLÜM | KAYITLI TAHMİNLER
// ForecastHistory, seçili veri setinin tamamlanan tahminlerini listeler.
// İş kimliği biliniyorsa /forecast/:id ile doğrudan açılır.
export function SavedForecastsPage() {
  const [params] = useSearchParams();
  const active = useActiveDataset();
  const dataset = params.get("dataset") ?? active.dataset;
  const navigate = useNavigate();
  return <Page title="Kayıtlı tahminler">
    <ForecastHistory key={dataset} initialDataset={dataset} />
    <MoreOptions title="Tahmin kimliğiyle aç">
      <Lookup label="Kayıtlı tahmin kimliği" action={(key) => navigate("/forecast/" + encodeURIComponent(key))} />
    </MoreOptions>
  </Page>;
}

// BÖLÜM | SATIŞ TAHMİNİ
// AutoML için başlangıcı eğitimin bittiği aydan sonraki aya sabitler.
// Adreste iş kimliği varsa mevcut tahmini sorgular.
function ForecastPage({ id, params }: { id?: string; params: URLSearchParams }) {
  const active = useActiveDataset();
  const navigate = useNavigate();
  const action = useAction<Run>();
  const query = useQuery<ForecastRun>(id ? "/forecast-runs/" + encodeURIComponent(id) : null, waiting);
  const [model, setModel] = useState(params.get("model") ?? "");
  const [year, setYear] = useState<string | null>(null);
  const guided = !!params.get("model");
  const validModelId = /^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(model.trim());
  const modelQuery = useQuery<{ fit_end: string; automl?: unknown }>(!id && validModelId
    ? `/models/${encodeURIComponent(model.trim())}/evaluation` : null);
  const fitEnd = modelQuery?.data?.fit_end;
  const fixedStart = modelQuery?.data?.automl && fitEnd ? nextMonth(fitEnd) : null;
  const firstYear = fitEnd ?
    Number(fitEnd.slice(0, 4)) + (fitEnd.slice(5, 7) === "12" ? 1 : 0) : null;
  function changeModel(value: string) {
    setModel(value);
    setYear(null);
  }
  // BÖLÜM | SATIŞ TAHMİNİ
  // Modeli, satış kapsamını ve başlangıç tarihini /forecast-runs adresine gönderir.
  // Dönen iş kimliğiyle sonuç ekranını açar.
  async function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const series = seriesPayload(fields);
    const created = await action.execute(() => post<Run>("/forecast-runs", {
      ...series,
      model_id: String(fields.get("model")).trim(),
      fiscal_start: fixedStart ?? `${String(fields.get("fiscal")).padStart(4, "0")}-12-01`,
    }));
    if (created) {
      active.selectDataset(series.dataset_id);
      navigate("/forecast/" + created.id);
    }
  }
  const form = <form className="panel form" onSubmit={start}>
        {fixedStart ? <p>AutoML · {fixedStart.slice(0, 7)} itibarıyla 12 ay</p> : <>
        <label>Tahmin hangi yıl başlasın?
          <input name="fiscal" type="number" min={firstYear ?? 1} max={9998}
            value={year ?? firstYear ?? ""} onChange={(event) => setYear(event.target.value)} aria-describedby="forecast-period" required />
        </label>
        <GuideHint title="Tahmin takvimi">
          {Number(year ?? firstYear) > 0 ? <>Aralık {year ?? firstYear} – Kasım {Number(year ?? firstYear) + 1}. </> : null}
          On iki ay tek seferde hesaplanır. Yıl içinde gerçekleşen satışlar bu tahmine eklenmez.
        </GuideHint>
        <p id="forecast-period" className="form-hint">Tahmin, seçtiğin yılın 1 Aralık tarihinden başlayarak 12 ayı kapsar.</p>
        </>}
        {validModelId && !modelQuery && <Notice kind="loading">Önerilen başlangıç yılı hesaplanıyor…</Notice>}
        <button disabled={action.busy || (guided && (!model || (validModelId && !modelQuery)))}>
          {action.busy ? "Başlatılıyor…" : "Tahmin oluştur"}
        </button>
        <ActionError error={action.error} />
        <details className="more-options" open={guided ? undefined : true}>
          <summary>Veri ve model ayarları</summary>
          <div className="form">
            <SeriesFields initialDataset={params.get("dataset") ?? active.dataset} initialScope={params.get("scope")} initialEntity={params.get("entity")} onSeriesChange={() => changeModel("")} />
            <TargetField revenueOnly />
            <label>Model kimliği <input name="model" value={model} onChange={(event) => changeModel(event.target.value)} required /></label>
          </div>
        </details>
      </form>
  return <Page title={id ? "12 aylık satış tahmini" : "Tahmin dönemini seç"}>
    {!id && (guided ? form : <>
      <div className="panel guide-panel">
        <p>Yeni tahmin oluşturmak için önce geçmiş satışlardan bir model hazırla.</p>
        <Link className="button" to="/forecast-guide">Uygun tahmin yöntemini seç</Link>
      </div>
      <MoreOptions title="Mevcut modelle tahmin oluştur">{form}</MoreOptions>
    </>)}
    {id && <QueryNotice query={query} loading="Tahmin durumu alınıyor…" />}
    {query?.data && <ForecastResult result={query.data} />}
  </Page>;
}

// BÖLÜM | TAHMİN SONUCU
// İş sürerken durumunu gösterir.
// Tahmin hazır olunca kullanılan yöntemi ve aylık sonuçları aynı ekranda sunar.
function ForecastResult({ result }: { result: ForecastRun }) {
  const algorithm = result.provenance?.algorithm;
  const method = algorithm && Object.hasOwn(forecastMethods, algorithm) ? forecastMethods[algorithm] : null;
  const manualTraining = new URLSearchParams({
    mode: "manual", dataset: result.dataset_id, scope: result.scope,
  });
  if (result.entity_id) manualTraining.set("entity", result.entity_id);
  return <div className="panel">
    <Status run={result} />
    <p><strong>Kapsam</strong> {scopeLabels[result.scope]}{result.entity_id && " · " + result.entity_id}</p>
    {waiting(result) && <p>12 aylık tahmin hesaplanıyor. Sonuç hazır olduğunda burada görünecek.</p>}
    {method && <div className="forecast-method">
      <p><strong>Tahmin yöntemi</strong> {method.name}</p>
      <p>{method.explanation}</p>
    </div>}
    {result.status === "Completed" && <div className="actions">
      <Link className="button" to={"/training?" + manualTraining}>Başka yöntemle tahmin oluştur</Link>
    </div>}
    {result.points?.length ? <ForecastComparison result={result} points={result.points} /> : null}
    {result.status === "Completed" && <Monitor key={result.id} run={result.id} scope={result.scope} entity={result.entity_id ?? ""} />}
    {result.status === "Failed" && <Link to={"/training?mode=auto&dataset=" + result.dataset_id}>Modeli kontrol et ve yeniden eğit</Link>}
    {result.status === "Completed" && <SeriesCoverageSummary dataset={result.dataset_id}
      scope={result.scope} fitEnd={result.fit_end} />}
    <div className="actions">
      <Link to={"/saved-forecasts?" + new URLSearchParams({ dataset: result.dataset_id })}>
        Bu veri kümesinin kayıtlı tahminleri
      </Link>
    </div>
    <GuideHint title="Hata oranı nerede?">Büyüme önceki yıla göre değişimdir. Modelin geçmiş hataları performans kartlarında gösterilir.</GuideHint>
    <MoreOptions title="Tahmin ayrıntıları">
      <dl className="summary">
        <div><dt>Veri seti</dt><dd>{result.dataset_id}</dd></div>
        <div><dt>Model</dt><dd>{result.model_id}</dd></div>
        <div><dt>Tahmin</dt><dd>{result.id}</dd></div>
      </dl>
      {result.status === "Completed" && <Link to={"/evaluation?model=" + encodeURIComponent(result.model_id)}>Model değerlendirmesini aç</Link>}
    </MoreOptions>
  </div>;
}

// BÖLÜM | TAHMİN KARŞILAŞTIRMASI
// 12 aylık tahmini toplar.
// Büyüme oranını yalnızca önceki yılın tüm ayları tam ve toplam satış sıfırdan büyükse hesaplar.
function ForecastComparison({ result, points }: { result: ForecastRun; points: NonNullable<ForecastRun["points"]> }) {
  const fiscalYear = Number(result.fiscal_start.slice(0, 4));
  const start = fiscalYear > 1 ? String(fiscalYear - 1).padStart(4, "0") + result.fiscal_start.slice(4) : result.fiscal_start;
  const end = nextMonth(points[points.length - 1].target_month);
  const params = new URLSearchParams({ start, end, scope: result.scope, target: "revenue" });
  if (result.entity_id) params.set("entity_id", result.entity_id);
  const history = useQuery<{ points: HistoryPoint[] }>(`/datasets/${result.dataset_id}/sales?${params}`);
  const actualByMonth = new Map(history?.data?.points.map((point) => [point.month, point]));
  const forecastByMonth = new Map(points.map((point) => [point.target_month, point.value]));
  const forecastTotal = points.reduce((sum, point) => sum + Number(point.value), 0);
  let previousTotal = 0;
  let comparable = fiscalYear > 1 && points.length === 12;
  for (let month = start; comparable && month < result.fiscal_start; month = nextMonth(month)) {
    const actual = actualByMonth.get(month);
    if (actual?.coverage !== "complete" || actual.actual === null) {
      comparable = false;
    } else {
      previousTotal += Number(actual.actual);
    }
  }
  const growth = comparable && previousTotal > 0 ? (forecastTotal - previousTotal) / previousTotal : null;
  const months = Array.from(new Set([...actualByMonth.keys(), ...forecastByMonth.keys()])).sort();
  const rows = months.map((month) => ({
    month,
    actual: actualByMonth.get(month)?.actual ?? null,
    partial: actualByMonth.get(month)?.coverage === "partial",
    forecast: forecastByMonth.get(month) ?? null,
  }));
  return <>
    <p className="forecast-total"><strong>12 aylık tahmin toplamı</strong> <span>{money.format(forecastTotal)}</span></p>
    <QueryNotice query={history} loading="Gerçekleşen satışlar yükleniyor…" />
    <GuideHint title="Ayları karşılaştır">Grafikten ay seç. AutoML doğrulama dönemlerinde tahmini aynı ayın gerçekleşen satışıyla karşılaştırabilirsin.</GuideHint>
    <MonthExplorer key={result.id} modelId={result.model_id} points={points} history={actualByMonth} />
    {history?.data && <p>
      <strong>{result.fiscal_start.slice(5, 7) === "12" ? "Önceki mali yıla göre tahmini büyüme" : "Önceki 12 aya göre tahmini büyüme"}</strong>{" "}
      {growth !== null
        ? new Intl.NumberFormat("tr-TR", { style: "percent", maximumFractionDigits: 2 }).format(growth)
        : comparable ? "Hesaplanamadı · önceki mali yıl cirosu sıfır."
          : "Hesaplanamadı · önceki mali yıl için 12 tam ay gerekli."}
    </p>}
    <div className="table-scroll" role="region" aria-label="Aylık tahmin sonuçları" tabIndex={0}>
      <table>
        <caption>Aylık {scopeLabels[result.scope].toLocaleLowerCase("tr-TR")} gerçekleşen ve tahmini ciro (GBP)</caption>
        <thead><tr><th>Ay</th><th>Gerçekleşen</th><th>Tahmin</th></tr></thead>
        <tbody>{rows.map(({ month, actual, partial, forecast }) => <tr key={month}>
          <th scope="row">{month.slice(0, 7)}</th>
          <td>{actual === null ? "—" : money.format(Number(actual))}{partial && " · Kısmi ay"}</td>
          <td>{forecast === null ? "—" : money.format(Number(forecast))}</td>
        </tr>)}</tbody>
      </table>
    </div>
  </>;
}
