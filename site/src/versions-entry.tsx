import { StrictMode } from "react";
import { createRoot, hydrateRoot } from "react-dom/client";

import { VersionsApp } from "./versions-app";

const rootEl = document.getElementById("versions-root");
if (rootEl) {
  const node = (
    <StrictMode>
      <VersionsApp />
    </StrictMode>
  );
  if (rootEl.hasChildNodes()) {
    hydrateRoot(rootEl, node);
  } else {
    createRoot(rootEl).render(node);
  }
}
