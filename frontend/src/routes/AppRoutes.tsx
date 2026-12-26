/** Layout, URL üzerindeki dataset ile etkin veri seçimini birleştirir. Gate girişten sonra sayfaları açar. */
import { GuideEnabled } from "./GuideHint";
import { PresentationGuide, usePresentation } from "./Presentation";
import { History, Overview, Upload } from "./SalesData";
import { Training } from "./Training";
import { Forecast, SavedForecastsPage } from "./Forecast";
import { Evaluation } from "./Evaluation";
import { Day21Revenue } from "./Day21Revenue";
import { ForecastGuide } from "./ForecastGuide";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, Route, Routes, useLocation, useSearchParams } from "react-router";

import { Gate, Account } from "./Account";
import { Lab } from "./Lab";

// BÖLÜM | MENÜ VE SAYFA DÜZENİ
// Layout, menüyü sayfalar arasında ortak tutar.
// Outlet, seçilen ekranı açar ve etkin veri setini o ekrana aktarır.
function Layout() {
  const presentation = usePresentation();
  const [params] = useSearchParams();
  const { pathname } = useLocation();
  const linkedDataset = params.get("dataset");
  const [selectedDataset, setSelectedDataset] = useState<string | null>(linkedDataset);
  const [datasetLabels, setDatasetLabels] = useState<Record<string, string>>({});
  const dataset = linkedDataset ?? selectedDataset;
  const datasetLabel = dataset ? datasetLabels[dataset] ?? "Seçili veri seti" : null;
  function selectDataset(id: string, name?: string) {
    setSelectedDataset(id);
    if (name) setDatasetLabels((labels) => ({ ...labels, [id]: name }));
  }
  useEffect(() => {
    if (linkedDataset) setSelectedDataset(linkedDataset);
  }, [linkedDataset]);
  const search = dataset ? "?" + new URLSearchParams({ dataset }) : "";
  const forecasting = pathname.startsWith("/training") || pathname.startsWith("/forecast") || pathname === "/day21-revenue";
  return (
    <>
      <a className="skip-link" href="#main-content">Ana içeriğe geç</a>
      <header>
        <Link className="brand" to="/">Satış Tahmini</Link>
        <nav aria-label="Ana menü">
          <NavLink to="/" end>Veri seç</NavLink>
          <NavLink to={"/history" + search}>Satış geçmişi</NavLink>
          <Link to={"/forecast-guide" + search} aria-current={forecasting ? "page" : undefined}>Tahmin oluştur</Link>
        </nav>
        <details className="workspace-menu" key={pathname}>
          <summary>Diğer işlemler</summary>
          <div>
            <Link to={"/saved-forecasts" + search}>Kayıtlı tahminler</Link>
            <Link to="/evaluation">Model değerlendirmesi</Link>
          </div>
        </details>
        {datasetLabel && <p className="active-dataset">
          <Link to={"/history" + search}>{datasetLabel}</Link>
        </p>}
        <Account />
      </header>
      <div className={presentation.active ? "presentation-layout" : undefined}>
        <main id="main-content" tabIndex={-1}>
          <GuideEnabled.Provider value={presentation.active}>
            <Outlet context={{ dataset, datasetLabel, selectDataset }} />
          </GuideEnabled.Provider>
        </main>
        {presentation.active && <PresentationGuide key={pathname} path={pathname} close={presentation.toggle} />}
      </div>
    </>
  );
}

// BÖLÜM | SAYFA ADRESLERİ
// Routes, tarayıcı adresini path ile eşleştirir.
// Örneğin /training/:id, Training ekranında id ile belirtilen işi açar.
export function AppRoutes() {
  return (
    <Gate><Routes>
      <Route element={<Layout />}>
        <Route path="/synthetic" element={<Lab />} />
        <Route index element={<Overview />} />
        <Route path="/upload" element={<Upload />} />
        <Route path="/history" element={<History />} />
        <Route path="/training" element={<Training />} />
        <Route path="/training/:id" element={<Training />} />
        <Route path="/forecast-guide" element={<ForecastGuide />} />
        <Route path="/forecast" element={<Forecast />} />
        <Route path="/forecast/:id" element={<Forecast />} />
        <Route path="/day21-revenue" element={<Day21Revenue />} />
        <Route path="/saved-forecasts" element={<SavedForecastsPage />} />
        <Route path="/evaluation" element={<Evaluation />} />
        <Route path="*" element={<h1>Sayfa bulunamadı</h1>} />
      </Route>
    </Routes></Gate>
  );
}
