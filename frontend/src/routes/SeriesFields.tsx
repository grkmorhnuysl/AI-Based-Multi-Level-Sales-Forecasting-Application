/** Eğitim ve tahmin ekranlarında kapsam ile varlık kimliğini tek istek biçimine çevirir. */
import { GuideHint } from "./GuideHint";
import { useId, useState } from "react";
import { Link } from "react-router";
import { useQuery } from "../api";
import { Notice, QueryNotice } from "./Notice";

export const scopeLabels = { company: "Şirket", country: "Ülke", product: "Ürün", customer: "Müşteri" };
export type Scope = keyof typeof scopeLabels;

interface SeriesCoverage {
  observed_series: number;
  eligible_series: number;
  insufficient_covered_months: number;
  insufficient_nonzero_months: number;
  missing_identifier_rows: number;
  required_covered_months: number;
  required_nonzero_months: number;
}

const count = new Intl.NumberFormat("tr-TR");

export function SeriesCoverageSummary({ dataset, scope, fitEnd }: {
  dataset: string; scope: Scope; fitEnd?: string;
}) {
  const query = useQuery<SeriesCoverage>(fitEnd
    ? `/datasets/${encodeURIComponent(dataset)}/series-coverage?` + new URLSearchParams({
      scope, cutoff: fitEnd.slice(0, 7) + "-01",
    }) : null);
  if (!fitEnd) return null;
  const coverage = query?.data;
  return <section aria-label="Tahmin kapsamı ve uygunluk">
    <QueryNotice query={query} loading="Tahmin kapsamı hesaplanıyor…" />
    {coverage && <details className="more-options">
      <summary>Tahmin kapsamı · {count.format(coverage.eligible_series)} / {count.format(coverage.observed_series)} uygun seri</summary>
      <p>{fitEnd.slice(0, 7)} eğitim kesiminde gözlenen {scopeLabels[scope].toLocaleLowerCase("tr-TR")} serileri.</p>
      <ul>
        <li>{coverage.required_covered_months} tam ay eşiğinin altında {count.format(coverage.insufficient_covered_months)} seri</li>
        <li>{coverage.required_nonzero_months} satışlı tam ay eşiğinin altında {count.format(coverage.insufficient_nonzero_months)} seri</li>
        {coverage.missing_identifier_rows > 0 && <li>Kimliği eksik {count.format(coverage.missing_identifier_rows)} satış satırı</li>}
      </ul>
      <p className="form-hint">Bir seri iki koşulda da sayılabilir. Uygunluk, bu kapsamdaki geçmiş veriyi ölçer.</p>
    </details>}
  </section>;
}

interface EntityPage {
  items: { entity_id: string; label: string }[];
}

// BÖLÜM | SERİ SEÇİMİ
// Formu API’nin beklediği alanlara dönüştürür.
// Şirket genelinde entity_id boş kalır, diğer kapsamlarda seçilen kaydın kimliği gönderilir.
export function seriesPayload(fields: FormData) {
  const scope = String(fields.get("scope"));
  return {
    dataset_id: String(fields.get("dataset")).trim(), scope, target: fields.get("target") ?? "revenue",
    entity_id: scope === "company" ? null : String(fields.get("entity")).trim(),
  };
}

function ScopeOptions() {
  return Object.entries(scopeLabels).map(([value, label]) =>
    <option key={value} value={value}>{label}</option>);
}

export function TargetField({ revenueOnly = false }: { revenueOnly?: boolean }) {
  return <label>Hedef
    <select name="target">
      <option value="revenue">Ciro (GBP)</option>
      <option value="quantity" disabled={revenueOnly}>
        {revenueOnly ? "Miktar · tahmin modeli kullanılamıyor" : "Miktar"}
      </option>
    </select>
  </label>;
}

// BÖLÜM | SERİ SEÇİMİ
// Kapsama göre seçim alanlarını değiştirir.
// Şirket dışındaki kapsamlarda ilgili ülke, müşteri veya ürün seçeneklerini sunucudan getirir.
export function SeriesFields({ initialDataset, initialScope, initialEntity, history, onSeriesChange, onDatasetChange }: {
  initialDataset?: string | null;
  initialScope?: string | null;
  initialEntity?: string | null;
  history?: boolean;
  onSeriesChange?: (scope: Scope, entity: string) => void;
  onDatasetChange?: (dataset: string) => void;
}) {
  const [dataset, setDataset] = useState(initialDataset ?? "");
  const [scope, setScope] = useState<Scope>(
    initialScope && Object.hasOwn(scopeLabels, initialScope) ? initialScope as Scope : "company",
  );
  const [entity, setEntity] = useState(initialEntity ?? "");
  const entityList = useId();
  const validDataset = /^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(dataset.trim());
  const entities = useQuery<EntityPage>(scope !== "company" && validDataset
    ? `/datasets/${dataset.trim()}/entities?` + new URLSearchParams({ scope, query: entity, limit: "30" })
    : null);

  return <>
    {history ? <input name="dataset" type="hidden" value={dataset} /> : <label>Dataset kimliği
      <input name="dataset" value={dataset} onChange={(event) => {
        setDataset(event.target.value);
        onDatasetChange?.(event.target.value.trim());
        setEntity("");
        onSeriesChange?.(scope, "");
      }} required />
    </label>}
    <label>{history ? "Satış kapsamı" : "Tahmin kapsamı"}
      <select name="scope" value={scope} onChange={(event) => {
        setScope(event.target.value as Scope);
        setEntity("");
        onSeriesChange?.(event.target.value as Scope, "");
      }}><ScopeOptions /></select>
    </label>
    <GuideHint title="Seçili düzey">{scope === "company" ? "Tüm şirketin kayıtları tek bir aylık seri oluşturur." : scopeLabels[scope] + " kimliğiyle yalnız seçtiğin seriyi incelersin. Yeterli geçmişi bulunmayan seriler tahmine uygun olmayabilir."}</GuideHint>
    {scope !== "company" && <>
      <label>{scopeLabels[scope]} kimliği
        <input name="entity" value={entity} onChange={(event) => {
          setEntity(event.target.value);
          onSeriesChange?.(scope, event.target.value.trim());
        }}
          list={entityList} required />
      </label>
      <datalist id={entityList}>
        {entities?.data?.items.map((item) => <option key={item.entity_id} value={item.entity_id}>{item.label}</option>)}
      </datalist>
      {entities?.error && <QueryNotice query={entities} loading="Kayıtlar alınıyor…" />}
    </>}
  </>;
}

interface SavedForecasts {
  total: number;
  items: { id: string; dataset_id: string; scope: Scope; target: string; fiscal_start: string; entity_id: string | null }[];
}

const pageSize = 10;

export function ForecastHistory({ initialDataset }: { initialDataset: string | null }) {
  const [filters, setFilters] = useState({ dataset_id: initialDataset ?? "", scope: "", target: "" });
  const [offset, setOffset] = useState(0);
  const params = new URLSearchParams({ offset: String(offset), limit: String(pageSize) });
  for (const [key, value] of Object.entries(filters)) if (value) params.set(key, value);
  const response = useQuery<SavedForecasts>("/forecast-runs?" + params);

  return <section className="panel">
    <details className="more-options">
      <summary>Tahminleri filtrele</summary>
      <GuideHint title="Arşiv">Filtreleri boş bırakarak tüm kayıtları listele. Aç bağlantısı daha önce üretilen tahmini getirir, yeni tahmin başlatmaz.</GuideHint>
      <form className="form" onSubmit={(event) => {
      event.preventDefault();
      const form = new FormData(event.currentTarget);
      setOffset(0);
      setFilters({
        dataset_id: String(form.get("dataset_id")).trim(),
        scope: String(form.get("scope")),
        target: String(form.get("target")),
      });
    }}>
      <label>Dataset filtresi <input name="dataset_id" defaultValue={initialDataset ?? ""} /></label>
      <label>Kapsam filtresi
        <select name="scope"><option value="">Tümü</option><ScopeOptions /></select>
      </label>
      <label>Hedef filtresi
        <select name="target"><option value="">Tümü</option><option value="revenue">Ciro</option><option value="quantity">Miktar</option></select>
      </label>
      <button>Filtrele</button>
      </form>
    </details>
    <QueryNotice query={response} loading="Kayıtlar alınıyor…" />
    {response?.data && <>
      {response.data.items.length === 0 ? <Notice kind="empty">Bu filtreye uyan tahmin bulunamadı.</Notice> :
        <div className="table-scroll" role="region" aria-label="Tahmin sonuçları" tabIndex={0}><table>
          <caption>Kaydedilen tahmin çalışmaları</caption>
          <thead><tr><th>Kapsam</th><th>Hedef</th><th>Başlangıç</th><th>Tahmin</th></tr></thead>
          <tbody>{response.data.items.map((item) => <tr key={item.id}>
            <td>{scopeLabels[item.scope]}{item.entity_id && " · " + item.entity_id}</td>
            <td>{item.target === "revenue" ? "Ciro" : "Miktar"}</td>
            <td>{item.fiscal_start}</td>
            <td><Link to={"/forecast/" + item.id}>Aç</Link></td>
          </tr>)}</tbody>
        </table></div>}
      <div className="actions">
        <button type="button" disabled={offset === 0} onClick={() => setOffset(offset - pageSize)}>Önceki</button>
        <button type="button" disabled={offset + pageSize >= response.data.total} onClick={() => setOffset(offset + pageSize)}>Sonraki</button>
      </div>
    </>}
  </section>;
}
