import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";
import { AppRoutes } from "./routes/AppRoutes";
import "./styles.css";

// BÖLÜM | UYGULAMA BAŞLANGICI
// React, uygulamayı index.html içindeki root alanına bağlar.
// BrowserRouter adresi izler, AppRoutes uygun ekranı seçer.
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  </StrictMode>
);
