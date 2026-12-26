/** Veri, eğitim ve tahmin sayfalarının ortak durum, hata ve biçimlendirme bileşenleri. */
import { useState, type FormEvent, type ReactNode } from "react";
import { Link } from "react-router";
import { ApiError, errorMessage, type Run } from "../api";
import { Notice } from "./Notice";

export interface Dataset {
  id: string;
  sale_count: number;
  first_sale: string;
  last_sale: string;
  currency: string;
  policy_version: string;
  coverage: { complete_months: string[]; partial_months: string[] };
}

export const money = new Intl.NumberFormat("tr-TR", {
  style: "currency", currency: "GBP", maximumFractionDigits: 4,
});
export const counts = new Intl.NumberFormat("tr-TR");
export const statusLabels = { Pending: "Bekliyor", Processing: "İşleniyor", Completed: "Tamamlandı", Failed: "Başarısız" };
export function Page({ title, children }: { title: string; children: ReactNode }) {
  return <section className="workspace"><h1>{title}</h1>{children}</section>;
}

export function MoreOptions({ title, children }: { title: string; children: ReactNode }) {
  return <details className="more-options">
    <summary>{title}</summary>
    <div className="form">{children}</div>
  </details>;
}

export function ChooseData({ children }: { children: ReactNode }) {
  return <div className="panel guide-panel">
    <p>{children}</p>
    <Link className="button" to="/">Veri seç</Link>
  </div>;
}

export function ActionError({ error }: { error: Error | null }) {
  if (!error) return null;
  return <Notice kind={error instanceof ApiError && error.unavailable ? "unavailable" : "failed"}>
    {error.message}
  </Notice>;
}

export function Status({ run }: { run: Run }) {
  return <>
    <Notice kind={run.status === "Failed" ? "failed" : run.status === "Completed" ? "completed" : "loading"}>
      <strong>Durum</strong> {statusLabels[run.status]}{run.reason && " · " + run.reason}
    </Notice>
  </>;
}

// BÖLÜM | İŞLEM DURUMU
// İşlem başlarken busy değerini açar ve eski hatayı temizler.
// İşlem hata verse bile finally ile bekleme durumunu sonlandırır.
export function useAction<T>() {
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

export function nextMonth(date: string): string {
  const [year, month] = date.split("-").map(Number);
  const nextYear = String(month === 12 ? year + 1 : year).padStart(4, "0");
  const next = month === 12 ? "01" : String(month + 1).padStart(2, "0");
  return `${nextYear}-${next}-01`;
}

export function Lookup({ label, action }: { label: string; action: (id: string) => void }) {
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

export interface HistoryPoint {
  month: string;
  actual: string | null;
  coverage: "complete" | "partial" | "unknown";
}
