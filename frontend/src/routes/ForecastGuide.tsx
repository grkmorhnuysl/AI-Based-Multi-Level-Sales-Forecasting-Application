import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import { useQuery } from "../api";
import { useActiveDataset } from "./ActiveDataset";
import { ReadyDatasets } from "./CompanyPages";
import { QueryNotice } from "./Notice";

type Goal = "annual" | "month-end";
type Coverage = { complete_months: string[]; partial_months: string[] };
type Experiment = {
  development_fit: { start: string };
  demo_fit: { end: string };
};

function monthIndex(month: string) {
  const [year, monthOfYear] = month.split("-").map(Number);
  return year * 12 + monthOfYear - 1;
}

function monthLabel(month: string) {
  return new Intl.DateTimeFormat("tr-TR", {
    month: "long", year: "numeric", timeZone: "UTC",
  }).format(new Date(month + "-01"));
}

export function ForecastGuide() {
  const { dataset, datasetLabel } = useActiveDataset();
  const [goal, setGoal] = useState<Goal | null>(null);
  const query = useQuery<{ coverage: Coverage; last_sale: string | null }>(goal && dataset
    ? "/datasets/" + encodeURIComponent(dataset) : null);
  const details = query?.data;

  return <section className="workspace forecast-guide">
    <h1>Ne tahmin etmek istiyorsun?</h1>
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
        ? <AnnualGuide dataset={dataset} coverage={details.coverage} />
        : <MonthEndGuide key={dataset} dataset={dataset} coverage={details.coverage} lastSale={details.last_sale} />)}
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

function AnnualGuide({ dataset, coverage }: { dataset: string; coverage: Coverage }) {
  const query = useQuery<Experiment>("/experiments/1");
  const experiment = query?.data;
  const start = experiment?.development_fit.start;
  const end = experiment?.demo_fit.end;
  const required = start && end ? monthIndex(end) - monthIndex(start) + 1 : null;
  const available = new Set(coverage.complete_months.filter((month) =>
    start && end && month >= start && month <= end)).size;

  return <section className="panel guide-panel">
    <h2>Geçmiş satışlardan 12 aylık tahmin</h2>
    <QueryNotice query={query} loading="Bu yöntemin veri gereksinimleri kontrol ediliyor…" />
    {start && end && required !== null && (available === required ? <>
      <p>Bu veri setinde gereken dönem eksiksiz. Uygulama geçmiş bir dönemde son tam ayı ve geçen yılın aynı ayını tekrarlayan iki yöntemi karşılaştırır. Kazanan yöntem tahminde kullanılır.</p>
      <p className="form-hint">Bunlar referans yöntemlerdir. Sonuç, büyümeyi veya değişen talebi ayrıca hesaplamaz.</p>
      <Link className="button" to={"/training?" + new URLSearchParams({ dataset })}>12 aylık tahmin adımına geç</Link>
    </> : <p>
      Bu tahmin için {monthLabel(start)} ile {monthLabel(end)} arasındaki {required} ayın satış verisi tam olmalı.
      Seçtiğin veri setinde bu dönemin {available} ayı tam. Bu dönemi kapsayan bir veri seti seç.
    </p>)}
  </section>;
}

function MonthEndGuide({ dataset, coverage, lastSale }: {
  dataset: string;
  coverage: Coverage;
  lastSale: string | null;
}) {
  const complete = new Set(coverage.complete_months.map(monthIndex));
  const partialThroughDay21 = coverage.partial_months.filter((month) => lastSale && lastSale >= month + "-21");
  const months = [...new Set([...coverage.complete_months, ...partialThroughDay21])]
    .filter((month) => {
      const index = monthIndex(month);
      return [1, 2, 3].every((offset) => complete.has(index - offset));
    })
    .sort()
    .reverse();
  const [month, setMonth] = useState("");
  const [hasBaseline, setHasBaseline] = useState(false);
  const [hasSales, setHasSales] = useState(false);

  return <section className="panel guide-panel">
    <h2>İlk 21 günle ay sonunu yeniden tahmin et</h2>
    {!months.length ? <p>Bu veri setinde ilk 21 günü kapsayan ve öncesindeki üç ayı tam olan bir ay bulunamadı. Başka bir veri seti seç.</p> : <>
      <p>Uygulama ilk 21 günün satışlarını geçmiş satışlarla birlikte değerlendirip ay başı tahminini günceller.</p>
      <div className="form forecast-checks">
        <label>Güncellenecek ay
          <select value={month} onChange={(event) => {
            setMonth(event.target.value);
            setHasBaseline(false);
            setHasSales(false);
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
          <label className="forecast-check">
            <input type="checkbox" checked={hasSales} onChange={(event) => setHasSales(event.target.checked)} />
            Seçtiğim veri setinde ayın 21. günü dahil satış kayıtları eksiksiz.
          </label>
          {hasBaseline && hasSales
            ? <Link className="button" to={"/day21-revenue?" + new URLSearchParams({ dataset, month })}
                state={{ confirmedMonth: month, dataset }}>Ay sonu tahminini güncelle</Link>
            : <p className="form-hint">Güncellemeye geçmek için iki koşul da gerekli. Ay başı tahminin yoksa sıfırdan tahmin seçeneğine dön.</p>}
        </>}
      </div>
    </>}
  </section>;
}
