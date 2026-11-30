import { useState, type FormEvent, type ReactNode } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { ApiError, errorMessage, post, request, useQuery, waiting, type Run } from "../api";
import { Notice, QueryNotice } from "./Notice";
import { useActiveDataset } from "./ActiveDataset";

import { ForecastHistory, SeriesFields, TargetField, scopeLabels, seriesPayload, type Scope } from "./SeriesFields";

interface ImportResult {
  dataset_id: string;
  committed_count: number;
}

interface Dataset {
  id: string;
  sale_count: number;
  first_sale: string;
  last_sale: string;
  currency: string;
  policy_version: string;
  coverage: { complete_months: string[]; partial_months: string[] };
}

interface HistoryPoint {
  month: string;
  actual: string | null;
  coverage: "complete" | "partial" | "unknown";
}

interface TrainingRun extends Run {
  dataset_id: string;
  model_ids: string[];
  scope: Scope;
  entity_id: string | null;
}

type ExperimentWindow = { start: string; end: string };

interface TrainingExperiment {
  version: string;
  development_fit: ExperimentWindow;
  validation: ExperimentWindow;
  test_fit: ExperimentWindow;
  test: ExperimentWindow;
  demo_fit: ExperimentWindow;
  company_models: string[];
  sarima: { required_complete_training_months: number };
}

interface ForecastRun extends Run {
  dataset_id: string;
  model_id: string;
  scope: Scope;
  entity_id: string | null;
  returned_horizon: number;
  total_horizon: number;
  fiscal_start: string;
  currency: string;
  points: { target_month: string; value: string }[] | null;
}

const money = new Intl.NumberFormat("tr-TR", {
  style: "currency", currency: "GBP", maximumFractionDigits: 4,
});
const counts = new Intl.NumberFormat("tr-TR");
const statusLabels = { Pending: "Bekliyor", Processing: "İşleniyor", Completed: "Tamamlandı", Failed: "Başarısız" };
const coverageLabels = { complete: "Tam", partial: "Kısmi", unknown: "Bilinmiyor" };

function Page({ title, children }: { title: string; children: ReactNode }) {
  return <section className="workspace"><h1>{title}</h1>{children}</section>;
}

function ActionError({ error }: { error: Error | null }) {
  if (!error) return null;
  return <Notice kind={error instanceof ApiError && error.unavailable ? "unavailable" : "failed"}>
    {error.message}
  </Notice>;
}

function Status({ run }: { run: Run }) {
  return <>
    <Notice kind={run.status === "Failed" ? "failed" : run.status === "Completed" ? "completed" : "loading"}>
      <strong>Durum</strong> {statusLabels[run.status]}{run.reason && " · " + run.reason}
    </Notice>
  </>;
}

function useAction<T>() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  async function execute(action: () => Promise<T>) {
    setBusy(true);
    setError(null);
    try {
      return await action();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new Error(errorMessage(caught)));
      return null;
    } finally {
      setBusy(false);
    }
  }
  return { busy, error, execute };
}

export function Overview() {
  return <Page title="Şirket satış tahmini">
    <p>Canonical satış dosyasını yükleyin, aylık cironuzu inceleyin ve mali yıl tahmini oluşturun.</p>
    <div className="panel actions">
      <Link className="button" to="/upload">Veri yükle</Link>
      <Link to="/saved-forecasts">Kayıtlı tahmini aç</Link>
    </div>
  </Page>;
}

export function Upload() {
  const { selectDataset } = useActiveDataset();
  const action = useAction<ImportResult>();
  const [result, setResult] = useState<ImportResult | null>(null);
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setResult(null);
    const fields = new FormData(event.currentTarget);
    const metadata = fields.get("metadata");
    if (!(metadata instanceof File)) return;
    const imported = await action.execute(async () => {
      fields.set("metadata", await metadata.text());
      return request<ImportResult>("/datasets/import", { method: "POST", body: fields });
    });
    if (imported) {
      selectDataset(imported.dataset_id);
      setResult(imported);
    }
  }
  const details = action.error instanceof ApiError ? action.error.details : undefined;
  const validationFailed = action.error instanceof ApiError && action.error.code === "ValidationFailure";
  return <Page title="Veri yükleme">
    <form className="panel form" onSubmit={handleSubmit}>
      <label>Canonical satış CSV <input name="file" type="file" accept=".csv,text/csv" required /></label>
      <label>Metadata JSON <input name="metadata" type="file" accept=".json,application/json" required /></label>
      <button disabled={action.busy}>{action.busy ? "Yükleniyor…" : "Veriyi içe aktar"}</button>
      {validationFailed
        ? <Notice kind="failed">CSV dosyasının tamamı reddedildi. Bu yüklemeden hiçbir satış satırı kaydedilmedi.</Notice>
        : <ActionError error={action.error} />}
      {!!details?.issues?.length && <ul>
        {details.issues.map((item, index) => <li key={index}>Satır {item.row}, {item.field} · {item.reason}</li>)}
      </ul>}
      {details?.dataset_id && <Link to={historyUrl(details.dataset_id)}>Mevcut veriyi aç</Link>}
    </form>
    {result && <div className="panel">
      <Notice kind="completed">{counts.format(result.committed_count)} satış kaydedildi.</Notice>
      <Link className="button" to={historyUrl(result.dataset_id)}>Satış geçmişini aç</Link>
    </div>}
  </Page>;
}

function historyUrl(id: string) {
  return "/history?dataset=" + encodeURIComponent(id);
}

function nextMonth(date: string): string {
  const [year, month] = date.split("-").map(Number);
  const nextYear = String(month === 12 ? year + 1 : year).padStart(4, "0");
  const next = month === 12 ? "01" : String(month + 1).padStart(2, "0");
  return `${nextYear}-${next}-01`;
}

function Lookup({ label, action }: { label: string; action: (id: string) => void }) {
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const key = new FormData(event.currentTarget).get("id");
    if (typeof key === "string" && key.trim()) action(key.trim());
  }
  return <form className="panel form" onSubmit={submit}>
    <label>{label}<input name="id" required /></label>
    <button>Aç</button>
  </form>;
}

export function History() {
  const [params, setParams] = useSearchParams();
  const active = useActiveDataset();
  const id = params.get("dataset") ?? active.dataset;
  const dataset = useQuery<Dataset>(id ? "/datasets/" + encodeURIComponent(id) : null);
  const details = dataset?.data;
  return <Page title="Satış geçmişi">
    <Lookup label="Dataset kimliği" action={(key) => setParams({ dataset: key })} />
    {id && <QueryNotice query={dataset} loading="Veri yükleniyor…" />}
    {details && <div className="panel">
      <dl className="summary">
        <div><dt>Dataset</dt><dd>{details.id}</dd></div>
        <div><dt>Satış satırı</dt><dd>{counts.format(details.sale_count)}</dd></div>
        <div><dt>Tam ay</dt><dd>{details.coverage.complete_months.length}</dd></div>
      </dl>
      <Link className="button" to={"/training?dataset=" + details.id}>Model eğitimine geç</Link>
    </div>}
    {details?.first_sale && <HistorySeries key={details.id} dataset={details} />}
  </Page>;
}

function HistorySeries({ dataset }: { dataset: Dataset }) {
  const [filters, setFilters] = useState({
    start: dataset.first_sale.slice(0, 7),
    end: dataset.last_sale.slice(0, 7),
    scope: "company" as Scope,
    target: "revenue",
    entity: "",
  });
  const params = new URLSearchParams({
    start: filters.start + "-01",
    end: nextMonth(filters.end),
    scope: filters.scope,
    target: filters.target,
  });
  if (filters.entity) params.set("entity_id", filters.entity);
  const history = useQuery<{ points: HistoryPoint[] }>(`/datasets/${dataset.id}/sales?${params}`);
  const quantity = filters.target === "quantity";
  const targetLabel = quantity ? "Miktar" : "Ciro";
  return <>
    <form className="panel form" onSubmit={(event) => {
      event.preventDefault();
      const fields = new FormData(event.currentTarget);
      const { scope, target, entity_id } = seriesPayload(fields);
      setFilters({
        start: String(fields.get("start")), end: String(fields.get("end")),
        scope: scope as Scope, target: String(target), entity: entity_id ?? "",
      });
    }}>
      <SeriesFields initialDataset={dataset.id} history />
      <TargetField />
      <label>Başlangıç ayı <input name="start" type="month" defaultValue={filters.start} required /></label>
      <label>Bitiş ayı <input name="end" type="month" defaultValue={filters.end} required /></label>
      <button>Satış geçmişini filtrele</button>
    </form>
    <QueryNotice query={history} loading="Satış geçmişi yükleniyor…" />
    {history?.data?.points.length === 0 && <Notice kind="empty">Bu filtreye uyan satış geçmişi bulunamadı.</Notice>}
    {!!history?.data?.points.length && <HistoricalPatterns points={history.data.points} quantity={quantity} />}
    {!!history?.data?.points.length && <div className="panel table-scroll" role="region" aria-label="Satış geçmişi sonuçları" tabIndex={0}>
      <table>
        <caption>Aylık {scopeLabels[filters.scope].toLocaleLowerCase("tr-TR")} {quantity ? "satış miktarı" : "cirosu"}{filters.entity && " · " + filters.entity}</caption>
        <thead><tr><th>Ay</th><th>Ay durumu</th><th>{targetLabel}</th></tr></thead>
        <tbody>{history.data.points.map((point) => <tr key={point.month}>
          <td>{point.month.slice(0, 7)}</td><td>{coverageLabels[point.coverage]}</td>
          <td>{point.actual === null ? "—" : (quantity ? counts : money).format(Number(point.actual))}</td>
        </tr>)}</tbody>
      </table>
    </div>}
  </>;
}

function HistoricalPatterns({ points, quantity }: { points: HistoryPoint[]; quantity: boolean }) {
  const complete = points.filter((point) => point.coverage === "complete" && point.actual !== null);
  const lastSix = complete.slice(-6);
  const index = (key: string) => {
    const [year, month] = key.split("-").map(Number);
    return year * 12 + month;
  };
  const consecutive = lastSix.length === 6 && index(lastSix[5].month) - index(lastSix[0].month) === 5;
  const average = (rows: HistoryPoint[]) => rows.reduce((sum, row) => sum + Number(row.actual), 0) / rows.length;
  const seasonal = Array.from({ length: 12 }, (_, offset) => {
    const key = String(offset + 1).padStart(2, "0");
    const matches = complete.filter((row) => row.month.slice(5, 7) === key);
    return { key, count: matches.length, average: average(matches) };
  }).filter((row) => row.count >= 2);
  const formatter = quantity ? counts : money;
  return <details className="panel">
    <summary>Trend ve mevsimsellik</summary>
    <h2>Son aylardaki değişim</h2>
    {consecutive
      ? <p>Son üç tam ay ortalaması {formatter.format(average(lastSix.slice(3)))}. Önceki üç tam ay ortalaması {formatter.format(average(lastSix.slice(0, 3)))}.</p>
      : <p>Bu seçimde ardışık altı tam ay bulunmuyor.</p>}
    <h2>Takvim ayına göre gerçekleşen ortalama</h2>
    {seasonal.length ? <table>
      <thead><tr><th>Takvim ayı</th><th>Tam gözlem</th><th>Ortalama</th></tr></thead>
      <tbody>{seasonal.map((row) => <tr key={row.key}><td>{row.key}</td><td>{row.count}</td><td>{formatter.format(row.average)}</td></tr>)}</tbody>
    </table> : <p>Aynı takvim ayı için iki tam gözlem bulunmuyor.</p>}
  </details>;
}

function TrainingPlan({ experiment }: { experiment: TrainingExperiment }) {
  const periods = [
    ["Geliştirme eğitimi", experiment.development_fit],
    ["Doğrulama", experiment.validation],
    ["Test öncesi eğitim", experiment.test_fit],
    ["Bağımsız test", experiment.test],
    ["Demo için yeniden eğitim", experiment.demo_fit],
  ] as const;
  return <fieldset>
    <legend>Deney planı</legend>
    <label>Eğitim yöntemi
      <select name="method">
        <option value="">Otomatik baseline seçimi ({experiment.company_models.join(", ")})</option>
        <option value="adaptive_median">Seriye göre mevsimsel tahmin veya medyan · Online Retail II ürün ve müşteri</option>
        <option value="median_12">Deneysel 12 aylık medyan · Online Retail II ürün ve müşteri</option>
        <option disabled>SARIMA · {experiment.sarima.required_complete_training_months} tam eğitim ayı gerekir</option>
        <option value="xgboost">XGBoost ve baseline karşılaştırması · ülke, ürün, müşteri</option>
      </select>
    </label>
    <p>Medyan yöntemi altı aylık tarihsel testte değerlendirildi. 12 aylık hata oranı henüz ölçülmedi.</p>
    <p>XGBoost için en az 20 uygun seri ve 100 eğitim satırı gerekir. Adayın doğrulama sonucu demo tahmininden ayrı gösterilir.</p>
    <dl className="summary">
      {periods.map(([label, period]) => <div key={label}>
        <dt>{label}</dt><dd>{period.start} – {period.end}</dd>
      </div>)}
    </dl>
  </fieldset>;
}

export function Training() {
  const [params] = useSearchParams();
  const active = useActiveDataset();
  const dataset = params.get("dataset") ?? active.dataset;
  const { id } = useParams();
  const navigate = useNavigate();
  const action = useAction<Run>();
  const experimentQuery = useQuery<TrainingExperiment>(id ? null : "/experiments/1");
  const experiment = experimentQuery?.data;
  const query = useQuery<TrainingRun>(id ? "/training-runs/" + encodeURIComponent(id) : null, waiting);
  const run = query?.data;
  async function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!experiment) return;
    const fields = new FormData(event.currentTarget);
    const series = seriesPayload(fields);
    const method = fields.get("method");
    const created = await action.execute(() => post<Run>("/training-runs", {
      ...series, experiment_version: experiment.version,
      ...((method === "median_12" || method === "adaptive_median" || method === "xgboost") ? { method } : {}),
    }));
    if (created) {
      active.selectDataset(series.dataset_id);
      navigate("/training/" + created.id);
    }
  }
  return <Page title="Model eğitimi">
    {!id && <form className="panel form" onSubmit={start}>
      <SeriesFields key={dataset} initialDataset={dataset} />
      <QueryNotice query={experimentQuery} loading="Deney planı yükleniyor…" />
      {experiment && <TrainingPlan experiment={experiment} />}
      <button disabled={action.busy || !experiment}>{action.busy ? "Başlatılıyor…" : "Model eğitimini başlat"}</button>
      <ActionError error={action.error} />
    </form>}
    {id && <QueryNotice query={query} loading="Eğitim durumu alınıyor…" />}
    {run && <div className="panel">
      <p className="identifier">Eğitim {run.id}</p>
      <Status run={run} />
      {run.status === "Completed" && run.model_ids[0] && <p>
        <Link to={"/evaluation?model=" + encodeURIComponent(run.model_ids[0])}>Model değerlendirmesini aç</Link>
      </p>}
      {run.status === "Completed" && run.model_ids[0] && <Link className="button"
        to={"/forecast?" + new URLSearchParams({
          dataset: run.dataset_id, model: run.model_ids[0], scope: run.scope, entity: run.entity_id ?? "",
        })}>Mali yıl tahmini oluştur</Link>}
    </div>}
  </Page>;
}

export function Forecast() {
  const [params] = useSearchParams();
  const { id } = useParams();
  return <ForecastPage key={id ?? params.toString()} id={id} params={params} />;
}

export function SavedForecastsPage() {
  const [params] = useSearchParams();
  const active = useActiveDataset();
  const dataset = params.get("dataset") ?? active.dataset;
  const navigate = useNavigate();
  return <Page title="Kayıtlı tahminler">
    <Lookup label="Kayıtlı tahmin kimliği" action={(key) => navigate("/forecast/" + encodeURIComponent(key))} />
    <ForecastHistory key={dataset} initialDataset={dataset} />
  </Page>;
}

function ForecastPage({ id, params }: { id?: string; params: URLSearchParams }) {
  const active = useActiveDataset();
  const navigate = useNavigate();
  const action = useAction<Run>();
  const query = useQuery<ForecastRun>(id ? "/forecast-runs/" + encodeURIComponent(id) : null, waiting);
  const [model, setModel] = useState(params.get("model") ?? "");
  const [year, setYear] = useState<string | null>(null);
  const validModelId = /^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(model.trim());
  const modelQuery = useQuery<{ fit_end: string }>(!id && validModelId
    ? `/models/${encodeURIComponent(model.trim())}/evaluation` : null);
  const fitEnd = modelQuery?.data?.fit_end;
  const firstYear = fitEnd ?
    Number(fitEnd.slice(0, 4)) + (fitEnd.slice(5, 7) === "12" ? 1 : 0) : null;
  function changeModel(value: string) {
    setModel(value);
    setYear(null);
  }
  async function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const series = seriesPayload(fields);
    const created = await action.execute(() => post<Run>("/forecast-runs", {
      ...series,
      model_id: String(fields.get("model")).trim(),
      fiscal_start: `${String(fields.get("fiscal")).padStart(4, "0")}-12-01`,
    }));
    if (created) {
      active.selectDataset(series.dataset_id);
      navigate("/forecast/" + created.id);
    }
  }
  return <Page title={id ? "Mali yıl tahmini" : "Tahmin Gezgini"}>
    {!id && <>
      <form className="panel form" onSubmit={start}>
        <SeriesFields initialDataset={params.get("dataset") ?? active.dataset} initialScope={params.get("scope")} initialEntity={params.get("entity")} onSeriesChange={() => changeModel("")} />
        <TargetField revenueOnly />
        <label>Model kimliği <input name="model" value={model} onChange={(event) => changeModel(event.target.value)} required /></label>
        <label>Mali yıl başlangıcı (1 Aralık)
          <input name="fiscal" type="number" min={firstYear ?? 1} max={9998}
            value={year ?? firstYear ?? ""} onChange={(event) => setYear(event.target.value)} required />
        </label>
        {validModelId && !modelQuery && <Notice kind="loading">Modelin eğitim dönemi alınıyor…</Notice>}
        <button disabled={action.busy}>{action.busy ? "Başlatılıyor…" : "Tahmin oluştur"}</button>
        <ActionError error={action.error} />
      </form>
      <Link to="/saved-forecasts">Kayıtlı tahminleri aç</Link>
    </>}
    {id && <QueryNotice query={query} loading="Tahmin durumu alınıyor…" />}
    {query?.data && <ForecastResult result={query.data} />}
  </Page>;
}

function ForecastResult({ result }: { result: ForecastRun }) {
  return <div className="panel">
    <dl className="summary">
      <div><dt>Dataset</dt><dd>{result.dataset_id}</dd></div>
      <div><dt>Model</dt><dd>{result.model_id}</dd></div>
      <div><dt>Tahmin</dt><dd>{result.id}</dd></div>
      <div><dt>Kapsam</dt><dd>{scopeLabels[result.scope]}{result.entity_id && " · " + result.entity_id}</dd></div>
    </dl>
    <Status run={result} />
    {result.status === "Completed" && <p>
      <Link to={"/evaluation?model=" + encodeURIComponent(result.model_id)}>Model değerlendirmesini aç</Link>
    </p>}
    <Link to={"/saved-forecasts?" + new URLSearchParams({ dataset: result.dataset_id })}>
      Bu veri kümesinin kayıtlı tahminleri
    </Link>
    <p>Kapsamlar bağımsız tahminlerdir. Toplam ciro için şirket tahminini kullanın.</p>
    {result.points?.length ? <ForecastComparison result={result} points={result.points} /> : null}
  </div>;
}

function ForecastComparison({ result, points }: { result: ForecastRun; points: NonNullable<ForecastRun["points"]> }) {
  const fiscalYear = Number(result.fiscal_start.slice(0, 4));
  const start = fiscalYear > 1 ? `${String(fiscalYear - 1).padStart(4, "0")}-12-01` : result.fiscal_start;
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
  const max = Math.max(1, ...rows.flatMap(({ actual, forecast }) => [Number(actual), Number(forecast)]));
  const x = (index: number) => 35 + 690 * index / Math.max(1, rows.length - 1);
  const y = (value: string) => 205 - 175 * Number(value) / max;
  function line(field: "actual" | "forecast") {
    return rows.map((row, index) => {
      const value = row[field];
      return value === null ? "" : `${rows[index - 1]?.[field] != null ? "L" : "M"} ${x(index)} ${y(value)}`;
    }).join(" ");
  }
  const forecastStart = x(months.indexOf(result.fiscal_start));
  return <>
    <QueryNotice query={history} loading="Gerçekleşen satışlar yükleniyor…" />
    <figure className="forecast-comparison">
      <figcaption>Aylık ciro (GBP) · Tahmin başlangıcı {result.fiscal_start.slice(0, 7)}</figcaption>
      <ul className="chart-legend">
        <li className="legend-actual">Gerçekleşen</li>
        <li className="legend-forecast">Tahmin</li>
        {rows.some((row) => row.partial) && <li>◇ Kısmi ay</li>}
      </ul>
      <svg viewBox="0 0 760 235" aria-hidden="true">
        <line x1="35" x2="725" y1="205" y2="205" className="chart-axis" />
        <line x1={forecastStart} x2={forecastStart} y1="19" y2="205" className="chart-start" />
        <path d={line("actual")} className="chart-actual" />
        <path d={line("forecast")} className="chart-forecast" />
        {rows.map(({ month, actual, partial }, index) => <g key={month}>
          {actual !== null && (partial
            ? <rect x={x(index) - 4} y={y(actual) - 4} width="8" height="8"
              transform={`rotate(45 ${x(index)} ${y(actual)})`} className="chart-partial" />
            : <circle cx={x(index)} cy={y(actual)} r="2.5" className="chart-point" />)}
          {index % 6 === 0 && <text x={x(index)} y="226" textAnchor="middle">{month.slice(0, 7)}</text>}
        </g>)}
      </svg>
    </figure>
    <p><strong>12 aylık tahmin toplamı</strong> {money.format(forecastTotal)}</p>
    {history?.data && <p>
      <strong>Önceki mali yıla göre tahmini büyüme</strong>{" "}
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
