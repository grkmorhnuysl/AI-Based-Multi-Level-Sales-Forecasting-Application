export interface ModelGuideProfile {
  months: number;
  zero_percent: number | null;
  seasonality: number | null;
  volatility: number | null;
  outliers: number;
  inactive_months: number;
}

export interface GuideHistoryPoint {
  coverage: string;
  actual: string | number | null;
}

export function guideHistoryPath(start: string | null, end: string | null, dataset: string, scope: string, entity: string) {
  if (!start || !end) return null;
  const [year, month] = end.split("-").map(Number);
  const nextYear = String(year + Number(month === 12)).padStart(4, "0");
  const nextMonth = String(month === 12 ? 1 : month + 1).padStart(2, "0");
  const range = new URLSearchParams({ start: start + "-01", end: nextYear + "-" + nextMonth + "-01", scope, target: "revenue" });
  if (entity) range.set("entity_id", entity);
  return "/datasets/" + encodeURIComponent(dataset) + "/sales?" + range;
}

const number = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 2 });
const percent = new Intl.NumberFormat("tr-TR", { style: "percent", maximumFractionDigits: 0 });
const mean = (values: number[]) => values.reduce((sum, value) => sum + value, 0) / values.length;

function movement(values: number[]) {
  const center = (values.length - 1) / 2;
  const average = mean(values);
  let covariance = 0, timeVariance = 0, salesVariance = 0;
  for (const [index, value] of values.entries()) {
    const time = index - center;
    const sales = value - average;
    covariance += time * sales;
    timeVariance += time ** 2;
    salesVariance += sales ** 2;
  }
  return {
    slope: covariance / timeVariance,
    fit: salesVariance > 0 ? covariance ** 2 / (timeVariance * salesVariance) : 0,
    change: average > 0 ? (covariance / timeVariance) * (values.length - 1) / average : 0,
  };
}

function historySignals(points: GuideHistoryPoint[] | undefined, expectedMonths: number) {
  if (!points || expectedMonths < 12 || points.length !== expectedMonths) return {};
  if (points.some(p => p.coverage !== "complete" || p.actual === null || !Number.isFinite(Number(p.actual)))) return {};
  const sales = points.map(p => Number(p.actual));
  const full = movement(sales);
  const recent = movement(sales.slice(-6));
  const earlier = movement(sales.slice(0, -6));
  const latestThree = sales.slice(-3);
  const recentMean = mean(latestThree);
  const priorMean = mean(sales.slice(-6, -3));
  const recentSpread = recentMean > 0 ? (Math.max(...latestThree) - Math.min(...latestThree)) / recentMean : null;
  const latest = sales[sales.length - 1];
  const previousTwo = sales.slice(-3, -1);
  const previousTwoMean = mean(previousTwo);
  const lastGap = previousTwoMean > 0 ? (latest - previousTwoMean) / previousTwoMean : null;
  return {
    fullTrend: full.fit >= 0.5 && Math.abs(full.change) >= 0.15
      ? `Tüm geçmişte doğrusal uyum R² = ${number.format(full.fit)}. Tahmini toplam değişim ${percent.format(full.change)}.` : null,
    recentTrend: recent.fit >= 0.55 && Math.abs(recent.change) >= 0.12
      ? `Son 6 ayda doğrusal uyum R² = ${number.format(recent.fit)}. Tahmini değişim ${percent.format(recent.change)}.` : null,
    reversal: recent.fit >= 0.5 && earlier.fit >= 0.5 && Math.abs(recent.change) >= 0.12
      && Math.abs(earlier.change) >= 0.15 && Math.sign(recent.slope) !== Math.sign(earlier.slope)
      ? "Son 6 ayın eğimi, önceki dönemin belirgin eğiminin ters yönünde." : null,
    recentStable: recentSpread !== null && recentSpread <= 0.15
      ? `Son 3 ayın en yüksek ve en düşük cirosu arasındaki fark, üç aylık ortalamanın ${percent.format(recentSpread)} kadarı.` : null,
    recentShift: recentSpread !== null && recentSpread <= 0.15 && priorMean > 0 && Math.abs(recentMean / priorMean - 1) >= 0.2
      ? `Son 3 ay kendi içinde benzer. Ortalama ciro, önceki 3 aya göre ${percent.format(recentMean / priorMean - 1)} değişmiş.` : null,
    lastJump: lastGap !== null && Math.abs(lastGap) >= 0.3
      && (Math.max(...previousTwo) - Math.min(...previousTwo)) / previousTwoMean <= 0.15
      ? `Son ayın cirosu, birbirine yakın önceki iki ayın ortalamasından ${percent.format(Math.abs(lastGap))} ${lastGap > 0 ? "yüksek" : "düşük"}.` : null,
  };
}

export function modelGuideSignals(profile: ModelGuideProfile, points?: GuideHistoryPoint[]) {
  const { volatility, seasonality, zero_percent: zeros, months, inactive_months: inactive, outliers } = profile;
  return {
    ...historySignals(points, months),
    stable: typeof volatility === "number" && volatility <= 0.3 ? `Düşük oynaklık (CV ${number.format(volatility)}).` : null,
    volatile: typeof volatility === "number" && volatility > 1 ? `Yüksek oynaklık (CV ${number.format(volatility)}).` : null,
    seasonal: typeof seasonality === "number" && seasonality >= 0.6
      ? `Aynı ayların yıllık korelasyonu ${number.format(seasonality)}.` : null,
    weakSeasonality: typeof seasonality === "number" && seasonality <= 0.2
      ? `Aynı ayların yıllık korelasyonu zayıf (r = ${number.format(seasonality)}).` : null,
    sparse: typeof zeros === "number" && zeros >= 20 ? `Ayların %${number.format(zeros)}’inde satış yok.` : null,
    regular: months >= 12 && zeros === 0 ? "Her ay satış var." : null,
    inactive: inactive >= 3 ? `Son ${inactive} ayda satış yok.` : null,
    outliers: outliers > 0 ? `Seri profilinde ${outliers} aykırı ay var.` : null,
    longHistory: months >= 36 ? `${months} aylık kesintisiz geçmiş var.` : null,
    shortHistory: months < 24 ? `Yalnızca ${months} aylık kesintisiz geçmiş var.` : null,
  };
}
