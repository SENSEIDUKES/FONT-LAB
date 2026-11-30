import { useCallback, useEffect, useState } from "react";

export type FontLabTheme = "night" | "day";

export const THEME_STORAGE_KEY = "seihouse.home.theme";

export function readStoredTheme(): FontLabTheme {
  if (typeof window === "undefined") return "night";
  try {
    return window.localStorage.getItem(THEME_STORAGE_KEY) === "day" ? "day" : "night";
  } catch {
    return "night";
  }
}

export function applyDocumentTheme(theme: FontLabTheme, syncBodyClass?: "body-dark" | "body-day" | "page-theme") {
  if (typeof document === "undefined") return;
  const isDay = theme === "day";
  document.documentElement.dataset.theme = isDay ? "day" : "night";

  if (syncBodyClass === "body-dark") {
    document.body.classList.toggle("dark", !isDay);
  } else if (syncBodyClass === "body-day") {
    document.body.classList.toggle("day", isDay);
  } else if (syncBodyClass === "page-theme") {
    document.documentElement.dataset.pageTheme = isDay ? "day" : "night";
  }

  const metaScheme = document.querySelector<HTMLMetaElement>('meta[name="color-scheme"]');
  if (metaScheme) metaScheme.content = isDay ? "light" : "dark";

  const metaTheme = document.querySelector<HTMLMetaElement>('meta[name="theme-color"]');
  if (metaTheme) metaTheme.content = isDay ? "#f5f4ec" : "#0f1311";
}

export function writeStoredTheme(theme: FontLabTheme) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  } catch {
    /* Storage is optional */
  }
}

export function useFontLabTheme(syncBodyClass?: "body-dark" | "body-day" | "page-theme") {
  const [theme, setThemeState] = useState<FontLabTheme>("night");

  useEffect(() => {
    const initial = readStoredTheme();
    setThemeState(initial);
    applyDocumentTheme(initial, syncBodyClass);

    const onStorage = (event: StorageEvent) => {
      if (event.key === THEME_STORAGE_KEY) {
        const next: FontLabTheme = event.newValue === "day" ? "day" : "night";
        setThemeState(next);
        applyDocumentTheme(next, syncBodyClass);
      }
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, [syncBodyClass]);

  const setTheme = useCallback(
    (next: FontLabTheme) => {
      setThemeState(next);
      applyDocumentTheme(next, syncBodyClass);
      writeStoredTheme(next);
      window.dispatchEvent(new CustomEvent("fontlab:theme", { detail: next }));
    },
    [syncBodyClass],
  );

  const toggleTheme = useCallback(() => {
    setTheme(theme === "day" ? "night" : "day");
  }, [theme, setTheme]);

  return { theme, isDay: theme === "day", setTheme, toggleTheme };
}
