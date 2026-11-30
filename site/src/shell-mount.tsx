import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { attachOverlayScrollbar } from "@seihouse/ui";

import { FontLabBottomDock, FontLabHeaderBar, type FontLabNavId } from "./fontlab-shell";
import { useFontLabTheme } from "./theme";

type SyncMode = "body-dark" | "body-day" | "page-theme" | undefined;

function MountedHeader({
  baseHref,
  contextLabel,
  backHref,
  backLabel,
  syncMode,
  showTheme,
}: {
  baseHref: string;
  contextLabel?: string;
  backHref?: string;
  backLabel?: string;
  syncMode: SyncMode;
  showTheme: boolean;
}) {
  const { theme, toggleTheme } = useFontLabTheme(syncMode);
  return (
    <FontLabHeaderBar
      baseHref={baseHref}
      contextLabel={contextLabel}
      backHref={backHref}
      backLabel={backLabel}
      theme={theme}
      onToggleTheme={showTheme ? toggleTheme : undefined}
    />
  );
}

function mountFontLabShell() {
  const shell = document.querySelector<HTMLElement>('[data-slot="app-shell"][data-fontlab-shell]');
  if (!shell) return;

  const baseHref = shell.dataset.base || "./";
  const activeNav = (shell.dataset.active || "lab") as FontLabNavId;
  const contextLabel = shell.dataset.context || undefined;
  const backHref = shell.dataset.backHref || undefined;
  const backLabel = shell.dataset.backLabel || undefined;
  const themeModeRaw = shell.dataset.themeMode || "home";
  const showTheme = themeModeRaw !== "none";
  const syncMode: SyncMode =
    themeModeRaw === "body-dark"
      ? "body-dark"
      : themeModeRaw === "body-day"
        ? "body-day"
        : themeModeRaw === "page-theme"
          ? "page-theme"
          : undefined;

  const headerSlot = shell.querySelector<HTMLElement>('[data-slot="app-shell-header"]');
  if (headerSlot) {
    createRoot(headerSlot).render(
      <StrictMode>
        <MountedHeader
          baseHref={baseHref}
          contextLabel={contextLabel}
          backHref={backHref}
          backLabel={backLabel}
          syncMode={syncMode}
          showTheme={showTheme}
        />
      </StrictMode>,
    );
  }

  const footerSlot = shell.querySelector<HTMLElement>('[data-slot="app-shell-footer"]');
  if (footerSlot) {
    createRoot(footerSlot).render(
      <StrictMode>
        <FontLabBottomDock activeNav={activeNav} baseHref={baseHref} />
      </StrictMode>,
    );
  }

  const mainSlot = shell.querySelector<HTMLElement>('[data-slot="app-shell-main"]');
  if (mainSlot) {
    attachOverlayScrollbar(mainSlot, {});
  }
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", mountFontLabShell, { once: true });
} else {
  mountFontLabShell();
}
