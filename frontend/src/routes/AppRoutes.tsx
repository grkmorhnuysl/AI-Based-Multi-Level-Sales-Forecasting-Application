import { Forecast, History, Overview, Training, Upload } from "./CompanyPages";
import { Evaluation } from "./Evaluation";
import { Link, NavLink, Outlet, Route, Routes } from "react-router";

const pages = [
  { path: "/", title: "Genel Bakış" },
  { path: "/upload", title: "Veri Yükleme" },
  { path: "/history", title: "Satış Geçmişi" },
  { path: "/training", title: "Model Eğitimi" },
  { path: "/evaluation", title: "Değerlendirme" },
  { path: "/forecast", title: "Tahmin Gezgini" },
];

function Layout() {
  return (
    <>
      <header>
        <Link className="brand" to="/">Satış Tahmini</Link>
        <nav aria-label="Ana menü">
          {pages.map(({ path, title }) => (
            <NavLink key={path} to={path} end>{title}</NavLink>
          ))}
        </nav>
      </header>
      <main>
        <Outlet />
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
        <Route path="/evaluation" element={<Evaluation />} />
        <Route path="*" element={<h1>Sayfa bulunamadı</h1>} />
      </Route>
    </Routes>
  );
}
