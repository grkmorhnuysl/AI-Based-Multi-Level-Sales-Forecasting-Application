import { useSearchParams } from "react-router";
import { useQuery } from "../api";
import { Notice, QueryNotice } from "./Notice";
import { scopeLabels, type Scope } from "./SeriesFields";

type Partition = "validation" | "test";
interface Metrics {
  observations: number;
  wape_percent?: number | null;
  bias_percent?: number | null;
  percentage_reason?: string | null;
  mae_gbp: number;
  rmse_gbp: number;
  mape_percent: number | null;
  mape_reason: string | null;
}
type MetricsByMethod = Record<string, Metrics>;

interface ModelEvaluation {
  dataset_id: string;
  scope: Scope;
  entity_id: string | null;
  algorithm: string;
  experiment_version: string;
  selection_reason: string;
  fit_start: string;
  fit_end: string;
  windows: Record<Partition, { start: string; end: string } | null>;
  evaluations: { partition: Partition; origin: string; horizon: number; unit: string; series_count: number; evidence_kind: string; metrics: MetricsByMethod }[];
  pooled: {
    cutoff: string;
    selection: { reason: string; relative_mae_improvement: number | null };
    partitions: Record<Partition, { cohort_size: number; metrics: MetricsByMethod }>;
  } | null;
  xgboost_comparison?: {
    fit: { start: string; end: string };
    series_count: number;
    excluded_series_count: number;
    fit_feature_rows: number;
    metrics: MetricsByMethod;
    selection: { baseline: string; method: string; relative_mae_improvement: number };
  };
}

const partitionLabels = { validation: "Doğrulama", test: "Bağımsız test" } as const;
const partitions = ["validation", "test"] as const;
const number = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 2 });
const reasons: Record<string, string> = {
  validation_mae: "Doğrulama MAE değerine göre seçildi.",
  BaselineRetained: "Kapsam doğrulamasında baseline korundu.",
  entity_validation_gate: "Seriye ait MAE ve RMSE ile model se\u00e7imi.",
  historical_median_preview: "Altı aylık tarihsel test sonucuna dayanan deneysel yöntem seçimi.",
};

function percentage(value: number | null | undefined, reason?: string | null) {
  if (typeof value === "number") return number.format(value) + "%";
  if (reason === "ZeroActualTotal") return "Hesaplanamadı · gerçekleşen toplam sıfır";
  return "Kaydedilmemiş";
}

function MetricTable({ title, metrics }: { title: string; metrics: MetricsByMethod }) {
  return <div className="table-scroll" role="region" aria-label={title} tabIndex={0}>
    <table>
      <caption>{title}</caption>
      <thead><tr><th>Yöntem</th><th>Gözlem</th><th>MAE (GBP)</th><th>RMSE (GBP)</th><th>MAPE</th><th>WAPE</th><th>Bias</th></tr></thead>
      <tbody>{Object.entries(metrics).map(([method, value]) => <tr key={method}>
        <th scope="row">{method}</th>
        <td>{number.format(value.observations)}</td>
        <td>{number.format(value.mae_gbp)}</td>
        <td>{number.format(value.rmse_gbp)}</td>
        <td>{value.mape_percent !== null ? number.format(value.mape_percent) + "%" :
          value.mape_reason === "ZeroActual" ? "Hesaplanamadı · sıfır gerçekleşen değer" :
            value.mape_reason ?? "Hesaplanamadı"}</td>
        <td>{percentage(value.wape_percent, value.percentage_reason)}</td>
        <td>{percentage(value.bias_percent, value.percentage_reason)}</td>
      </tr>)}</tbody>
    </table>
  </div>;
}

export function Evaluation() {
  const [params, setParams] = useSearchParams();
  const id = params.get("model");
  const query = useQuery<ModelEvaluation>(id ? `/models/${encodeURIComponent(id)}/evaluation` : null);
  const model = query?.data;
  const comparison = model?.xgboost_comparison;
  return <section className="workspace">
    <h1>Değerlendirme</h1>
    <form key={id} className="panel form" onSubmit={(event) => {
      event.preventDefault();
      const value = String(new FormData(event.currentTarget).get("model")).trim();
      if (value) setParams({ model: value });
    }}>
      <label>Model kimliği <input name="model" defaultValue={id ?? ""} required /></label>
      <button>Değerlendirmeyi aç</button>
    </form>
    {id && <QueryNotice query={query} loading="Değerlendirme yükleniyor…" />}
    {model && <>
      <div className="panel">
        <dl className="summary">
          <div><dt>Veri kümesi</dt><dd>{model.dataset_id}</dd></div>
          <div><dt>Model kapsamı</dt><dd>{scopeLabels[model.scope]}{model.entity_id && " · " + model.entity_id}</dd></div>
          <div><dt>Seçilen yöntem</dt><dd>{model.algorithm}</dd></div>
          <div><dt>Demo eğitim dönemi</dt><dd>{model.fit_start.slice(0, 7)} – {model.fit_end.slice(0, 7)}</dd></div>
        </dl>
        <p>{reasons[model.selection_reason] ?? model.selection_reason}</p>
      </div>
      {partitions.map((partition) => {
        const window = model.windows[partition];
        const rows = model.evaluations.filter((entry) => entry.partition === partition);
        const pooled = model.pooled?.partitions[partition];
        return <section key={partition} className="panel">
          <h2>{partitionLabels[partition]}</h2>
          {window && <p>{window.start} – {window.end}</p>}
          {rows.map(({ origin, horizon, metrics, evidence_kind, unit, series_count }) => <MetricTable key={`${origin}/${horizon}`}
            title={`Model serisi · eğitim bitişi ${origin.slice(0, 7)} · ${horizon} ay`} metrics={metrics} />)}
          {rows.length === 0 && <Notice kind="empty">Bu model serisi için sonuç kaydedilmemiş.</Notice>}
          {partition === "validation" && comparison && <>
            <MetricTable title={`XGBoost kapsam doğrulaması · ${comparison.series_count} seri`}
              metrics={comparison.metrics} />
            <p>Eğitim {comparison.fit.start} – {comparison.fit.end}. {comparison.fit_feature_rows} eğitim satırı,
              {" "}{comparison.excluded_series_count} uygun olmayan seri.</p>
            <p>{comparison.selection.method === "xgboost"
              ? "XGBoost doğrulama eşiğini geçti. Tahminlerde kullanılabilmesi için bağımsız test kanıtı gerekir."
              : `XGBoost doğrulama eşiğini geçemedi. Karşılaştırmada ${comparison.selection.baseline} korundu.`}
              {" "}MAE iyileşmesi: %{number.format(100 * comparison.selection.relative_mae_improvement)}.</p>
          </>}
          {pooled && <MetricTable
            title={`F09 kapsam kohortu · ${pooled.cohort_size} seri · cutoff ${model.pooled?.cutoff}`}
            metrics={pooled.metrics} />}
        </section>;
      })}
    </>}
  </section>;
}
