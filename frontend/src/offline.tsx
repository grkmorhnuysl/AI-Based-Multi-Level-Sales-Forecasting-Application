import { createRoot } from "react-dom/client";
import { Deck, Questions } from "./routes/Presentation";
import "./styles.css";

createRoot(document.getElementById("root")!).render(
  <main className="offline-cover">
    <span className="deck-topic">Bitirme projesi · Çevrimdışı sunum</span>
    <h1>Çok düzeyli satış tahmini</h1>
    <p>Geçmiş satışlardan 12 aylık ciro tahminine. Yedi adımda yöntem, doğrulama ve Iowa araştırma sonuçları.</p>
    <Deck offline />
    <Questions />
  </main>
);
