import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource/anek-latin/400.css";
import "@fontsource/anek-latin/500.css";
import "@fontsource/anek-latin/600.css";
import "@fontsource/anek-devanagari/400.css";
import "@fontsource/anek-devanagari/500.css";
import "@fontsource/anek-devanagari/600.css";
import "@fontsource/anek-telugu/400.css";
import "@fontsource/anek-telugu/500.css";
import "@fontsource/anek-telugu/600.css";
import "./tokens.css";
import "./styles.css";
import { App } from "./App";

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {
      // Service worker registration is optional in non-HTTPS dev environments.
    });
  });
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
