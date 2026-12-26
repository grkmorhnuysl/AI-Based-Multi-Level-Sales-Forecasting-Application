/** Hazır veri seçimi, CSV yükleme ve geçmiş. Başarılı veya yinelenen yükleme aynı veri kimliğine yönlendirir. */
import type { HistoryPoint } from "./PageShared";
import { DemoLaunch } from "./MonthExplorer";
import { GuideHint } from "./GuideHint";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { ApiError, request, useQuery } from "../api";
import { Notice, QueryNotice } from "./Notice";
import { useActiveDataset } from "./ActiveDataset";
import { DatasetQuality } from "../DatasetQuality";
import { SeriesFields, TargetField, scopeLabels, seriesPayload, type Scope } from "./SeriesFields";
import { Dataset, money, counts, Page, MoreOptions, ChooseData, ActionError, useAction, nextMonth, Lookup } from "./PageShared";

interface ImportResult {
  dataset_id: string;
  committed_count: number;
}

const coverageLabels = { complete: "Tam", partial: "Kısmi", unknown: "Bilinmiyor" };

const readyDatasets = [
  { id: "company-demo", name: "Şirket demosu", description: "Uygulamayı öğrenmek için küçük bir örnek satış dosyası.", action: "Demoyla başla" },
  { id: "automl-demo", name: "AutoML demosu", description: "96 aylık sentetik satışlarla farklı modelleri karşılaştır. C ürünü üç ayda bir satılıyor.", action: "Uzun demoyu aç" },
  { id: "online-retail-ii", name: "Online Retail II", description: "Gerçek mağaza satışlarını incele. İlk açılış biraz sürebilir.", action: "Gerçek satışları aç" },
] as const;

// BÖLÜM | HAZIR VERİ SETLERİ
// /datasets/ready ile kullanılabilir örnekleri alır.
// Seçilen örneğin kimliği, sonraki ekranların aynı veriyi kullanmasını sağlar.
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
    {!onOpen && available.some(item => item.id === "automl-demo") && <DemoLaunch />}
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

// BÖLÜM | ANA SAYFA
// Ana adreste veri kaynağı seçilir.
// Kullanıcı hazır örnek açabilir, sentetik veri üretebilir veya kendi CSV dosyasını yükleyebilir.
export function Overview() {
  return <Page title="Hangi satış verisiyle başlayalım?">
    <p className="page-intro">Bir veri seti seç. Geçmiş satışları gördükten sonra gelecek 12 ay için tahmin oluşturabilirsin.</p>
    <Link className="lab-link" to="/synthetic"><strong>Sentetik veri üretme merkezi →</strong>
      <span>Bir satış senaryosu kur, son 12 ayda 10 modeli karşılaştır.</span></Link>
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
  // BÖLÜM | CSV YÜKLEME
  // CSV dosyasını ve veri açıklamasını aynı formda upload_dataset işlemine gönderir.
  // Başarılıysa dönen kimliği etkin veri seti olarak seçer.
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

// BÖLÜM | SATIŞ GEÇMİŞİ
// Seçilen veri setini kimliğiyle getirir.
// Tarih aralığı ve kapsama göre /sales adresinden aylık satışları sorgular.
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
