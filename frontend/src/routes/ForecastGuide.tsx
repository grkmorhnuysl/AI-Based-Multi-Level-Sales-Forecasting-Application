/** Ana sayfada veri seçimi ve tahmin akışına giriş seçeneklerini sunar. */
import { GuideHint } from "./GuideHint";
import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import { useQuery } from "../api";
import { useActiveDataset } from "./ActiveDataset";
import { ReadyDatasets } from "./SalesData";
import { QueryNotice } from "./Notice";

type Goal = "annual" | "month-end";
type Experiment = {
  development_fit: { start: string };
  demo_fit: { end: string };
};

function monthLabel(month: string) {
  return new Intl.DateTimeFormat("tr-TR", {
    month: "long", year: "numeric", timeZone: "UTC",
  }).format(new Date(month + "-01"));
}

// BÖLÜM | TAHMİN REHBERİ
// Kullanıcının amacına göre geçmiş satışlarla 12 aylık tahmine veya ay içi satışlarla ay sonu
// tahminini güncellemeye yönlendirir.
export function ForecastGuide() {
  const { dataset, datasetLabel } = useActiveDataset();
  const [goal, setGoal] = useState<Goal | null>(null);
  const query = useQuery<{ day21_months: string[] }>(goal && dataset
    ? "/datasets/" + encodeURIComponent(dataset) : null);
  const details = query?.data;

  return <section className="workspace forecast-guide">
    <h1>Ne tahmin etmek istiyorsun?</h1>
    <GuideHint title="Bilgi hangi tarihte mevcut?">{goal === "annual" ? "Yıllık plan için yalnız başlangıçtan önceki satışları kullanıyoruz." : goal === "month-end" ? "Güncellemede ayın bir kısmını zaten biliyoruz. Bu akışın hata oranını yıllık tahminle kıyaslamıyoruz." : "Gelecek yılı planlamak için ilk seçeneği, içinde bulunduğun ayın kalanını hesaplamak için ikinciyi seç."}</GuideHint>
    <fieldset className="forecast-goals" aria-label="Tahmin amacı">
      <label className="panel forecast-goal">
        <input type="radio" name="goal" checked={goal === "annual"} onChange={() => setGoal("annual")} />
        <span><strong>12 aylık satış tahmini yap</strong>
          <span>Geçmiş satışlardan yola çıkarak yeni bir dönem planla.</span>
        </span>
      </label>
      <label className="panel forecast-goal">
        <input type="radio" name="goal" checked={goal === "month-end"} onChange={() => setGoal("month-end")} />
        <span><strong>Ay sonu tahminini güncelle</strong>
          <span>Ay başında yaptığın tahmini ilk 21 günün satışlarıyla güncelle.</span>
        </span>
      </label>
    </fieldset>
    {goal && <>
      {dataset ? <details className="more-options" key={dataset}>
        <summary>{datasetLabel} · Veri setini değiştir</summary>
        <DataChoices />
      </details> : <DataChoices />}
      {dataset && <QueryNotice query={query} loading="Satış verisinin kapsadığı aylar kontrol ediliyor…" />}
      {dataset && details && (goal === "annual"
        ? <AnnualGuide dataset={dataset} />
        : <MonthEndGuide key={dataset} dataset={dataset} months={details.day21_months} />)}
    </>}
  </section>;
}

function DataChoices() {
  const [, setParams] = useSearchParams();
  return <div className="guide-data">
    <p>Tahminde kullanacağın satış verisini seç.</p>
    <ReadyDatasets onOpen={(dataset) => setParams({ dataset }, { replace: true })} />
    <p><Link to="/upload">Kendi satış dosyamı yükle</Link></p>
  </div>;
}

function AnnualGuide({ dataset }: { dataset: string }) {
  const query = useQuery<Experiment>(`/experiments/1?dataset_id=${encodeURIComponent(dataset)}`);
  const experiment = query?.data;
  const start = experiment?.development_fit.start;
  const end = experiment?.demo_fit.end;

  return <section className="panel guide-panel">
    <h2>Geçmiş satışlardan 12 aylık tahmin</h2>
    <p>AutoML, seriye uygun modelleri karşılaştırır ve son tam aydan sonraki 12 ayı tahmin eder.</p>
    <Link className="button" to={"/training?" + new URLSearchParams({ dataset, mode: "auto" })}>Otomatik eğitimi aç</Link>
    <h3>Klasik eğitim</h3>
    <QueryNotice query={query} loading="Bu yöntemin veri gereksinimleri kontrol ediliyor…" />
    {start && end && <>
      <p>{monthLabel(start)} – {monthLabel(end)} arasındaki tam satış ayları eğitimde kullanılacak. Son tam ayı ve geçen yılın aynı ayını tekrarlayan iki yöntem geçmiş veride karşılaştırılacak.</p>
      <p className="form-hint">Bunlar referans yöntemlerdir. Sonuç, büyümeyi veya değişen talebi ayrıca hesaplamaz.</p>
      <Link className="button" to={"/training?" + new URLSearchParams({ dataset })}>12 aylık tahmin adımına geç</Link>
    </>}
  </section>;
}

function MonthEndGuide({ dataset, months }: {
  dataset: string;
  months: string[];
}) {
  const [month, setMonth] = useState("");
  const [hasBaseline, setHasBaseline] = useState(false);

  return <section className="panel guide-panel">
    <h2>İlk 21 günle ay sonunu yeniden tahmin et</h2>
    {!months.length ? <p>Bu veri setinde ilk 21 günü kapsayan ve öncesindeki üç ayı tam olan bir ay bulunamadı. Başka bir veri seti seç.</p> : <>
      <p>Uygulama ilk 21 günün satışlarını geçmiş satışlarla birlikte değerlendirip ay başı tahminini günceller.</p>
      <div className="form forecast-checks">
        <label>Güncellenecek ay
          <select value={month} onChange={(event) => {
            setMonth(event.target.value);
            setHasBaseline(false);
          }}>
            <option value="">Ay seç</option>
            {months.map((value) => <option key={value} value={value}>{monthLabel(value)}</option>)}
          </select>
        </label>
        {month && <>
          <label className="forecast-check">
            <input type="checkbox" checked={hasBaseline} onChange={(event) => setHasBaseline(event.target.checked)} />
            Bu ay için ürün bazında hazırlanmış ay başı tahmin dosyam var.
          </label>
          <p className="form-hint">Veri kaydı ilk 21 günü ve önceki üç ayı kapsıyor.</p>
          {hasBaseline && <Link className="button"
            to={"/day21-revenue?" + new URLSearchParams({ dataset, month })}>Ay sonu tahminini güncelle</Link>}
        </>}
      </div>
    </>}
  </section>;
}
