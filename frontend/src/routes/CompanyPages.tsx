import { GuideHint } from "./GuideHint";
import { useState, type FormEvent, type ReactNode } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { ApiError, errorMessage, post, request, useQuery, waiting, type Run } from "../api";
import { Notice, QueryNotice } from "./Notice";
import { useActiveDataset } from "./ActiveDataset";
import { DatasetQuality } from "../DatasetQuality";
import { AutoPlan, Monitor, usePlan, trainingOptions } from "./AutoML";

import { ForecastHistory, SeriesCoverageSummary, SeriesFields, TargetField, scopeLabels, seriesPayload, type Scope } from "./SeriesFields";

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
  progress?: { completed: number; total: number };
  forecast_id?: string;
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

const money = new Intl.NumberFormat("tr-TR", {
  style: "currency", currency: "GBP", maximumFractionDigits: 4,
});
const counts = new Intl.NumberFormat("tr-TR");
const statusLabels = { Pending: "Bekliyor", Processing: "İşleniyor", Completed: "Tamamlandı", Failed: "Başarısız" };
const coverageLabels = { complete: "Tam", partial: "Kısmi", unknown: "Bilinmiyor" };

function Page({ title, children }: { title: string; children: ReactNode }) {
  return <section className="workspace"><h1>{title}</h1>{children}</section>;
}

function MoreOptions({ title, children }: { title: string; children: ReactNode }) {
  return <details className="more-options">
    <summary>{title}</summary>
    <div className="form">{children}</div>
  </details>;
}

function ChooseData({ children }: { children: ReactNode }) {
  return <div className="panel guide-panel">
    <p>{children}</p>
    <Link className="button" to="/">Veri seç</Link>
  </div>;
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

const readyDatasets = [
  { id: "company-demo", name: "Şirket demosu", description: "Uygulamayı öğrenmek için küçük bir örnek satış dosyası.", action: "Demoyla başla" },
  { id: "automl-demo", name: "AutoML demosu", description: "96 aylık sentetik satışlarla farklı modelleri karşılaştır. C ürünü üç ayda bir satılıyor.", action: "Uzun demoyu aç" },
  { id: "online-retail-ii", name: "Online Retail II", description: "Gerçek mağaza satışlarını incele. İlk açılış biraz sürebilir.", action: "Gerçek satışları aç" },
] as const;

export function ReadyDatasets({ onOpen }: { onOpen?: (datasetId: string) => void }) {
  const query = useQuery<{ items: string[] }>("/datasets/ready");
  const action = useAction<{ dataset_id: string }>();
  const [opening, setOpening] = useState<string | null>(null);
  const { selectDataset } = useActiveDataset();
  const navigate = useNavigate();
  const available = readyDatasets.filter((item) => query?.data?.items.includes(item.id));

  async function openDataset({ id, name }: (typeof readyDatasets)[number]) {
    setOpening(id);
    const selected = await action.execute(() => request("/datasets/ready/" + id, { method: "POST" }));
    if (selected) {
      selectDataset(selected.dataset_id, name);
      if (onOpen) onOpen(selected.dataset_id);
      else navigate(historyUrl(selected.dataset_id));
    }
  }

  return <section aria-label="Hazır veri setleri">
    <QueryNotice query={query} loading="Hazır veri setleri yükleniyor…" />
    {query?.data && !available.length && <p>Hazır veri seti bulunamadı.</p>}
    {available.length > 0 && <div className="ready-datasets">
      {available.map((item) => <article className="panel ready-dataset" key={item.id} data-ready={item.id}>
        <h2>{item.name}</h2>
        <p>{item.description}</p>
        {item.id === "automl-demo" ? <GuideHint title="Çok dönemli doğrulama">
          Otomatik eğitim beş ayrı yılda modelleri karşılaştırır. Son yılı yalnız seçimden sonra kontrol eder. Bu örnek yöntemi gösterir.
        </GuideHint> : <GuideHint title={item.id === "company-demo" ? "1 · Hızlı gösterim" : "Gerçek veri"}>
          {item.id === "company-demo" ? "Akışı denemek için bu örnekle başla. Buradaki sonuçları model başarısı olarak sunma." : "Mağazanın gerçek kayıtlarında ürün ve müşteri bazına inebilirsin. Tutarlar sterlin cinsinden."}
        </GuideHint>}
        <button className={item.id === "company-demo" ? undefined : "secondary-button"} type="button"
          disabled={action.busy} onClick={() => void openDataset(item)}>
          {action.busy && opening === item.id ? "Açılıyor…" : item.action}
        </button>
      </article>)}
    </div>}
    {action.busy && <Notice kind="loading">Veri seti hazırlanıyor…</Notice>}
    <ActionError error={action.error} />
  </section>;
}

export function Overview() {
  return <Page title="Hangi satış verisiyle başlayalım?">
    <p className="page-intro">Bir veri seti seç. Geçmiş satışları gördükten sonra gelecek 12 ay için tahmin oluşturabilirsin.</p>
    <ReadyDatasets />
    <div className="page-links actions">
      <Link to="/upload">Kendi satış dosyamı yükle</Link>
      <Link to="/saved-forecasts">Kayıtlı tahminlere bak</Link>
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
      selectDataset(imported.dataset_id, "Yüklediğin satış verisi");
      setResult(imported);
    }
  }
  const details = action.error instanceof ApiError ? action.error.details : undefined;
  const validationFailed = action.error instanceof ApiError && action.error.code === "ValidationFailure";
  return <Page title="Veri yükleme">
    <p className="page-intro">Satışları içeren CSV dosyasını ve aynı veriye ait JSON bilgi dosyasını seç.</p>
    <form className="panel form" onSubmit={handleSubmit}>
      <GuideHint title="Dosya eşleşmesi">CSV satış satırlarını, JSON ise bu dosyanın tanımını ve kontrol bilgisini taşır. İki dosya aynı aktarıma ait olmalı.</GuideHint>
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
    <Link to="/">Hazır bir veri setiyle başla</Link>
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
    {!id && <ChooseData>Aylık satışları görmek için önce bir veri seti seç.</ChooseData>}
    {id && <QueryNotice query={dataset} loading="Veri yükleniyor…" />}
    {details && <div className="panel guide-panel">
      <h2>{active.datasetLabel ?? "Satış kayıtları"}</h2>
      <dl className="summary">
        <div><dt>Satış kaydı</dt><dd>{counts.format(details.sale_count)}</dd></div>
        <div><dt>Verisi eksiksiz ay</dt><dd>{details.coverage.complete_months.length}</dd></div>
      </dl>
      <DatasetQuality datasetId={details.id} />
      <GuideHint title="Veri kapsamı">
        Bu veri setinde {counts.format(details.sale_count)} satış satırı var. Analizde {details.coverage.complete_months.length} tam ayı kısmi aylardan ayrı tutuyoruz.
      </GuideHint>
      <div className="actions">
        <Link className="button" to={"/forecast-guide?" + new URLSearchParams({ dataset: details.id })}>Uygun tahmin yöntemini seç</Link>
        <Link to={"/training?" + new URLSearchParams({ dataset: details.id, mode: "auto" })}>AutoML ile karşılaştır</Link>
        <Link to="/">Başka veri seç</Link>
      </div>
    </div>}
    {details?.first_sale && <HistorySeries key={details.id} dataset={details} />}
    <MoreOptions title="Veri kimliğiyle aç">
      <Lookup label="Veri seti kimliği" action={(key) => setParams({ dataset: key })} />
    </MoreOptions>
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
    <MoreOptions title="Satışları filtrele">
    <form className="form" onSubmit={(event) => {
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
      <GuideHint title="Karşılaştırma">Aynı tarih aralığında ciroyu ve adedi ayrı incele. Cirodaki artış fiyat değişiminden de kaynaklanabilir.</GuideHint>
      <label>Başlangıç ayı <input name="start" type="month" defaultValue={filters.start} required /></label>
      <label>Bitiş ayı <input name="end" type="month" defaultValue={filters.end} required /></label>
      <button>Satış geçmişini filtrele</button>
    </form>
    </MoreOptions>
    <QueryNotice query={history} loading="Satış geçmişi yükleniyor…" />
    {history?.data?.points.length === 0 && <Notice kind="empty">Bu filtreye uyan satış geçmişi bulunamadı.</Notice>}
    {!!history?.data?.points.length && <div className="panel table-scroll" role="region" aria-label="Satış geçmişi sonuçları" tabIndex={0}>
      <GuideHint title="Tabloyu okuma">Tam aylar karşılaştırılabilir. Kısmi ayın toplamı henüz eksik olabilir. Çizgi, satış tutarının bilinmediğini gösterir.</GuideHint>
      <table>
        <caption>Aylık {scopeLabels[filters.scope].toLocaleLowerCase("tr-TR")} {quantity ? "satış miktarı" : "cirosu"}{filters.entity && " · " + filters.entity}</caption>
      <thead><tr><th>Ay</th><th>Veri durumu</th><th>{targetLabel}</th></tr></thead>
        <tbody>{history.data.points.map((point) => <tr key={point.month}>
          <td>{point.month.slice(0, 7)}</td><td>{coverageLabels[point.coverage]}</td>
          <td>{point.actual === null ? "—" : (quantity ? counts : money).format(Number(point.actual))}</td>
        </tr>)}</tbody>
      </table>
    </div>}
  </>;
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
    <GuideHint title="Zaman sırası">Geçmişte eğit, sonraki dönemde yöntem seç, en son test et. Demo için yeniden eğitim, yöntem seçildikten sonra eldeki geçmişi kullanır.</GuideHint>
    <label>Eğitim yöntemi
      <select name="method">
        <option value="">Otomatik baseline seçimi ({experiment.company_models.join(", ")})</option>
        <option value="adaptive_median">Seriye göre mevsimsel tahmin veya medyan · Online Retail II ürün ve müşteri</option>
        <option value="median_12">Deneysel 12 aylık medyan · Online Retail II ürün ve müşteri</option>
        <option disabled>SARIMA · {experiment.sarima.required_complete_training_months} tam eğitim ayı gerekir</option>
        <option disabled>XGBoost · F09 doğrulamasında baseline korundu</option>
      </select>
    </label>
    <p>Medyan yöntemi altı aylık tarihsel testte değerlendirildi. 12 aylık hata oranı henüz ölçülmedi.</p>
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
  const [editedDataset, setEditedDataset] = useState<{ original: string | null; value: string }>();
  const configDataset = editedDataset?.original === dataset ? editedDataset.value : dataset;
  const validConfig = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(configDataset ?? "");
  const [mode, setMode] = useState(params.get("mode") === "auto" ? "auto" : "");
  const [series, setSeries] = useState(() => {
    const scope = params.get("scope");
    return scope && scope !== "company" && Object.hasOwn(scopeLabels, scope)
      ? { scope, entity: params.get("entity") ?? "" } : { scope: "company", entity: "" };
  });
  const onSeriesChange = (scope: Scope, entity: string) => setSeries({ scope, entity });
  const plan = usePlan(!id && validConfig ? configDataset : null, series.scope, series.entity, mode);
  const experimentQuery = useQuery<TrainingExperiment>(id || !validConfig || !!mode
    ? null : `/experiments/1?dataset_id=${encodeURIComponent(configDataset!)}`);
  const experiment = experimentQuery?.data;
  const query = useQuery<TrainingRun>(id ? "/training-runs/" + encodeURIComponent(id) : null, waiting);
  const run = query?.data;
  const ready = mode ? plan?.data?.registry.some(item => item.enabled) : !!experiment;
  async function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!ready) return;
    const fields = new FormData(event.currentTarget);
    const series = seriesPayload(fields);
    const method = fields.get("method");
    const created = await action.execute(() => post<Run>("/training-runs", {
      ...series, experiment_version: experiment?.version ?? "1",
      ...trainingOptions(mode, fields),
      ...((method === "median_12" || method === "adaptive_median") ? { method } : {}),
    }));
    if (created) {
      active.selectDataset(series.dataset_id);
      navigate("/training/" + created.id);
    }
  }
  const form = <form className="panel form" onSubmit={start}>
      <label>Eğitim modu
        <select name="mode" value={mode} onChange={e => setMode(e.target.value)}>
          <option value="">Klasik eğitim · mevcut deney planı</option>
          <option value="quick">Hızlı eğitim · düşük maliyet</option>
          <option value="auto">Otomatik eğitim · önerilen</option>
          <option value="full">Kapsamlı eğitim · daha uzun sürer</option>
          <option value="manual">Manuel eğitim · deneysel</option>
        </select>
      </label>
      {!mode && <QueryNotice query={experimentQuery} loading="Tahmin ayarları yükleniyor…" />}
      {!dataset && <SeriesFields initialDataset={dataset} onSeriesChange={onSeriesChange}
        onDatasetChange={(value) => setEditedDataset({ original: dataset, value })} />}
      {mode && <>
        <strong>{scopeLabels[series.scope as Scope]} {series.entity}</strong>
        <AutoPlan key={mode + plan?.path} mode={mode} query={plan} />
      </>}
      <GuideHint title="Bir sonraki adım">Şirket cirosuyla devam edebilir veya aşağıdaki ayarlardan tek bir ürün, müşteri ya da ülke seçebilirsin. Bu işlem önce modeli hazırlar.</GuideHint>
      <button disabled={action.busy || !ready}>{action.busy ? "Başlatılıyor…" : "Tahmini hazırla"}</button>
      <ActionError error={action.error} />
      <MoreOptions title="Kapsam ve model ayarları">
        {dataset && <SeriesFields key={dataset} initialDataset={dataset} initialScope={series.scope} initialEntity={series.entity} onSeriesChange={onSeriesChange}
          onDatasetChange={(value) => setEditedDataset({ original: dataset, value })} />}
        {experiment && <TrainingPlan experiment={experiment} />}
      </MoreOptions>
    </form>;
  return <Page title="Tahmin hazırlığı">
    {!id && (dataset ? form : <>
      <ChooseData>Tahminin dayanacağı satış verisini seç. Hazır bir veri setiyle hemen başlayabilirsin.</ChooseData>
      <MoreOptions title="Veri kimliğiyle devam et">{form}</MoreOptions>
    </>)}
    {id && <QueryNotice query={query} loading="Tahmin hazırlığının durumu alınıyor…" />}
    {run && <div className="panel guide-panel">
      <Status run={run} />
      {run.progress && run.progress.total > 0 && <p role="status">
        Tamamlanan adaylar · {run.progress.completed} / {run.progress.total}{" "}
        <progress aria-label="Değerlendirilen adaylar" value={run.progress.completed} max={run.progress.total} />
      </p>}
      <GuideHint title="Eğitim durumu">İşlem tamamlanınca değerlendirmeyi incele veya başlangıç yılını seç. Aynı modeli tekrar eğitmen gerekmez.</GuideHint>
      {waiting(run) && <p>Geçmiş satışlar işleniyor. Bu sayfa otomatik güncellenir.</p>}
      {run.status === "Failed" && <Link to={"/training?" + new URLSearchParams({ dataset: run.dataset_id })}>Ayarları kontrol et ve tekrar dene</Link>}
      {run.status === "Completed" && run.model_ids[0] && <>
        <p>{run.forecast_id ? "Model hazır. Son eğitim ayını izleyen 12 aylık tahmin kuyruğa alındı." : "Tahmin modeli hazır. Şimdi başlangıç yılını seçebilirsin."}</p>
        <div className="actions">
          {run.forecast_id ? <Link className="button" to={"/forecast/" + run.forecast_id}>12 aylık tahmini aç</Link> :
          <Link className="button" to={"/forecast?" + new URLSearchParams({
            dataset: run.dataset_id, model: run.model_ids[0], scope: run.scope, entity: run.entity_id ?? "",
          })}>Tahmin dönemini seç</Link>}
          <Link to={"/evaluation?model=" + encodeURIComponent(run.model_ids[0])}>Model değerlendirmesini aç</Link>
        </div>
      </>}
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
    <ForecastHistory key={dataset} initialDataset={dataset} />
    <MoreOptions title="Tahmin kimliğiyle aç">
      <Lookup label="Kayıtlı tahmin kimliği" action={(key) => navigate("/forecast/" + encodeURIComponent(key))} />
    </MoreOptions>
  </Page>;
}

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

function ForecastResult({ result }: { result: ForecastRun }) {
  const algorithm = result.provenance?.algorithm;
  const method = algorithm && Object.hasOwn(forecastMethods, algorithm) ? forecastMethods[algorithm] : null;
  return <div className="panel">
    <Status run={result} />
    <p><strong>Kapsam</strong> {scopeLabels[result.scope]}{result.entity_id && " · " + result.entity_id}</p>
    {waiting(result) && <p>12 aylık tahmin hesaplanıyor. Sonuç hazır olduğunda burada görünecek.</p>}
    {method && <div className="forecast-method">
      <p><strong>Tahmin yöntemi</strong> {method.name}</p>
      <p>{method.explanation}</p>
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
      <Link to={"/forecast-guide?" + new URLSearchParams({ dataset: result.dataset_id })}>Başka tahmin yöntemi seç</Link>
    </div>
    <GuideHint title="Hata oranı nerede?">Büyüme önceki yıla göre değişimdir. Modelin geçmiş hataları için tahmin ayrıntılarından değerlendirmeyi aç.</GuideHint>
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
    <p className="forecast-total"><strong>12 aylık tahmin toplamı</strong> <span>{money.format(forecastTotal)}</span></p>
    <QueryNotice query={history} loading="Gerçekleşen satışlar yükleniyor…" />
    <GuideHint title="Grafiğin başlangıç çizgisi">Dikey çizgi {result.fiscal_start.slice(0, 7)} dönemini gösteriyor. Tahmin ve gerçekleşen aynı ayda mevcutsa aralarındaki mesafeyi karşılaştır. Baklava işareti kısmi aydır.</GuideHint>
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
