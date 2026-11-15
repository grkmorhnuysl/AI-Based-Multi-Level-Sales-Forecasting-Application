import { useState, type FormEvent, type ReactNode } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { ApiError, errorMessage, post, request, useQuery, waiting, type Run } from "../api";

import { ForecastHistory, SeriesFields, scopeLabels, seriesPayload, type Scope } from "./SeriesFields";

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

function ErrorNotice({ message }: { message?: string }) {
  return message ? <p className="notice" role="alert">{message}</p> : null;
}

function Status({ run }: { run: Run }) {
  return <>
    <p aria-live="polite"><strong>Durum</strong> {statusLabels[run.status]}</p>
    <ErrorNotice message={run.reason ?? undefined} />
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
      <Link to="/forecast">Kayıtlı tahmini aç</Link>
    </div>
  </Page>;
}

export function Upload() {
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
    if (imported) setResult(imported);
  }
  const details = action.error instanceof ApiError ? action.error.details : undefined;
  return <Page title="Veri yükleme">
    <form className="panel form" onSubmit={handleSubmit}>
      <label>Canonical satış CSV <input name="file" type="file" accept=".csv,text/csv" required /></label>
      <label>Metadata JSON <input name="metadata" type="file" accept=".json,application/json" required /></label>
      <button disabled={action.busy}>{action.busy ? "Yükleniyor…" : "Veriyi içe aktar"}</button>
      <ErrorNotice message={action.error?.message} />
      {!!details?.issues?.length && <ul>
        {details.issues.map((item, index) => <li key={index}>Satır {item.row}, {item.field} · {item.reason}</li>)}
      </ul>}
      {details?.dataset_id && <Link to={historyUrl(details.dataset_id)}>Mevcut veriyi aç</Link>}
    </form>
    {result && <div className="panel" aria-live="polite">
      <p>{counts.format(result.committed_count)} satış kaydedildi.</p>
      <Link className="button" to={historyUrl(result.dataset_id)}>Satış geçmişini aç</Link>
    </div>}
  </Page>;
}

function historyUrl(id: string) {
  return "/history?dataset=" + encodeURIComponent(id);
}

function nextMonth(date: string): string {
  const [year, month] = date.split("-").map(Number);
  return month === 12 ? `${year + 1}-01-01` : `${year}-${String(month + 1).padStart(2, "0")}-01`;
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
  const id = params.get("dataset");
  const dataset = useQuery<Dataset>(id ? "/datasets/" + encodeURIComponent(id) : null);
  const details = dataset?.data;
  const history = useQuery<{ points: HistoryPoint[] }>(details?.first_sale
    ? `/datasets/${details.id}/sales?start=${details.first_sale.slice(0, 7)}-01&end=${nextMonth(details.last_sale)}`
    : null);
  return <Page title="Satış geçmişi">
    <Lookup label="Dataset kimliği" action={(key) => setParams({ dataset: key })} />
    <ErrorNotice message={dataset?.error || history?.error} />
    {id && !dataset && <p role="status">Veri yükleniyor…</p>}
    {details && <div className="panel">
      <dl className="summary">
        <div><dt>Dataset</dt><dd>{details.id}</dd></div>
        <div><dt>Satış satırı</dt><dd>{counts.format(details.sale_count)}</dd></div>
        <div><dt>Tam ay</dt><dd>{details.coverage.complete_months.length}</dd></div>
      </dl>
      <Link className="button" to={"/training?dataset=" + details.id}>Model eğitimine geç</Link>
    </div>}
    {history?.data && <div className="panel">
      <table>
        <caption>Aylık şirket cirosu</caption>
        <thead><tr><th>Ay</th><th>Kapsam</th><th>Ciro</th></tr></thead>
        <tbody>{history.data.points.map((point) => <tr key={point.month}>
          <td>{point.month.slice(0, 7)}</td><td>{coverageLabels[point.coverage]}</td>
          <td>{point.actual === null ? "—" : money.format(Number(point.actual))}</td>
        </tr>)}</tbody>
      </table>
    </div>}
  </Page>;
}

export function Training() {
  const [params] = useSearchParams();
  const dataset = params.get("dataset");
  const { id } = useParams();
  const navigate = useNavigate();
  const action = useAction<Run>();
  const query = useQuery<TrainingRun>(id ? "/training-runs/" + encodeURIComponent(id) : null, waiting);
  const run = query?.data;
  async function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const created = await action.execute(() => post<Run>("/training-runs", {
      ...seriesPayload(fields), experiment_version: "1",
    }));
    if (created) navigate("/training/" + created.id);
  }
  return <Page title="Model eğitimi">
    {!id && <form className="panel form" onSubmit={start}>
      <SeriesFields initialDataset={dataset} />
      <button disabled={action.busy}>{action.busy ? "Başlatılıyor…" : "Baseline eğitimi başlat"}</button>
      <ErrorNotice message={action.error?.message} />
    </form>}
    {id && !query && <p role="status">Eğitim durumu alınıyor…</p>}
    <ErrorNotice message={query?.error} />
    {run && <div className="panel">
      <p className="identifier">Eğitim {run.id}</p>
      <Status run={run} />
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
  const navigate = useNavigate();
  const action = useAction<Run>();
  const query = useQuery<ForecastRun>(id ? "/forecast-runs/" + encodeURIComponent(id) : null, waiting);
  async function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const created = await action.execute(() => post<Run>("/forecast-runs", {
      ...seriesPayload(fields),
      model_id: String(fields.get("model")).trim(), fiscal_start: String(fields.get("fiscal")),
    }));
    if (created) navigate("/forecast/" + created.id);
  }
  return <Page title="Mali yıl tahmini">
    {!id && <>
      <form className="panel form" onSubmit={start}>
        <SeriesFields initialDataset={params.get("dataset")} initialScope={params.get("scope")} initialEntity={params.get("entity")} />
        <label>Model kimliği <input name="model" defaultValue={params.get("model") ?? ""} required /></label>
        <label>Mali yıl başlangıcı (1 Aralık) <input name="fiscal" type="date" defaultValue="2011-12-01" required /></label>
        <button disabled={action.busy}>{action.busy ? "Başlatılıyor…" : "Tahmin oluştur"}</button>
        <ErrorNotice message={action.error?.message} />
      </form>
      <Lookup label="Kayıtlı tahmin kimliği" action={(key) => navigate("/forecast/" + encodeURIComponent(key))} />
      <ForecastHistory />
    </>}
    {id && !query && <p role="status">Tahmin durumu alınıyor…</p>}
    <ErrorNotice message={query?.error} />
    {query?.data && <ForecastResult result={query.data} />}
  </Page>;
}

function ForecastResult({ result }: { result: ForecastRun }) {
  const max = Math.max(1, ...(result.points ?? []).map((item) => Number(item.value)));
  return <div className="panel">
    <dl className="summary">
      <div><dt>Dataset</dt><dd>{result.dataset_id}</dd></div>
      <div><dt>Model</dt><dd>{result.model_id}</dd></div>
      <div><dt>Tahmin</dt><dd>{result.id}</dd></div>
      <div><dt>Kapsam</dt><dd>{scopeLabels[result.scope]}{result.entity_id && " · " + result.entity_id}</dd></div>
    </dl>
    <Status run={result} />
    <p>Kapsamlar bağımsız tahminlerdir. Toplam ciro için şirket tahminini kullanın.</p>
    {result.points && <>
      <div className="forecast-chart" aria-hidden="true">
        {result.points.map((point) => <div className="forecast-column" key={point.target_month}>
          <div className="forecast-bar" style={{ height: `${100 * Number(point.value) / max}%` }} />
          <span>{point.target_month.slice(5, 7)}</span>
        </div>)}
      </div>
      <table>
        <caption>12 aylık {scopeLabels[result.scope].toLocaleLowerCase("tr-TR")} ciro tahmini</caption>
        <thead><tr><th>Ay</th><th>Tahmini ciro</th></tr></thead>
        <tbody>{result.points.map((point) => <tr key={point.target_month}>
          <td>{point.target_month.slice(0, 7)}</td><td>{money.format(Number(point.value))}</td>
        </tr>)}</tbody>
      </table>
    </>}
  </div>;
}
