import { Forecast, History, Overview, SavedForecastsPage, Training, Upload } from "./CompanyPages";
import { Evaluation } from "./Evaluation";
import { Iowa, IowaNavigation } from "./Iowa";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, Route, Routes, useSearchParams } from "react-router";

const pages = [
  { path: "/", title: "Genel Bakış" },
  { path: "/upload", title: "Veri Yükleme" },
  { path: "/history", title: "Satış Geçmişi" },
  { path: "/training", title: "Model Eğitimi" },
  { path: "/evaluation", title: "Değerlendirme" },
  { path: "/forecast", title: "Tahmin Gezgini" },
  { path: "/saved-forecasts", title: "Kayıtlı Tahminler" },
];

function Layout() {
  const [params] = useSearchParams();
  const linkedDataset = params.get("dataset");
  const [selectedDataset, selectDataset] = useState<string | null>(linkedDataset);
  const dataset = linkedDataset ?? selectedDataset;
  useEffect(() => {
    if (linkedDataset) selectDataset(linkedDataset);
  }, [linkedDataset]);
  const search = dataset ? "?" + new URLSearchParams({ dataset }) : "";
  const datasetPages = ["/history", "/training", "/forecast", "/saved-forecasts"];
  return (
    <>
      <a className="skip-link" href="#main-content">Ana içeriğe geç</a>
      <header>
        <Link className="brand" to="/">Satış Tahmini</Link>
        <nav aria-label="Ana menü">
          {pages.map(({ path, title }) => (
            <NavLink key={path} to={path + (datasetPages.includes(path) ? search : "")} end>{title}</NavLink>
          ))}
          <IowaNavigation />
        </nav>
        <p className="active-dataset">
          <strong>Aktif veri kümesi</strong>{" "}
          {dataset ? <Link to={"/history" + search}>{dataset}</Link> : "Seçilmedi"}
        </p>
      </header>
      <main id="main-content" tabIndex={-1}>
        <Outlet context={{ dataset, selectDataset }} />
      </main>
    </>
  );
}

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Overview />} />
        <Route path="/upload" element={<Upload />} />
        <Route path="/history" element={<History />} />
        <Route path="/training" element={<Training />} />
        <Route path="/training/:id" element={<Training />} />
        <Route path="/forecast" element={<Forecast />} />
        <Route path="/forecast/:id" element={<Forecast />} />
        <Route path="/saved-forecasts" element={<SavedForecastsPage />} />
        <Route path="/evaluation" element={<Evaluation />} />
        <Route path="/iowa" element={<Iowa />} />
        <Route path="*" element={<h1>Sayfa bulunamadı</h1>} />
      </Route>
    </Routes>
  );
}
