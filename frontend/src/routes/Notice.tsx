import type { ReactNode } from "react";

type NoticeKind = "loading" | "empty" | "failed" | "unavailable" | "completed";

export function Notice({ kind, children }: { kind: NoticeKind; children: ReactNode }) {
  const alert = kind === "failed" || kind === "unavailable";
  return <p role={alert ? "alert" : "status"} className={alert ? "notice" : undefined}>
    {kind === "unavailable" && <strong>Hizmet şu anda kullanılamıyor. </strong>}
    {children}
  </p>;
}

// BÖLÜM | YÜKLEME VE HATA MESAJLARI
// Yanıt beklenirken yükleme mesajı verir.
// Hata oluşursa hizmete erişilemediğini veya işlemin başarısız olduğunu ayrı ayrı bildirir.
export function QueryNotice({ query, loading }: {
  query: { error?: string; unavailable?: boolean } | null;
  loading: string;
}) {
  if (!query) return <Notice kind="loading">{loading}</Notice>;
  if (query.error) {
    return <Notice kind={query.unavailable ? "unavailable" : "failed"}>{query.error}</Notice>;
  }
  return null;
}
