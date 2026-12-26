import { useQuery } from "./api";
import { Link } from "react-router";

type Quality = {
  products: number; countries: number; customers: number; price_changes: number;
  missing_country: number; missing_customer: number;
  monitoring?: { run_id: string; months: number; reason: string; scope: string;
    entity: string | null; retrain: boolean; metrics: { wape_percent: number | null } }[];
};

// BÖLÜM | VERİ KALİTESİ
// Eksik müşteri ve ülke oranlarını gösterir.
// Yeni satışlar varsa önceki tahminlerin hata oranını da raporlar.
export function DatasetQuality({ datasetId }: { datasetId: string }) {
  const result = useQuery<Quality>("/datasets/" + encodeURIComponent(datasetId) + "/quality");
  const q = result?.data;
  if (!q) return <p role="status">{result?.error ?? "Veri kalitesi inceleniyor…"}</p>;
  return <section aria-label="Veri kalitesi">
    <h2>Veri kalitesi</h2>
    <p>{q.products.toLocaleString("tr-TR")} ürün · {q.customers.toLocaleString("tr-TR")} müşteri · {q.countries} ülke</p>
    <p>Satırların %{q.missing_customer.toLocaleString("tr-TR")} kadarında müşteri,
      %{q.missing_country.toLocaleString("tr-TR")} kadarında ülke bilgisi eksik.
      {" "}{q.price_changes} üründe birden fazla birim fiyat gözlendi.</p>
    <small>Yalnız pozitif satışlar kabul edilir. İadeler, kampanya sıklığı ve mağaza kapsamı bu dosya biçiminde ölçülemiyor.</small>
    {!!q.monitoring?.length && <>
      <h3>Önceki tahminlerin yeni satışlarla karşılaştırması</h3>
      {q.monitoring.map(m => <p key={m.run_id}>
        <Link to={"/forecast/" + m.run_id}>{m.entity ?? "Şirket"} · {m.months} ay</Link>
        {" "}· WAPE {m.metrics.wape_percent == null ? "tanımsız" : "%" + m.metrics.wape_percent.toLocaleString("tr-TR", {maximumFractionDigits:2})}
        {" "}· {m.reason}{" "}
        {m.retrain && <Link to={"/training?" + new URLSearchParams({ mode:"auto", dataset:datasetId, scope:m.scope, entity:m.entity ?? "" })}>Yeni verilerle eğitimi incele</Link>}
      </p>)}
    </>}
  </section>;
}
