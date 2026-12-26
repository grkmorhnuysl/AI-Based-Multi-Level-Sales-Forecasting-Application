/** AppRoutes eğitim ekranı. AutoML seçeneklerinden istek oluşturur ve işin sonucunu API üzerinden izler. */
import { GuideHint } from "./GuideHint";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { post, useQuery, waiting, type Run } from "../api";
import { QueryNotice } from "./Notice";
import { useActiveDataset } from "./ActiveDataset";
import { AutoPlan, usePlan, trainingOptions } from "./AutoML";
import { SeriesFields, scopeLabels, seriesPayload, type Scope } from "./SeriesFields";
import { Page, MoreOptions, ChooseData, ActionError, Status, useAction } from "./PageShared";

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

// BÖLÜM | EĞİTİM PLANI
// Klasik deneyde eğitim, doğrulama ve test tarihlerini gösterir.
// Yöntem doğrulamada seçilir, bağımsız test son kontrol için ayrılır.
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

// BÖLÜM | MODEL EĞİTİMİ
// Yeni eğitimde seçilen yönteme uygun planı getirir.
// Adreste iş kimliği varsa useQuery ile o eğitimin durumunu takip eder.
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
  const requestedMode = params.get("mode");
  const [mode, setMode] = useState(
    requestedMode === "auto" || requestedMode === "manual" ? requestedMode : "",
  );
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
  // BÖLÜM | MODEL EĞİTİMİ
  // Seçilen satış serisini ve yöntemi /training-runs adresine gönderir. main.py içindeki
  // create_training_run iş kimliğini döndürünce takip ekranını açar.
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
  // BÖLÜM | MODEL EĞİTİMİ
  // “Tahmini hazırla” formu gönderir ve onSubmit ile start çalışır.
  // Plan hazır değilken veya istek sürerken düğme pasiftir.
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
