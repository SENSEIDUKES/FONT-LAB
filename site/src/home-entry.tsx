import { StrictMode } from "react";
import { createRoot, hydrateRoot } from "react-dom/client";

import { HomeApp } from "./home-app";

const rootEl = document.getElementById("fontlab-root");
if (rootEl) {
  const sansVersion = rootEl.dataset.sansVersion || "0.43";
  const node = (
    <StrictMode>
      <HomeApp sansVersion={sansVersion} />
    </StrictMode>
  );
  if (rootEl.hasChildNodes()) {
    hydrateRoot(rootEl, node);
  } else {
    createRoot(rootEl).render(node);
  }
}
