/** Ay içi gerçekleşmeleri kullanarak önceden yüklenen aylık ciro tahminini günceller. */
import { GuideHint } from "./GuideHint";
import { useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router";
import { errorMessage, request, useQuery } from "../api";
import { useActiveDataset } from "./ActiveDataset";
import { Notice, QueryNotice } from "./Notice";

interface Estimate {
  method: "day21_calendar_v1" | "day21_tempo_v1" | "early_tempo_v1" | "daily_tempo_v1";
  month: string;
  sales_through: string;
  verified_sales_through: string;
  baseline_status: "verified" | "unverified";
  baseline_sources: { product: string; run_id: string; model_id: string; issued_at: string }[];
  coverage: {
    forecast_products: number;
    observed_products: number;
    observed_products_in_forecast: number;
    dataset_observed_units: number;
    forecast_observed_units: number;
    evaluated_products: number;
    evaluation_actual_units: number | null;
  };
  currency: string;
  minor_unit_scale: number;
  metrics: { wape_percent: number | null; bias_percent: number | null } | null;
  products: {
    product: string;
    observed_units: number;
    remaining_forecast_units: number;
    forecast_units: number;
    actual_units?: number;
  }[];
}

const PAGE_SIZE = 15;
const dateLabel = (value: string, options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat("tr-TR", { ...options, timeZone: "UTC" }).format(new Date(value));
const percent = (value: number) => new Intl.NumberFormat("tr-TR", {
  style: "percent", maximumFractionDigits: 2,
}).format(value / 100);

export function Day21Revenue() {
  const { dataset } = useActiveDataset();
  const [params] = useSearchParams();
  const requestedMonth = params.get("month") ?? "";
  const initialMonth = /^[0-9]{4}-(0[1-9]|1[0-2])$/.test(requestedMonth) ? requestedMonth : "";
  return <section className="workspace month-update" aria-labelledby="month-update-title">
    <h1 id="month-update-title">Ay sonu ciro tahmini</h1>
    <p className="month-update-intro">
      Ay başında bir tahmin hazırladıysan, 15. günden itibaren kaydedilen satış toplamlarını kullanarak o tahmini güncelleyebilirsin.
    </p>
    {dataset ? <RevenueForm key={dataset + initialMonth} dataset={dataset} initialMonth={initialMonth} /> : <div className="panel">
      <h2>Satış verisi gerekli</h2>
      <p>Önce güncellemede kullanılacak satış verisini seç.</p>
      <Link className="button" to="/">Veri seç</Link>
    </div>}
  </section>;
}

function RevenueForm({ dataset, initialMonth }: { dataset: string; initialMonth: string }) {
  const [month, setMonth] = useState(initialMonth);
  const [method, setMethod] = useState("day21_calendar_v1");
  const daily = method === "daily_tempo_v1";
  const early = method === "early_tempo_v1";
  const days = daily ? 15 : early ? 17 : 21;
  const availability = useQuery<{ day21_months: string[]; day17_months: string[]; day15_months: string[] }>(`/datasets/${encodeURIComponent(dataset)}`);
  const salesConfirmed = availability?.data?.[daily ? 'day15_months' : early ? 'day17_months' : 'day21_months']?.includes(month) ?? false;
  const [result, setResult] = useState<Estimate | null>(null);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const template = `month,product,forecast_units\n${month || "2011-11"},URUN-001,1000000\n`;

  // BÖLÜM | AY İÇİ CİRO TAHMİNİ
  // Satışlar onaylanınca ay başı tahmin dosyasını ve form seçimlerini main.py içindeki
  // day21_revenue işlemine gönderir. Güncellenen tahmini ekrana alır.
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!salesConfirmed) return;
    const form = new FormData(event.currentTarget);
    setPending(true);
    setResult(null);
    setError("");
    try {
      setResult(await request<Estimate>(`/datasets/${dataset}/day21-revenue`, {
        method: "POST", body: form,
      }));
    } catch (problem) {
      setError(errorMessage(problem));
    } finally {
      setPending(false);
    }
  }

  return <>
    <div className="panel month-update-panel">
      <h2>Tahmini hazırla</h2>
      <GuideHint title="Güncelleme için gerekenler">Ay başlamadan üretilmiş ürün tahminlerini yükle. Aşağıdaki CSV örneği dosya biçimini gösterir. Satış kapsamı kontrol edilince hesaplama açılır.</GuideHint>
      <form className="form month-update-form" onSubmit={submit}>
        <fieldset disabled={pending}>
          <label>Tahmin edilecek ay
            <input name="month" type="month" min="0002-01" max="9998-12" value={month} required
              onChange={(event) => { setMonth(event.target.value); setResult(null); setError(""); }} />
          </label>
          <div>
            <label>Ay başı tahmin dosyası
              <input name="baseline" type="file" accept=".csv,text/csv" required
                aria-describedby="month-update-file-hint" onChange={() => { setResult(null); setError(""); }} />
            </label>
            <p className="month-update-hint" id="month-update-file-hint">
              Ay başlamadan hazırlanmış ürün tahminlerini CSV olarak yükleyin.
            </p>
            <details className="month-update-format">
              <summary>CSV örneği ve dosya biçimi</summary>
              <p>Her ürün için bir satır girin. Örnekteki 1000000 değeri 100 £ anlamına gelir.</p>
              <p>WAPE ve sapma hesabı için her satıra ay başlamadan tamamlanmış ürün tahmininin kimliğini <code>forecast_run_id</code> sütununda ekleyin.</p>
              <pre>{template.trim()}</pre>
              <a href={`data:text/csv;charset=utf-8,${encodeURIComponent(template)}`}
                download="ay-basi-tahmin-ornegi.csv">Örnek CSV’yi indir</a>
            </details>
          </div>
          <label>Tahmin yöntemi
            <select name="method" onChange={event => { setMethod(event.target.value); setResult(null); setError(""); }}>
              <option value="day21_calendar_v1">Takvime göre güncelleme</option>
              <option value="day21_tempo_v1">Satış temposuna göre güncelleme · Deneysel</option>
              <option value="early_tempo_v1">17. gün · Son dört haftanın satış temposu</option>
              <option value="daily_tempo_v1">15–28. gün · Son doğrulanmış güne göre güncelleme</option>
            </select>
          </label>
          <QueryNotice query={availability} loading="Satış kapsamı kontrol ediliyor…" />
          {month && availability?.data && <p className="form-hint">{salesConfirmed
            ? `Veri kaydı ilk ${days} günü ve önceki üç ayı kapsıyor.`
            : `Bu ay için ilk ${days} gün ve önceki üç ay doğrulanamadı.`}</p>}
          <button disabled={pending || !salesConfirmed}>{pending ? "Hesaplanıyor…" : "Tahmini hesapla"}</button>
        </fieldset>
      </form>
      {pending && <Notice kind="loading">Satışlar ve ürün tahminleri işleniyor.</Notice>}
      {error && <Notice kind="failed">{error}</Notice>}
    </div>
    {result && <RevenueResults estimate={result} />}
  </>;
}

function RevenueResults({ estimate }: { estimate: Estimate }) {
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const formatter = new Intl.NumberFormat("tr-TR", { style: "currency", currency: estimate.currency });
  const money = (value: number) => formatter.format(value / estimate.minor_unit_scale);
  const totals = estimate.products.reduce((sum, row) => ({
    observed: sum.observed + row.observed_units,
    remaining: sum.remaining + row.remaining_forecast_units,
    forecast: sum.forecast + row.forecast_units,
    actual: sum.actual + (row.actual_units ?? 0),
  }), { observed: 0, remaining: 0, forecast: 0, actual: 0 });
  const month = dateLabel(`${estimate.month}-01`, { month: "long", year: "numeric" });
  const days = Number(estimate.sales_through.slice(8, 10));
  const through = dateLabel(estimate.sales_through, { day: "numeric", month: "long" });
  const verified = dateLabel(estimate.verified_sales_through, { day: "numeric", month: "long" });
  const coverage = estimate.coverage;
  const hasActual = estimate.products.some((row) => row.actual_units !== undefined);
  const share = totals.forecast ? 100 * totals.observed / totals.forecast : 0;
  const filtered = estimate.products.filter((row) => row.product.toLowerCase().includes(query.trim().toLowerCase()));
  const pages = Math.ceil(filtered.length / PAGE_SIZE);
  const first = (page - 1) * PAGE_SIZE;
  const bias = estimate.metrics?.bias_percent;
  const biasText = bias == null ? "Hesaplanamadı" :
    bias === 0 ? "Sapma yok" : `${percent(Math.abs(bias))} ${bias < 0 ? "düşük" : "yüksek"}`;

  return <div className="month-update-results">
    <section className="panel month-update-panel month-update-result" aria-labelledby="month-result-title">
      <h2 id="month-result-title">{month} sonucu</h2>
      <p className="month-update-hint">{estimate.method === "daily_tempo_v1" ? "Günlük satış temposu · 15–28. gün" : estimate.method === "early_tempo_v1" ? "17. gün · Son dört haftanın satış temposu" : estimate.method === "day21_tempo_v1" ? "Satış temposuna göre güncelleme · Deneysel" : "Takvime göre güncelleme"}</p>
      <p className="month-update-hint">{through} kapanışı. Kaynak satış kapsamı {verified} dahil.</p>
      <div className="month-update-total" role="status">
        <span>Beklenen ay sonu cirosu</span>
        <strong>{money(totals.forecast)}</strong>
      </div>
      {totals.forecast > 0 && <div className="month-update-bar" aria-hidden="true">
        <span style={{ width: `${share}%` }} />
      </div>}
      <GuideHint title="Toplam nasıl oluştu?">İlk {days} günün {money(totals.observed)} tutarındaki satışına kalan günler için {money(totals.remaining)} ekliyoruz. Yalnız ikinci bölüm tahmindir.</GuideHint>
      <dl className="month-update-breakdown">
        <div><dt><i className="month-update-dot observed" />İlk {days} gün gerçekleşen</dt>
          <dd>{money(totals.observed)}</dd></div>
        <div><dt><i className="month-update-dot remaining" />Ayın kalanı için tahmin</dt>
          <dd>{money(totals.remaining)}</dd></div>
      </dl>
      <p className="month-update-hint">{coverage.forecast_products} ürün tahmin edildi. İlk {days} günde satış görülen {coverage.observed_products} ürünün {coverage.observed_products_in_forecast} tanesi tahminde yer aldı.</p>
      {coverage.dataset_observed_units > 0 && <p className="month-update-hint">Bu ürünler ilk {days} gün cirosunun {percent(100 * coverage.forecast_observed_units / coverage.dataset_observed_units)} kadarını kapsıyor.</p>}
      {estimate.baseline_sources.length > 0 && <details className="more-options">
        <summary>Doğrulanan ay başı tahminleri</summary>
        <ul>{estimate.baseline_sources.map(({ product, run_id, model_id, issued_at }) =>
          <li key={run_id}><Link to={`/forecast/${run_id}`}>{product} tahmini</Link> · Model {model_id} · {dateLabel(issued_at, { dateStyle: "medium" })}</li>)}</ul>
      </details>}
      {estimate.metrics ? <div className="month-update-review">
        <h3>Ay kapanışıyla karşılaştırma</h3>
        <dl className="summary">
          <div><dt>Gerçekleşen toplam</dt><dd>{money(totals.actual)}</dd></div>
          <div><dt>Ürün tahmin hatası</dt><dd>{estimate.metrics.wape_percent == null ?
            "Hesaplanamadı" : percent(estimate.metrics.wape_percent)}</dd></div>
          <div><dt>Toplam tahmin sapması</dt><dd>{biasText}</dd></div>
        </dl>
        <p className="month-update-hint">WAPE, {coverage.evaluated_products} ürünün toplam {money(coverage.evaluation_actual_units ?? 0)} gerçekleşen cirosu üzerinden hesaplandı.</p>
      </div> : <p className="month-update-hint">{estimate.baseline_status === "unverified"
        ? "Hata ölçümü için ay başlamadan tamamlanmış tahmin kayıtlarının kimlikleri gerekli."
        : "Tahmin hatası ayın satışları tamamlandığında hesaplanabilir."}</p>}
    </section>
    <section className="panel month-update-panel" aria-labelledby="product-results-title">
      <h2 id="product-results-title">Ürün ayrıntıları</h2>
      <label className="month-update-search">Ürün kodu
        <input type="search" placeholder="Örn. 85048" value={query}
          onChange={(event) => { setQuery(event.target.value); setPage(1); }} />
      </label>
      {filtered.length ? <>
        <div className="table-scroll"><table className="month-update-table" aria-labelledby="product-results-title">
          <thead><tr>
            <th scope="col">Ürün</th><th scope="col">İlk {days} gün</th>
            <th scope="col">Kalan tahmin</th><th scope="col">Ay sonu tahmini</th>
            {hasActual && <th scope="col">Gerçekleşen ay sonu</th>}
          </tr></thead>
          <tbody>{filtered.slice(first, first + PAGE_SIZE).map((row) => <tr key={row.product}>
            <th scope="row">{row.product}</th>
            <td>{money(row.observed_units)}</td>
            <td>{money(row.remaining_forecast_units)}</td>
            <td>{money(row.forecast_units)}</td>
            {hasActual && <td>{row.actual_units === undefined ? "—" : money(row.actual_units)}</td>}
          </tr>)}</tbody>
        </table></div>
        <div className="month-update-pagination">
          <span aria-live="polite">{first + 1}–{Math.min(first + PAGE_SIZE, filtered.length)} / {filtered.length} ürün</span>
          {pages > 1 && <div className="actions">
            <button type="button" disabled={page === 1} onClick={() => setPage(page - 1)}>Önceki</button>
            <button type="button" disabled={page === pages} onClick={() => setPage(page + 1)}>Sonraki</button>
          </div>}
        </div>
      </> : <Notice kind="empty">Bu koda uyan ürün bulunamadı.</Notice>}
    </section>
  </div>;
}
