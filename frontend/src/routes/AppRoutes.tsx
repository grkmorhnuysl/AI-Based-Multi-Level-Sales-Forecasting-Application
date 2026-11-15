import { Link, NavLink, Outlet, Route, Routes } from "react-router";

const pages = [
  { path: "/", title: "Genel Bakış" },
  { path: "/upload", title: "Veri Yükleme" },
  { path: "/history", title: "Satış Geçmişi" },
  { path: "/training", title: "Model Eğitimi" },
  { path: "/evaluation", title: "Değerlendirme" },
  { path: "/forecast", title: "Tahmin" },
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
        {pages.map(({ path, title }) => (
          <Route key={path} path={path} element={<h1>{title}</h1>} />
        ))}
        <Route path="*" element={<h1>Sayfa bulunamadı</h1>} />
      </Route>
    </Routes>
  );
}
