import { createContext, useContext, type ReactNode } from "react";

export const GuideEnabled = createContext(false);

// BÖLÜM | SAYFA İPUÇLARI
// GuideEnabled değerini okur.
// Sunum modu açıksa açıklamayı başlığıyla gösterir, kapalıysa sayfaya hiçbir öğe eklemez.
export function GuideHint({ children, title }: { children: ReactNode; title: string }) {
  if (!useContext(GuideEnabled)) return null;
  return <div className="guide-hint">
    <strong>{title}</strong>
    <span>{children}</span>
  </div>;
}
