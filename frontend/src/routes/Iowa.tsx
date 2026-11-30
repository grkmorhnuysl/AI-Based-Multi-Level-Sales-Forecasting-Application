import { useState } from "react";
import { NavLink } from "react-router";
import { ApiError, errorMessage, post, request, useQuery, waiting, type Run } from "../api";

type Scope = "company" | "region" | "product" | "customer";
type Dataset = {
  id: string; name: string; last_month: string; sha256: string;
  statistics: { accepted_rows: number; exact_duplicates: number; nonpositive_rows: number };
};
type List<T> = { items: T[] };
type Point = { month: string; revenue: number; intervals?: Record<string, [number, number]> };
type Saved = { id: string; scope: Scope; entity: string; origin: string; model_id: string; horizon: number };
type Forecast = Saved & { points: Point[]; version: string; currency: "USD" };
type ScenarioResult = { id: string; points: Point[]; assumptions: { kind: string; regional_share: number } };
type Model = Run & {
  provenance?: {
    version: string; method: string; fallback?: string; fit_start: string; fit_end: string;
    training_revenue_coverage: number; interval_status: string;
    metrics?: { mae: number; rmse: number; wape: number | null; bias: number | null; origins: string[] };
  };
};

const scopeNames: Record<Scope, string> = {
  company: "Şirket", region: "İlçe (FIPS)", product: "Ürün (SKU)", customer: "Müşteri mağazası",
};
const scenarios: Record<string, string> = {
  normal: "Normal", favorable_economy: "Olumlu ekonomi", economic_crisis: "Ekonomik kriz",
  geopolitical_disruption: "Jeopolitik aksaklık", regional_disaster: "Bölgesel afet", custom: "Özel",
};
const usd = new Intl.NumberFormat("tr-TR", { style: "currency", currency: "USD" });
const decimal = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 2 });
const percent = (value: number | null) => value == null ? "—" : `%${decimal.format(value)}`;

function monthAfter(value: string) {
  const [year, month] = value.split("-").map(Number);
  return `${month === 12 ? year + 1 : year}-${String(month === 12 ? 1 : month + 1).padStart(2, "0")}`;
}

export function IowaNavigation() {
  const profiles = useQuery<List<{ id: string }>>("/dataset-profiles");
  return profiles?.data?.items.some((item) => item.id === "iowa-class-e")
    ? <NavLink to="/iowa" end>Iowa</NavLink>
    : null;
}

function Timeline({ actual, forecast, scenario }: { actual: Point[]; forecast: Point[]; scenario: Point[] }) {
  const observed = actual.slice(-24);
  const dates = [...new Set([...observed, ...forecast, ...scenario].map((row) => row.month))].sort();
  if (!dates.length) return null;
  const ceiling = Math.max(1, ...[...observed, ...forecast, ...scenario].map((row) =>
    Math.max(row.revenue, row.intervals?.["0.95"]?.[1] ?? 0)));
  const x = (month: string) => 110 + 598 * dates.indexOf(month) / Math.max(1, dates.length - 1);
  const y = (value: number) => 183 - 154 * value / ceiling;
  const line = (rows: Point[]) => rows.map((row) => `${x(row.month)},${y(row.revenue)}`).join(" ");
  const band = (key: string) => {
    const rows = forecast.filter((row) => row.intervals?.[key]);
    return [...rows.map((row) => `${x(row.month)},${y(row.intervals![key][1])}`),
      ...[...rows].reverse().map((row) => `${x(row.month)},${y(row.intervals![key][0])}`)].join(" ");
  };
  return <figure className="forecast-comparison">
    <figcaption>Gerçekleşen satış ve kaydedilmiş tahmin (USD)</figcaption>
    <ul className="chart-legend">
      <li className="legend-actual">Gerçekleşen</li><li className="legend-forecast">Nokta tahmini</li>
      {!!band("0.95") && <li>%95 ve %80 aralık</li>}{!!scenario.length && <li>Seçilen senaryo</li>}
    </ul>
    <svg viewBox="0 0 750 220" role="img" aria-label="Aylık USD satış grafiği">
      {[0, .5, 1].map((tick) => <g key={tick}>
        <text x="0" y={y(ceiling * tick) + 4}>{usd.format(ceiling * tick)}</text>
        <line className="chart-axis" x1="110" x2="708" y1={y(ceiling * tick)} y2={y(ceiling * tick)} opacity=".35" />
      </g>)}
      <polygon points={band("0.95")} fill="#e2eef9" />
      <polygon points={band("0.8")} fill="#bfd9ef" />
      <polyline points={line(observed)} className="chart-actual" />
      <polyline points={line(forecast)} className="chart-forecast" />
      <polyline points={line(scenario)} fill="none" stroke="#725098" strokeWidth="3" />
      {dates.map((month, index) => index % Math.max(1, Math.ceil(dates.length / 6)) === 0 &&
        <text key={month} x={x(month)} y="206" textAnchor="middle">{month.slice(0, 7)}</text>)}
    </svg>
  </figure>;
}

function exportForecast(forecast: Forecast) {
  const fields = ["month", "currency", "prediction", "lower_80", "upper_80", "lower_95", "upper_95"];
  const values = forecast.points.map(({ month, revenue, intervals }) =>
    [month, forecast.currency, revenue, ...(intervals?.["0.8"] ?? ["", ""]), ...(intervals?.["0.95"] ?? ["", ""])].join(","));
  const url = URL.createObjectURL(new Blob([[fields.join(","), ...values].join("\r\n")], { type: "text/csv" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = `iowa-${forecast.id}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function Iowa() {
  const [revision, setRevision] = useState(0);
  const [dataset, selectDataset] = useState("");
  const [scope, selectScope] = useState<Scope>("company");
  const [entity, selectEntity] = useState("");
  const [search, setSearch] = useState("");
  const [origin, setOrigin] = useState("");
  const [method, setMethod] = useState("seasonal_naive");
  const [horizon, setHorizon] = useState(12);
  const [job, setJob] = useState("");
  const [forecastId, selectForecast] = useState("");
  const [scenarioId, selectScenario] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const known = useQuery<List<Dataset>>(`/iowa/datasets?refresh=${revision}`);
  const about = known?.data?.items.find((row) => row.id === dataset);
  const model = useQuery<Model>(job ? `/iowa/training-runs/${job}` : null, waiting);
  const recorded = useQuery<List<Saved>>(dataset ? `/iowa/forecast-runs?dataset_id=${dataset}&refresh=${revision}` : null);
  const forecastQuery = useQuery<Forecast>(forecastId ? `/iowa/forecast-runs/${forecastId}` : null);
  const forecast = forecastQuery?.data;
  const geo = useQuery<List<string>>(dataset && scope !== "company"
    ? `/iowa/datasets/${dataset}/entities?${new URLSearchParams({ scope, q: search })}` : null);
  const historicalScope = forecast?.scope ?? scope;
  const historicalEntity = forecast?.entity ?? entity;
  const history = useQuery<List<Point>>(dataset && (historicalScope === "company" || historicalEntity)
    ? `/iowa/datasets/${dataset}/history?${new URLSearchParams({
      scope: historicalScope, ...(historicalEntity ? { entity: historicalEntity } : {}),
    })}` : null);
  const cases = useQuery<List<ScenarioResult>>(forecastId
    ? `/iowa/forecast-runs/${forecastId}/scenarios?refresh=${revision}` : null);
  const selectedScenario = cases?.data?.items.find((item) => item.id === scenarioId);
  const provenance = model?.data?.provenance;

  function reset() {
    selectEntity("");
    setSearch("");
    setJob("");
    selectForecast("");
    selectScenario("");
  }

  async function action(run: () => Promise<void>) {
    setError("");
    setBusy(true);
    try { await run(); }
    catch (failure) {
      const detail = failure instanceof ApiError ? failure.details : undefined;
      setError(errorMessage(failure) + (detail?.row ? ` · CSV üyesi ${detail.member ?? 1}, satır ${detail.row}` : ""));
    }
    finally { setBusy(false); }
  }

  return <section className="workspace">
    <h1>Iowa satış tahmini</h1>
    <p>Class E toptan satış · USD · Iowa ilçeleri ve lisanslı müşteri mağazaları</p>
    {(known?.error || error || model?.error || history?.error || geo?.error || forecastQuery?.error || cases?.error) &&
      <p role="alert" className="notice">{error || known?.error || model?.error || history?.error || geo?.error || forecastQuery?.error || cases?.error}</p>}
    {!known && <p role="status">Veri profili yükleniyor.</p>}
    {known?.data && <>
      <form className="panel form" onSubmit={(event) => {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        const file = form.get("file");
        if (!(file instanceof File) || file.size === 0) return;
        const args = new URLSearchParams({ name: String(form.get("name")), version: String(form.get("version")) });
        const hash = String(form.get("sha256")).trim();
        if (hash) args.set("sha256", hash);
        void action(async () => {
          const added = await request<Dataset>(`/iowa/datasets/import?${args}`, {
            method: "POST", body: file, headers: { "Content-Type": "application/octet-stream" },
          });
          reset();
          selectDataset(added.id);
          setOrigin(monthAfter(added.last_month));
          setRevision((value) => value + 1);
        });
      }}>
        <h2>Veri aktar</h2>
        <label>CSV veya ZIP<input name="file" type="file" accept=".csv,.zip" required /></label>
        <label>Veri kümesi adı<input name="name" required maxLength={120} /></label>
        <label>Kaynak sürümü<input name="version" required maxLength={120} /></label>
        <label>Beklenen SHA-256<input name="sha256" pattern="[0-9a-f]{64}" maxLength={64} /></label>
        <button disabled={busy}>Iowa verisini aktar</button>
      </form>
      <div className="panel form">
        <label>Iowa veri kümesi<select value={dataset} disabled={busy} onChange={(event) => {
          const chosen = known.data?.items.find((row) => row.id === event.target.value);
          reset(); selectDataset(event.target.value); setOrigin(chosen ? monthAfter(chosen.last_month) : "");
        }}>
          <option value="">Veri kümesi seçin</option>
          {known.data.items.map((row) => <option key={row.id} value={row.id}>{row.name}</option>)}
        </select></label>
        {!known.data.items.length && <p>Henüz Iowa veri kümesi yüklenmedi.</p>}
        {about && <p>{decimal.format(about.statistics.accepted_rows)} kabul · {decimal.format(about.statistics.exact_duplicates)} tekrar · {decimal.format(about.statistics.nonpositive_rows)} pozitif hedef dışında</p>}
      </div>
      {dataset && <form className="panel form" onSubmit={(event) => {
        event.preventDefault();
        void action(async () => {
          const result = await post<Model>("/iowa/training-runs", { dataset_id: dataset, scope, origin: origin + "-01", method });
          setJob(result.id);
        });
      }}>
        <h2>Model eğitimi</h2>
        <label>Kapsam<select value={scope} disabled={busy} onChange={(event) => {
          reset(); selectScope(event.target.value as Scope);
        }}>{Object.entries(scopeNames).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label>
        {scope !== "company" && <>
          <label>Seri ara<input value={search} onChange={(event) => setSearch(event.target.value)} /></label>
          <label>Seri kimliği<select value={entity} onChange={(event) => {
            selectForecast(""); selectScenario(""); selectEntity(event.target.value);
          }}>
            <option value="">Seri seçin</option>
            {geo?.data?.items.map((id) => <option key={id}>{id}</option>)}
          </select></label>
        </>}
        <label>Tahmin başlangıcı<input type="month" required value={origin} onChange={(event) => setOrigin(event.target.value)} /></label>
        <label>Model<select value={method} onChange={(event) => setMethod(event.target.value)}>
          <option value="seasonal_naive">Seasonal naive</option><option value="naive">Naive</option>
          <option value="phase5">Aşama 5 araştırma yöntemi</option>
        </select></label>
        <button disabled={busy || !!model?.data && waiting(model.data)}>Modeli eğit</button>
        {!!job && <p role="status">Eğitim durumu {model?.data?.status ?? "…"}{model?.data?.error_code && ` · ${model.data.error_code}`}</p>}
        {provenance && <>
          <p>{provenance.method} · {provenance.version} · eğitim {provenance.fit_start} – {provenance.fit_end}</p>
          {provenance.fallback && <p>Satışa dayalı yedek yöntem · {provenance.fallback}</p>}
          <p>Eğitim penceresinde ciro kapsaması {percent(provenance.training_revenue_coverage)}.</p>
          {provenance.metrics ? <dl className="summary">
            <div><dt>Geliştirme WAPE</dt><dd>{percent(provenance.metrics.wape)}</dd></div>
            <div><dt>MAE</dt><dd>{usd.format(provenance.metrics.mae)}</dd></div>
            <div><dt>RMSE</dt><dd>{usd.format(provenance.metrics.rmse)}</dd></div>
            <div><dt>Bias</dt><dd>{percent(provenance.metrics.bias)}</dd></div>
          </dl> : <p>Bu model için yeterli geliştirme değerlendirmesi yok.</p>}
          <label>Tahmin ayı<input type="number" min={1} max={12} value={horizon} onChange={(event) => setHorizon(Number(event.target.value))} /></label>
          <button type="button" disabled={busy || (scope !== "company" && !entity) || horizon < 1 || horizon > 12 || !Number.isInteger(horizon)} onClick={() => void action(async () => {
            const result = await post<Forecast>("/iowa/forecast-runs", { model_id: job, entity: entity || null, horizon });
            selectForecast(result.id); selectScenario(""); setRevision((value) => value + 1);
          })}>Tahmini oluştur</button>
        </>}
      </form>}
      {!!recorded?.data?.items.length && <div className="panel form">
        <label>Kayıtlı Iowa tahmini<select value={forecastId} onChange={(event) => {
          selectForecast(event.target.value); selectScenario("");
        }}>
          <option value="">Tahmin seçin</option>
          {recorded.data.items.map((item) => <option key={item.id} value={item.id}>
            {scopeNames[item.scope]} · {item.entity} · {item.origin} · {item.horizon} ay
          </option>)}
        </select></label>
      </div>}
      {!!dataset && <div className="panel">
        <h2>Satış ve tahmin</h2>
        {history?.data ? (!history.data.items.length && <p>Seçilen seri için gerçekleşen satış yok.</p>) : <p>Satış geçmişi için kapsam ve gerekiyorsa seri seçin.</p>}
        {forecast && <p>Sabit başlangıç {forecast.origin} · {scopeNames[forecast.scope]} · {forecast.entity} · {forecast.version}</p>}
        <Timeline actual={history?.data?.items ?? []} forecast={forecast?.points ?? []} scenario={selectedScenario?.points ?? []} />
        {forecast && <>
          <p>{forecast.points[0]?.intervals?.["0.8"] ? "Aralıklar geliştirme kalibrasyonuna dayalı belirsizlik tahminidir." : "Tahmin aralığı için yeterli geliştirme kalibrasyonu yok."}</p>
          <div className="table-scroll"><table>
            <caption>Aylık tahminler (USD)</caption>
            <thead><tr><th>Ay</th><th>Nokta</th><th>%80 aralık</th><th>%95 aralık</th>{selectedScenario && <th>Senaryo</th>}</tr></thead>
            <tbody>{forecast.points.map((point, index) => <tr key={point.month}>
              <td>{point.month.slice(0, 7)}</td><td>{usd.format(point.revenue)}</td>
              {["0.8", "0.95"].map((key) => <td key={key}>{point.intervals?.[key]?.map((n) => usd.format(n)).join(" – ") ?? "—"}</td>)}
              {selectedScenario && <td>{usd.format(selectedScenario.points[index].revenue)}</td>}
            </tr>)}</tbody>
          </table></div>
          <button onClick={() => exportForecast(forecast)}>Tahmini CSV indir</button>
        </>}
      </div>}
      {forecast && <form className="panel form" onSubmit={(event) => {
        event.preventDefault();
        const data = new FormData(event.currentTarget);
        const counties = String(data.get("counties")).trim();
        const demand = String(data.get("demand"));
        const price = String(data.get("price"));
        void action(async () => {
          const result = await post<ScenarioResult>(`/iowa/forecast-runs/${forecast.id}/scenarios`, {
            kind: data.get("kind"), ...(demand ? { quantity_change: Number(demand) / 100 } : {}),
            ...(price ? { price_change: Number(price) / 100 } : {}),
            ...(counties ? { county_fips: counties.split(",").map((code) => code.trim()) } : {}),
          });
          selectScenario(result.id); setRevision((value) => value + 1);
        });
      }}>
        <h2>Senaryolar</h2>
        <p>Koşullu varsayımlar. Senaryolara gerçekleşme olasılığı atanmaz.</p>
        <label>Senaryo türü<select name="kind">{Object.entries(scenarios).map(([key, label]) =>
          <option key={key} value={key}>{label}</option>)}</select></label>
        <label>Talep değişimi (%)<input name="demand" type="number" min={-100} max={100} step="0.1" /></label>
        <label>Fiyat değişimi (%)<input name="price" type="number" min={-100} max={100} step="0.1" /></label>
        <label>İlçe FIPS kodları (virgülle)<input name="counties" /></label>
        <button disabled={busy}>Senaryoyu hesapla ve kaydet</button>
        {!!cases?.data?.items.length && <label>Kayıtlı senaryo<select value={scenarioId} onChange={(event) => selectScenario(event.target.value)}>
          <option value="">Senaryo seçin</option>
          {cases.data.items.map((item) => <option key={item.id} value={item.id}>{scenarios[item.assumptions.kind]}</option>)}
        </select></label>}
      </form>}
    </>}
  </section>;
}
