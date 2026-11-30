import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ArrowUpRight, Download as DownloadIcon, FileText } from "lucide-react";
import {
  SEIBadge,
  SEIButton,
  SEICard,
  SEIDisclosure,
  SEIFilterChip,
  SEISegmentedControl,
  SEISelect,
  SEISlider,
  cn,
  seiButtonVariants,
} from "@seihouse/ui";

import { FontLabShell, type FontLabNavId } from "./fontlab-shell";
import { useFontLabTheme } from "./theme";

type FontSubtab = "normal" | "title" | "special";
type NormalFamily = "sans" | "noto";
type DisplayCut = "soft" | "edge" | "ink" | "wide";
type ElementalPreset = "lightning" | "water" | "celestial" | "fire";
type DownloadSubtab = "current" | "legacy";
type DownloadFont = "sans" | "noto" | "display";
type DownloadFormat = "otf" | "woff2" | "docs";

interface VersionFace {
  path: string;
  styleName?: string;
  cut?: string;
  weight?: number;
  style?: string;
  night?: boolean;
  bytes?: number;
}

interface VersionEntry {
  version: string;
  current?: boolean;
  shortTitle?: string;
  label?: string;
  date?: string;
  capabilities?: { weights: number[]; italic: boolean; nightWeights?: number[] };
  faces: VersionFace[];
}

interface VersionsManifest {
  tracks: Record<
    DownloadFont,
    {
      currentVersion: string;
      versions: VersionEntry[];
    }
  >;
}

const DISPLAY_CUTS: Record<DisplayCut, { family: string; name: string; note: string }> = {
  soft: { family: "DisplaySoft", name: "Soft", note: "Rounded strokes · lyrical covers" },
  edge: { family: "DisplayEdge", name: "Edge", note: "Crisp flat terminals · sharp titles" },
  ink: { family: "DisplayInk", name: "Ink", note: "Calligraphic contrast · expressive marks" },
  wide: { family: "DisplayWide", name: "Wide", note: "Expansive proportions · wide headers" },
};

const ELEMENTAL_PRESETS: Record<ElementalPreset, { kicker: string; word: string }> = {
  lightning: { kicker: "LIGHTNING · STORMWRIT", word: "Stormwrit" },
  water: { kicker: "WATER · TIDECALLER", word: "Tidecaller" },
  celestial: { kicker: "CELESTIAL · TRUE NORTH", word: "True North" },
  fire: { kicker: "FIRE · EMBERBLADE", word: "Emberblade" },
};

const SANS_WEIGHTS = [
  { value: "300", label: "Light" },
  { value: "400", label: "Regular" },
  { value: "500", label: "Medium" },
  { value: "600", label: "SemiBold" },
  { value: "700", label: "Bold" },
] as const;

const SANS_STD_FACES = [
  ["Light", "Light"],
  ["Light Italic", "LightItalic"],
  ["Regular", "Regular"],
  ["Italic", "Italic"],
  ["Medium", "Medium"],
  ["Medium Italic", "MediumItalic"],
  ["SemiBold", "SemiBold"],
  ["SemiBold Italic", "SemiBoldItalic"],
  ["Bold", "Bold"],
  ["Bold Italic", "BoldItalic"],
] as const;

const SANS_NIGHT_FACES = [
  ["Light Night", "LightNight"],
  ["Light Italic Night", "LightItalicNight"],
  ["Regular Night", "RegularNight"],
  ["Italic Night", "ItalicNight"],
  ["Medium Night", "MediumNight"],
  ["Medium Italic Night", "MediumItalicNight"],
] as const;

const NOTO_NIGHT_FACES = [
  ...SANS_NIGHT_FACES,
  ["SemiBold Night", "SemiBoldNight"],
  ["SemiBold Italic Night", "SemiBoldItalicNight"],
] as const;

const DISPLAY_FILES = [
  ["Soft", "soft", "SEIHouseDisplay-Soft"],
  ["Edge", "edge", "SEIHouseDisplay-Edge"],
  ["Ink", "ink", "SEIHouseDisplay-Ink"],
  ["Wide", "wide", "SEIHouseDisplay-Wide"],
] as const;

const TRACK_META: Record<
  DownloadFont,
  { label: string; accent: string; pillClass: string; fallbackLegacy: number }
> = {
  sans: {
    label: "SEIHouse Sans",
    accent: "var(--fl-sans)",
    pillClass: "fl-pill--sans",
    fallbackLegacy: 17,
  },
  noto: {
    label: "SEIHouse Noto",
    accent: "var(--fl-noto)",
    pillClass: "fl-pill--noto",
    fallbackLegacy: 4,
  },
  display: {
    label: "SEIHouse Display",
    accent: "var(--fl-display)",
    pillClass: "fl-pill--display",
    fallbackLegacy: 7,
  },
};

function formatFaceLabel(face: VersionFace): string {
  const raw = face.styleName || face.path.split("/").pop()?.replace(/\.woff2$/i, "") || "Font";
  return raw.replace(/([a-z])([A-Z])/g, "$1 $2");
}

function formatBytes(bytes?: number): string {
  if (!Number.isFinite(bytes) || !bytes || bytes <= 0) return "";
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

export interface HomeAppProps {
  sansVersion: string;
}

export function HomeApp({ sansVersion }: HomeAppProps) {
  const { theme, isDay, toggleTheme } = useFontLabTheme();
  const mainRef = useRef<HTMLElement>(null);

  const [activeView, setActiveView] = useState<FontLabNavId>("fonts");
  const [fontTab, setFontTab] = useState<FontSubtab>("normal");
  const [normalFamily, setNormalFamily] = useState<NormalFamily>("sans");

  const [dlFont, setDlFont] = useState<DownloadFont>("sans");
  const [dlTab, setDlTab] = useState<DownloadSubtab>("current");
  const [dlFormat, setDlFormat] = useState<DownloadFormat>("otf");

  // Sans specimen state
  const [sansText, setSansText] = useState(
    "The mountain was still asleep when Mei opened the gate.\n“Lian,” Iñés said—1,234.56 · One more chapter?",
  );
  const [sansWeight, setSansWeight] = useState("400");
  const [sansSize, setSansSize] = useState(21);
  const [sansItalic, setSansItalic] = useState(false);
  const [sansCompare, setSansCompare] = useState("");
  const [compareState, setCompareState] = useState<{
    family: string;
    weight: number;
    italic: boolean;
    label: string;
    note: string;
    href: string;
  } | null>(null);

  // Noto specimen state
  const [notoText, setNotoText] = useState(
    "A familiar warmth. The morning light settled gently over the quiet library.",
  );
  const [notoWeight, setNotoWeight] = useState("400");
  const [notoSize, setNotoSize] = useState(20);
  const [notoItalic, setNotoItalic] = useState(false);

  // Display specimen state
  const [displayCut, setDisplayCut] = useState<DisplayCut>("edge");
  const [displaySize, setDisplaySize] = useState(34);
  const [displayCaps, setDisplayCaps] = useState(false);
  const [displayText, setDisplayText] = useState("Make Your Mark.\nThe Nine Heavens");

  // Special state
  const [livingCut, setLivingCut] = useState<DisplayCut>("edge");
  const [elementalPreset, setElementalPreset] = useState<ElementalPreset>("lightning");

  // Versions manifest (shared by Quick Compare + Legacy downloads)
  const [manifest, setManifest] = useState<VersionsManifest | null>(null);
  const [manifestError, setManifestError] = useState(false);
  const [expandedLegacy, setExpandedLegacy] = useState<Record<string, boolean>>({});
  const manifestPromiseRef = useRef<Promise<VersionsManifest> | null>(null);
  const loadedFacesRef = useRef<Map<string, Promise<string>>>(new Map());

  const ensureManifest = useCallback(async (): Promise<VersionsManifest> => {
    if (manifest) return manifest;
    if (!manifestPromiseRef.current) {
      manifestPromiseRef.current = fetch("./site/versions.json")
        .then((res) => {
          if (!res.ok) throw new Error("manifest failed");
          return res.json() as Promise<VersionsManifest>;
        })
        .then((data) => {
          setManifest(data);
          setManifestError(false);
          return data;
        })
        .catch((err) => {
          manifestPromiseRef.current = null;
          setManifestError(true);
          throw err;
        });
    }
    return manifestPromiseRef.current;
  }, [manifest]);

  const scrollMainTop = useCallback(() => {
    if (mainRef.current) {
      mainRef.current.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
    }
  }, []);

  const syncHash = useCallback(
    (v: FontLabNavId, ft: FontSubtab, df: DownloadFont, dt: DownloadSubtab) => {
      if (typeof window === "undefined") return;
      let hash = `#${v}`;
      if (v === "fonts" && ft !== "normal") hash = `#fonts/${ft}`;
      else if (v === "download" && (df !== "sans" || dt !== "current")) hash = `#download/${df}/${dt}`;
      if (window.location.hash !== hash) {
        window.history.replaceState(null, "", hash);
      }
    },
    [],
  );

  // Route from URL hash on mount and hashchange
  useEffect(() => {
    const applyHash = () => {
      const raw = window.location.hash.replace(/^#/, "").trim().toLowerCase();
      if (!raw) {
        setActiveView("fonts");
        setFontTab("normal");
        setDlFont("sans");
        setDlTab("current");
        return;
      }
      if (raw === "reading-fonts") {
        setActiveView("fonts");
        setFontTab("normal");
        return;
      }
      if (raw === "title-engine") {
        setActiveView("fonts");
        setFontTab("title");
        return;
      }
      if (raw === "resources") {
        setDlFont("sans");
        setDlTab("current");
        setActiveView("download");
        return;
      }
      const parts = raw.split("/").filter(Boolean);
      const top = parts[0];
      if (top === "fonts") {
        setActiveView("fonts");
        const sub = parts[1];
        setFontTab(sub === "title" || sub === "special" ? sub : "normal");
      } else if (top === "lab") {
        setActiveView("lab");
      } else if (top === "download") {
        const p1 = parts[1];
        const p2 = parts[2];
        const nextFont: DownloadFont =
          p1 === "noto" || p1 === "display" || p1 === "sans" ? p1 : "sans";
        const nextTab: DownloadSubtab =
          p2 === "legacy" || p1 === "legacy" ? "legacy" : "current";
        setDlFont(nextFont);
        setDlTab(nextTab);
        setActiveView("download");
      }
    };
    applyHash();
    window.addEventListener("hashchange", applyHash);
    return () => window.removeEventListener("hashchange", applyHash);
  }, []);

  // Load manifest whenever Legacy download tab or Quick Compare is active
  useEffect(() => {
    if ((activeView === "download" && dlTab === "legacy") || sansCompare) {
      ensureManifest().catch(() => {});
    }
  }, [activeView, dlTab, sansCompare, ensureManifest]);

  // Historical face loading for Sans Quick Compare
  useEffect(() => {
    if (!sansCompare) {
      setCompareState(null);
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const data = await ensureManifest();
        if (cancelled) return;
        const entry = data.tracks.sans.versions.find((v) => v.version === sansCompare);
        if (!entry) return;
        const caps = entry.capabilities || { weights: [400], italic: false, nightWeights: [] };
        const resolvedWeight = caps.weights.includes(Number(sansWeight)) ? Number(sansWeight) : 400;
        const resolvedItalic = Boolean(sansItalic && caps.italic);
        const isNight = !isDay;
        const useNight = Boolean(isNight && (caps.nightWeights || []).includes(resolvedWeight));
        const styleStr = resolvedItalic ? "italic" : "normal";
        const faceObj =
          entry.faces.find(
            (f) => f.weight === resolvedWeight && f.style === styleStr && Boolean(f.night) === useNight,
          ) || entry.faces[0];

        const familyName = `ArchiveSans_${entry.version.replace(/[^a-zA-Z0-9]/g, "_")}_${useNight ? "N" : "D"}`;
        const cacheKey = `${familyName}:${faceObj.weight}:${faceObj.style}`;
        if (!loadedFacesRef.current.has(cacheKey) && typeof FontFace === "function") {
          const loader = (async () => {
            const ff = new FontFace(familyName, `url("./${faceObj.path}") format("woff2")`, {
              weight: String(faceObj.weight || 400),
              style: faceObj.style || "normal",
              display: "swap",
            });
            const loaded = await ff.load();
            document.fonts.add(loaded);
            return familyName;
          })();
          loadedFacesRef.current.set(cacheKey, loader);
        }
        if (loadedFacesRef.current.has(cacheKey)) {
          await loadedFacesRef.current.get(cacheKey);
        }
        if (cancelled) return;
        const notes = [entry.shortTitle || ""];
        if (resolvedWeight !== Number(sansWeight) || resolvedItalic !== sansItalic) {
          notes.push("Regular upright only.");
        } else if (isNight && ["300", "400", "500"].includes(sansWeight) && !useNight) {
          notes.push("Predates Night grade.");
        }
        setCompareState({
          family: `"${familyName}", sans-serif`,
          weight: resolvedWeight,
          italic: resolvedItalic,
          label: `${entry.version} · ${entry.shortTitle || ""}`,
          note: notes.filter(Boolean).join(" "),
          href: `./site/versions/index.html?track=sans&left=${encodeURIComponent(data.tracks.sans.currentVersion)}&right=${encodeURIComponent(sansCompare)}`,
        });
      } catch {
        if (!cancelled) {
          setCompareState({
            family: "sans-serif",
            weight: 400,
            italic: false,
            label: sansCompare,
            note: "Open Version Compare to inspect archived fonts.",
            href: `./site/versions/index.html?track=sans&right=${encodeURIComponent(sansCompare)}`,
          });
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [sansCompare, sansWeight, sansItalic, isDay, ensureManifest]);

  const handleSelectNav = (nav: FontLabNavId) => {
    setActiveView(nav);
    syncHash(nav, fontTab, dlFont, dlTab);
    scrollMainTop();
  };

  const handleBrandClick = () => {
    setFontTab("normal");
    setNormalFamily("sans");
    setActiveView("fonts");
    syncHash("fonts", "normal", dlFont, dlTab);
    scrollMainTop();
  };

  const handleFontTab = (next: FontSubtab) => {
    setFontTab(next);
    syncHash("fonts", next, dlFont, dlTab);
    scrollMainTop();
  };

  const handleJumpDownload = (font: DownloadFont) => {
    setDlFont(font);
    setDlTab("current");
    setActiveView("download");
    syncHash("download", fontTab, font, "current");
    scrollMainTop();
  };

  const sansHasNight = !isDay && ["300", "400", "500"].includes(sansWeight);
  const notoHasNight = !isDay && ["300", "400", "500", "600"].includes(notoWeight);
  const activeDisplayCut = DISPLAY_CUTS[displayCut];
  const activeElemental = ELEMENTAL_PRESETS[elementalPreset];
  const activeDlMeta = TRACK_META[dlFont];

  const legacyVersions = useMemo(() => {
    return (manifest?.tracks?.[dlFont]?.versions || []).filter((v) => !v.current);
  }, [manifest, dlFont]);

  const legacyCount = manifest
    ? legacyVersions.length
    : activeDlMeta.fallbackLegacy;

  const contextLabel =
    activeView === "fonts" ? "Fonts" : activeView === "lab" ? "Lab" : "Download";

  return (
    <FontLabShell
      activeNav={activeView}
      baseHref="./"
      contextLabel={contextLabel}
      theme={theme}
      onToggleTheme={toggleTheme}
      onBrandClick={handleBrandClick}
      onSelectNav={handleSelectNav}
    >
      <div className="mx-auto w-full max-w-[70rem] px-3 py-3 sm:px-6 sm:py-4">
        {/* ==============================================================
            VIEW 1: FONTS (Normal · Title · Special)
            ============================================================== */}
        <section
          id="view-fonts"
          data-view="fonts"
          aria-labelledby="fonts-heading"
          hidden={activeView !== "fonts"}
          className="space-y-3"
        >
          <h1 id="fonts-heading" className="sr-only">
            Fonts
          </h1>

          {/* Compact top bar: Category switcher (+ Normal family toggle on mobile) */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <SEISegmentedControl
              aria-label="Font categories"
              value={fontTab}
              onValueChange={handleFontTab}
              className="w-full sm:w-auto [&>button]:flex-1 sm:[&>button]:flex-none [&>button]:min-h-10"
              options={[
                { value: "normal", label: "Normal" },
                { value: "title", label: "Title" },
                { value: "special", label: "Special" },
              ]}
            />

            {fontTab === "normal" ? (
              <SEISegmentedControl
                aria-label="Reading font family"
                value={normalFamily}
                onValueChange={setNormalFamily}
                className="w-full lg:hidden [&>button]:flex-1 [&>button]:min-h-9 [&>button]:text-xs"
                options={[
                  { value: "sans", label: `SEIHouse Sans ${sansVersion}` },
                  { value: "noto", label: "SEIHouse Noto" },
                ]}
              />
            ) : null}
          </div>

          {/* SUB-CATEGORY: NORMAL (Sans & Noto) */}
          <div
            id="panel-fonts-normal"
            role="region"
            aria-label="Normal reading fonts"
            hidden={fontTab !== "normal"}
            className="grid grid-cols-1 gap-3 lg:grid-cols-2"
          >
            {/* SEIHouse Sans Card */}
            <SEICard
              as="article"
              padding="sm"
              accentColor="var(--fl-sans)"
              className={cn("gap-3", normalFamily !== "sans" && "hidden lg:flex")}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2">
                  <h2
                    className="truncate text-lg font-medium tracking-tight text-[var(--sh-text-primary)]"
                    style={{ fontFamily: "SEIReader, sans-serif" }}
                  >
                    SEIHouse Sans
                  </h2>
                  <SEIBadge size="sm" className="fl-pill--sans font-semibold" data-sans-version="">
                    {sansVersion}
                  </SEIBadge>
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  <a
                    href="./lab/index.html"
                    className={cn(
                      seiButtonVariants({ variant: "primary", size: "sm" }),
                      "h-8 min-h-8 px-2.5 text-xs fl-pill--sans",
                    )}
                  >
                    Lab <ArrowUpRight className="size-3.5" aria-hidden="true" />
                  </a>
                  <SEIButton
                    variant="secondary"
                    size="sm"
                    className="h-8 min-h-8 px-2.5 text-xs"
                    onClick={() => handleJumpDownload("sans")}
                  >
                    Get
                  </SEIButton>
                </div>
              </div>

              {/* Live editable specimen FIRST — immediately above the fold on mobile */}
              <div className="rounded-xl border border-[var(--sh-border)] bg-[var(--sh-field-surface)] p-3 space-y-2">
                <div className="flex items-center justify-between gap-2 text-[11px]">
                  <span className="font-semibold" style={{ color: "var(--fl-sans)" }}>
                    {`Current · SEIHouse Sans ${sansVersion}`}
                  </span>
                  <span className="text-[var(--sh-text-subtle)]">
                    {isDay ? "Day weight" : sansHasNight ? "Night grade" : "Day stroke"}
                  </span>
                </div>

                <label className="sr-only" htmlFor="specimen">
                  Editable SEIHouse Sans sample text
                </label>
                <textarea
                  id="specimen"
                  className="fl-specimen-area"
                  rows={4}
                  spellCheck={false}
                  value={sansText}
                  onChange={(e) => setSansText(e.target.value)}
                  style={{
                    fontFamily: `${sansHasNight ? '"SEIReader Night", SEIReader' : "SEIReader"}, sans-serif`,
                    fontSize: `${sansSize}px`,
                    fontWeight: Number(sansWeight),
                    fontStyle: sansItalic ? "italic" : "normal",
                  }}
                />

                {compareState ? (
                  <div className="rounded-lg border border-[var(--sh-border)] bg-[var(--sh-surface-elevated)] p-2.5 space-y-1.5">
                    <div className="flex items-center justify-between gap-2 text-[11px]">
                      <span className="truncate font-semibold text-[var(--sh-text-muted)]">
                        {compareState.label}
                      </span>
                      <a
                        href={compareState.href}
                        className="shrink-0 font-semibold hover:underline"
                        style={{ color: "var(--fl-sans)" }}
                      >
                        Archive →
                      </a>
                    </div>
                    <div
                      className="whitespace-pre-wrap break-words leading-snug text-[var(--sh-text-primary)]"
                      style={{
                        fontFamily: compareState.family,
                        fontSize: `${Math.max(14, Math.round(sansSize * 0.9))}px`,
                        fontWeight: compareState.weight,
                        fontStyle: compareState.italic ? "italic" : "normal",
                      }}
                    >
                      {sansText}
                    </div>
                    {compareState.note ? (
                      <p className="text-[11px] text-[var(--sh-text-subtle)]">{compareState.note}</p>
                    ) : null}
                  </div>
                ) : null}
              </div>

              {/* Compact 2-row controls */}
              <div className="space-y-2">
                <div className="grid grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] items-center gap-2">
                  <SEISelect
                    id="sans-weight"
                    size="compact"
                    aria-label="SEIHouse Sans weight"
                    value={sansWeight}
                    onChange={(e) => setSansWeight(e.target.value)}
                    className="h-9 sm:h-9 text-xs"
                  >
                    {SANS_WEIGHTS.map((w) => (
                      <option key={w.value} value={w.value}>
                        {w.label}
                      </option>
                    ))}
                  </SEISelect>

                  <SEIFilterChip
                    id="sans-italic"
                    label="Italic"
                    size="sm"
                    selected={sansItalic}
                    onSelectedChange={setSansItalic}
                    className="min-h-9 px-3 text-xs"
                  />

                  <SEISelect
                    id="sans-compare"
                    size="compact"
                    aria-label="Compare older Sans release"
                    value={sansCompare}
                    onChange={(e) => setSansCompare(e.target.value)}
                    className="h-9 sm:h-9 text-xs"
                  >
                    <option value="">Compare…</option>
                    <option value="0.42">vs 0.42</option>
                    <option value="0.41">vs 0.41</option>
                    <option value="0.40">vs 0.40</option>
                    <option value="0.39">vs 0.39</option>
                    <option value="0.34">vs 0.34</option>
                    <option value="0.27">vs 0.27</option>
                    <option value="0.6">vs 0.6</option>
                  </SEISelect>
                </div>

                <SEISlider
                  aria-label="SEIHouse Sans font size"
                  label={<span className="text-xs">Size (px)</span>}
                  showValue
                  minValue={14}
                  maxValue={44}
                  step={1}
                  value={sansSize}
                  onChange={setSansSize}
                  className="gap-0.5"
                />
              </div>
            </SEICard>

            {/* SEIHouse Noto Card */}
            <SEICard
              as="article"
              padding="sm"
              accentColor="var(--fl-noto)"
              className={cn("gap-3", normalFamily !== "noto" && "hidden lg:flex")}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2">
                  <h2
                    className="truncate text-lg font-medium tracking-tight text-[var(--sh-text-primary)]"
                    style={{ fontFamily: '"SEIHouseNotoBalanced", SEIReader, sans-serif' }}
                  >
                    SEIHouse Noto
                  </h2>
                  <SEIBadge size="sm" className="fl-pill--noto font-semibold">
                    Redraw 02
                  </SEIBadge>
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  <a
                    href="./noto/studies/redraw/index.html"
                    className={cn(
                      seiButtonVariants({ variant: "primary", size: "sm" }),
                      "h-8 min-h-8 px-2.5 text-xs fl-pill--noto",
                    )}
                  >
                    Workspace <ArrowUpRight className="size-3.5" aria-hidden="true" />
                  </a>
                  <SEIButton
                    variant="secondary"
                    size="sm"
                    className="h-8 min-h-8 px-2.5 text-xs"
                    onClick={() => handleJumpDownload("noto")}
                  >
                    Get
                  </SEIButton>
                </div>
              </div>

              <div className="rounded-xl border border-[var(--sh-border)] bg-[var(--sh-field-surface)] p-3 space-y-2">
                <div className="flex items-center justify-between gap-2 text-[11px]">
                  <span className="font-semibold" style={{ color: "var(--fl-noto)" }}>
                    Current · Redraw 02
                  </span>
                  <span className="text-[var(--sh-text-subtle)]">
                    {isDay ? "Day weight" : notoHasNight ? "Night grade" : "Day stroke"}
                  </span>
                </div>

                <label className="sr-only" htmlFor="noto-specimen">
                  Editable SEIHouse Noto sample text
                </label>
                <textarea
                  id="noto-specimen"
                  className="fl-specimen-area"
                  rows={3}
                  spellCheck={false}
                  value={notoText}
                  onChange={(e) => setNotoText(e.target.value)}
                  style={{
                    fontFamily: `${notoHasNight ? '"SEIHouseNotoNight", "SEIHouseNotoBalanced"' : '"SEIHouseNotoBalanced"'}, sans-serif`,
                    fontSize: `${notoSize}px`,
                    fontWeight: Number(notoWeight),
                    fontStyle: notoItalic ? "italic" : "normal",
                  }}
                />
              </div>

              <div className="space-y-2">
                <div className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-2">
                  <SEISelect
                    id="noto-weight"
                    size="compact"
                    aria-label="SEIHouse Noto weight"
                    value={notoWeight}
                    onChange={(e) => setNotoWeight(e.target.value)}
                    className="h-9 sm:h-9 text-xs"
                  >
                    {SANS_WEIGHTS.map((w) => (
                      <option key={w.value} value={w.value}>
                        {w.label}
                      </option>
                    ))}
                  </SEISelect>

                  <SEIFilterChip
                    id="noto-italic"
                    label="Italic"
                    size="sm"
                    selected={notoItalic}
                    onSelectedChange={setNotoItalic}
                    className="min-h-9 px-3 text-xs"
                  />
                </div>

                <SEISlider
                  aria-label="SEIHouse Noto font size"
                  label={<span className="text-xs">Size (px)</span>}
                  showValue
                  minValue={14}
                  maxValue={40}
                  step={1}
                  value={notoSize}
                  onChange={setNotoSize}
                  className="gap-0.5"
                />
              </div>
            </SEICard>
          </div>

          {/* SUB-CATEGORY: TITLE (SEIHouse Display) */}
          <div
            id="panel-fonts-title"
            role="region"
            aria-label="Title display fonts"
            hidden={fontTab !== "title"}
          >
            <SEICard as="article" padding="sm" accentColor="var(--fl-display)" className="gap-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2">
                  <h2
                    className="truncate text-lg font-medium tracking-tight text-[var(--sh-text-primary)]"
                    style={{ fontFamily: "SEIReader, sans-serif" }}
                  >
                    SEIHouse Display
                  </h2>
                  <SEIBadge size="sm" className="fl-pill--display font-semibold">
                    0.1
                  </SEIBadge>
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  <a
                    href="./display/lab/index.html"
                    className={cn(
                      seiButtonVariants({ variant: "primary", size: "sm" }),
                      "h-8 min-h-8 px-2.5 text-xs fl-pill--display",
                    )}
                  >
                    Lab <ArrowUpRight className="size-3.5" aria-hidden="true" />
                  </a>
                  <SEIButton
                    variant="secondary"
                    size="sm"
                    className="h-8 min-h-8 px-2.5 text-xs"
                    onClick={() => handleJumpDownload("display")}
                  >
                    Get
                  </SEIButton>
                </div>
              </div>

              <SEISegmentedControl
                aria-label="Choose a Display cut"
                value={displayCut}
                onValueChange={setDisplayCut}
                className="w-full sm:w-auto [&>button]:flex-1 sm:[&>button]:flex-none [&>button]:min-h-9 [&>button]:text-xs"
                options={[
                  { value: "soft", label: "Soft" },
                  { value: "edge", label: "Edge" },
                  { value: "ink", label: "Ink" },
                  { value: "wide", label: "Wide" },
                ]}
              />

              <div
                className="rounded-xl border bg-[var(--sh-field-surface)] p-3 space-y-1.5"
                style={{ borderColor: "var(--fl-display-border)" }}
              >
                <label className="sr-only" htmlFor="display-specimen">
                  Editable SEIHouse Display sample text
                </label>
                <textarea
                  id="display-specimen"
                  className="fl-specimen-area"
                  rows={3}
                  spellCheck={false}
                  value={displayText}
                  onChange={(e) => setDisplayText(e.target.value)}
                  style={{
                    fontFamily: `"${activeDisplayCut.family}", sans-serif`,
                    fontSize: `${displaySize}px`,
                    lineHeight: 1.12,
                    letterSpacing: "-0.015em",
                    textTransform: displayCaps ? "uppercase" : "none",
                    fontFeatureSettings: displayCaps ? '"cpsp" 1' : "normal",
                  }}
                />
                <p className="text-xs text-[var(--sh-text-muted)]">
                  <strong className="text-[var(--sh-text-primary)]">{activeDisplayCut.name}</strong>
                  {` · ${activeDisplayCut.note}`}
                </p>
              </div>

              <div className="grid grid-cols-[minmax(0,1fr)_auto] items-end gap-3">
                <SEISlider
                  aria-label="SEIHouse Display font size"
                  label={<span className="text-xs">Size (px)</span>}
                  showValue
                  minValue={24}
                  maxValue={72}
                  step={1}
                  value={displaySize}
                  onChange={setDisplaySize}
                  className="gap-0.5"
                />

                <SEIFilterChip
                  id="display-caps"
                  label="All caps"
                  size="sm"
                  selected={displayCaps}
                  onSelectedChange={setDisplayCaps}
                  className="min-h-9 px-3 text-xs"
                />
              </div>
            </SEICard>
          </div>

          {/* SUB-CATEGORY: SPECIAL (Living Titles + Elemental Title) */}
          <div
            id="panel-fonts-special"
            role="region"
            aria-label="Special title systems"
            hidden={fontTab !== "special"}
            className="grid grid-cols-1 gap-3 md:grid-cols-2"
          >
            {/* Living Titles */}
            <SEICard as="article" padding="sm" accentColor="var(--fl-display)" className="gap-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-semibold text-[var(--sh-text-primary)]">
                    Living Titles
                  </h2>
                  <SEIBadge size="sm" className="fl-pill--display font-semibold">
                    0.1.4
                  </SEIBadge>
                </div>
                <div className="flex items-center gap-1.5">
                  <a
                    href="./display/novel-expanded/index.html"
                    className={cn(
                      seiButtonVariants({ variant: "primary", size: "sm" }),
                      "h-8 min-h-8 px-2.5 text-xs fl-pill--display",
                    )}
                  >
                    Cover <ArrowUpRight className="size-3.5" aria-hidden="true" />
                  </a>
                  <a
                    href="./docs/proofs/display-step6/index.html"
                    className={cn(
                      seiButtonVariants({ variant: "secondary", size: "sm" }),
                      "h-8 min-h-8 px-2.5 text-xs",
                    )}
                  >
                    SVGs
                  </a>
                </div>
              </div>

              <div
                className="flex flex-col justify-between gap-3 rounded-xl border border-[var(--sh-border)] p-3.5"
                style={{
                  background:
                    "radial-gradient(ellipse 18rem 9rem at 20% 20%, rgba(215, 189, 250, 0.14), transparent 70%), var(--sh-surface-elevated)",
                }}
              >
                <p
                  className="fl-living-word text-3xl sm:text-4xl"
                  style={{ fontFamily: `"${DISPLAY_CUTS[livingCut].family}", sans-serif` }}
                >
                  The Nine Heavens
                </p>
                <div className="flex flex-wrap gap-1.5" role="group" aria-label="Living cut">
                  {(["soft", "edge", "ink", "wide"] as const).map((cut) => (
                    <SEIFilterChip
                      key={cut}
                      label={DISPLAY_CUTS[cut].name}
                      size="sm"
                      selected={livingCut === cut}
                      onSelectedChange={() => setLivingCut(cut)}
                      className="min-h-8 px-2.5 text-xs"
                    />
                  ))}
                </div>
              </div>
            </SEICard>

            {/* Elemental Title */}
            <SEICard as="article" padding="sm" accentColor="var(--fl-special)" className="gap-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-semibold text-[var(--sh-text-primary)]">
                    Elemental Title
                  </h2>
                  <SEIBadge size="sm" className="fl-pill--special font-semibold">
                    0.1.0
                  </SEIBadge>
                </div>
                <div className="flex items-center gap-1.5">
                  <a
                    href="./display/elemental/index.html"
                    className={cn(
                      seiButtonVariants({ variant: "primary", size: "sm" }),
                      "h-8 min-h-8 px-2.5 text-xs fl-pill--special",
                    )}
                  >
                    Lab <ArrowUpRight className="size-3.5" aria-hidden="true" />
                  </a>
                  <a
                    href="./docs/FAMILIAR-SIGNATURES.md"
                    download
                    className={cn(
                      seiButtonVariants({ variant: "secondary", size: "sm" }),
                      "h-8 min-h-8 px-2.5 text-xs",
                    )}
                  >
                    Brief
                  </a>
                </div>
              </div>

              <div
                className="fl-elemental-stage flex flex-col justify-between gap-3 rounded-xl border border-[var(--sh-border)] p-3.5"
                data-element={elementalPreset}
                style={{
                  background:
                    "radial-gradient(ellipse 20rem 9rem at 25% 25%, var(--el-glow, rgba(127, 216, 255, 0.2)), transparent 70%), var(--sh-surface-elevated)",
                }}
              >
                <div className="space-y-0.5">
                  <span className="block text-[10px] font-bold tracking-[0.14em] text-[var(--sh-text-subtle)]">
                    {activeElemental.kicker}
                  </span>
                  <p className="fl-elemental-word text-3xl sm:text-4xl">{activeElemental.word}</p>
                </div>
                <div className="flex flex-wrap gap-1.5" role="group" aria-label="Elemental preset">
                  {(["lightning", "water", "celestial", "fire"] as const).map((preset) => (
                    <SEIFilterChip
                      key={preset}
                      label={preset[0].toUpperCase() + preset.slice(1)}
                      size="sm"
                      selected={elementalPreset === preset}
                      onSelectedChange={() => setElementalPreset(preset)}
                      className="min-h-8 px-2.5 text-xs"
                    />
                  ))}
                </div>
              </div>
            </SEICard>
          </div>
        </section>

        {/* ==============================================================
            VIEW 2: LAB (Compact Typographic Workspace Cards)
            ============================================================== */}
        <section
          id="view-lab"
          data-view="lab"
          aria-labelledby="lab-heading"
          hidden={activeView !== "lab"}
          className="space-y-3"
        >
          <h1 id="lab-heading" className="sr-only">
            Lab
          </h1>

          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            {/* Reader Lab */}
            <SEICard as="article" padding="sm" accentColor="var(--fl-sans)" className="gap-2.5">
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <h2 className="text-base font-semibold text-[var(--sh-text-primary)]">
                      Reader Lab
                    </h2>
                    <SEIBadge size="sm" className="fl-pill--sans font-semibold" data-sans-version="">
                      {sansVersion}
                    </SEIBadge>
                  </div>
                  <p
                    className="mt-1 truncate text-xl text-[var(--sh-text-primary)]"
                    style={{ fontFamily: "SEIReader, sans-serif" }}
                    aria-hidden="true"
                  >
                    Aa Bb Gg · <em>Italic</em> · Ⓢ ☯ ⚡
                  </p>
                </div>
                <a
                  href="./lab/index.html"
                  className={cn(
                    seiButtonVariants({ variant: "primary", size: "sm" }),
                    "h-9 min-h-9 shrink-0 px-3 text-xs fl-pill--sans",
                  )}
                >
                  Open <ArrowUpRight className="size-3.5" aria-hidden="true" />
                </a>
              </div>
              <div className="flex flex-wrap gap-1.5 border-t border-[var(--sh-border)] pt-2">
                <a
                  href="./lab/reading-test.html"
                  className={cn(
                    seiButtonVariants({ variant: "ghost", size: "sm" }),
                    "h-8 min-h-8 px-2.5 text-xs",
                  )}
                >
                  3-Chapter Test ↗
                </a>
                <a
                  href="./lab/comparison.html"
                  className={cn(
                    seiButtonVariants({ variant: "ghost", size: "sm" }),
                    "h-8 min-h-8 px-2.5 text-xs",
                  )}
                >
                  148-Lang Compare ↗
                </a>
              </div>
            </SEICard>

            {/* Noto Workspace */}
            <SEICard as="article" padding="sm" accentColor="var(--fl-noto)" className="gap-2.5">
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <h2 className="text-base font-semibold text-[var(--sh-text-primary)]">
                      Noto Workspace
                    </h2>
                    <SEIBadge size="sm" className="fl-pill--noto font-semibold">
                      Redraw 02
                    </SEIBadge>
                  </div>
                  <p
                    className="mt-1 truncate text-xl text-[var(--sh-text-primary)]"
                    style={{ fontFamily: '"SEIHouseNotoBalanced", sans-serif' }}
                    aria-hidden="true"
                  >
                    Aa Ee Gg · <em>True Italic</em>
                  </p>
                </div>
                <a
                  href="./noto/studies/redraw/index.html"
                  className={cn(
                    seiButtonVariants({ variant: "primary", size: "sm" }),
                    "h-9 min-h-9 shrink-0 px-3 text-xs fl-pill--noto",
                  )}
                >
                  Open <ArrowUpRight className="size-3.5" aria-hidden="true" />
                </a>
              </div>
              <div className="flex flex-wrap gap-1.5 border-t border-[var(--sh-border)] pt-2">
                <a
                  href="./site/app-stress/index.html"
                  className={cn(
                    seiButtonVariants({ variant: "ghost", size: "sm" }),
                    "h-8 min-h-8 px-2.5 text-xs",
                  )}
                >
                  SEA &amp; SEN App Stress ↗
                </a>
              </div>
            </SEICard>

            {/* Display Lab */}
            <SEICard as="article" padding="sm" accentColor="var(--fl-display)" className="gap-2.5">
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <h2 className="text-base font-semibold text-[var(--sh-text-primary)]">
                      Display Lab
                    </h2>
                    <SEIBadge size="sm" className="fl-pill--display font-semibold">
                      0.1
                    </SEIBadge>
                  </div>
                  <p className="mt-1 flex items-baseline gap-2.5 truncate text-lg" aria-hidden="true">
                    <span style={{ fontFamily: '"DisplaySoft", sans-serif', color: "var(--fl-sans)" }}>
                      Soft
                    </span>
                    <span style={{ fontFamily: '"DisplayEdge", sans-serif' }}>Edge</span>
                    <span style={{ fontFamily: '"DisplayInk", sans-serif', color: "var(--fl-noto)" }}>
                      Ink
                    </span>
                    <span
                      style={{ fontFamily: '"DisplayWide", sans-serif', color: "var(--fl-display)" }}
                    >
                      Wide
                    </span>
                  </p>
                </div>
                <a
                  href="./display/lab/index.html"
                  className={cn(
                    seiButtonVariants({ variant: "primary", size: "sm" }),
                    "h-9 min-h-9 shrink-0 px-3 text-xs fl-pill--display",
                  )}
                >
                  Open <ArrowUpRight className="size-3.5" aria-hidden="true" />
                </a>
              </div>
              <div className="flex flex-wrap gap-1.5 border-t border-[var(--sh-border)] pt-2">
                <a
                  href="./site/display/index.html"
                  className={cn(
                    seiButtonVariants({ variant: "ghost", size: "sm" }),
                    "h-8 min-h-8 px-2.5 text-xs",
                  )}
                >
                  Cuts Gallery ↗
                </a>
                <a
                  href="./display/novel-expanded/index.html"
                  className={cn(
                    seiButtonVariants({ variant: "ghost", size: "sm" }),
                    "h-8 min-h-8 px-2.5 text-xs",
                  )}
                >
                  Cover Mock ↗
                </a>
              </div>
            </SEICard>

            {/* Elemental Title Lab */}
            <SEICard as="article" padding="sm" accentColor="var(--fl-special)" className="gap-2.5">
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <h2 className="text-base font-semibold text-[var(--sh-text-primary)]">
                      Elemental Lab
                    </h2>
                    <SEIBadge size="sm" className="fl-pill--special font-semibold">
                      0.1.0
                    </SEIBadge>
                  </div>
                  <p
                    className="mt-1 truncate text-xl"
                    style={{
                      fontFamily: '"DisplayEdge", sans-serif',
                      color: "var(--fl-special)",
                    }}
                    aria-hidden="true"
                  >
                    Stormwrit
                  </p>
                </div>
                <a
                  href="./display/elemental/index.html"
                  className={cn(
                    seiButtonVariants({ variant: "primary", size: "sm" }),
                    "h-9 min-h-9 shrink-0 px-3 text-xs fl-pill--special",
                  )}
                >
                  Open <ArrowUpRight className="size-3.5" aria-hidden="true" />
                </a>
              </div>
              <div className="flex items-center gap-1.5 border-t border-[var(--sh-border)] pt-2 text-xs text-[var(--sh-text-muted)]">
                <span>7 elements · Ranks · Quill signatures</span>
              </div>
            </SEICard>

            {/* Version Compare */}
            <SEICard
              as="article"
              padding="sm"
              accentColor="var(--sh-text-muted)"
              className="sm:col-span-2"
            >
              <div className="flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <h2 className="whitespace-nowrap text-base font-semibold text-[var(--sh-text-primary)]">
                      Version Compare
                    </h2>
                    <SEIBadge size="sm">31</SEIBadge>
                  </div>
                  <p
                    className="mt-0.5 text-sm text-[var(--sh-text-muted)]"
                    style={{ fontFamily: "SEIReader, sans-serif" }}
                  >
                    <span className="text-[var(--sh-text-subtle)]">0.6</span> →{" "}
                    <strong className="text-[var(--sh-text-primary)]">{sansVersion}</strong> · Sans,
                    Noto &amp; Display
                  </p>
                </div>
                <a
                  href="./site/versions/index.html"
                  className={cn(
                    seiButtonVariants({ variant: "secondary", size: "sm" }),
                    "h-9 min-h-9 shrink-0 px-3 text-xs",
                  )}
                >
                  Compare <ArrowUpRight className="size-3.5" aria-hidden="true" />
                </a>
              </div>
            </SEICard>
          </div>
        </section>

        {/* ==============================================================
            VIEW 3: DOWNLOAD (Family + Current/Legacy + Format Filter)
            ============================================================== */}
        <section
          id="view-download"
          data-view="download"
          aria-labelledby="download-heading"
          hidden={activeView !== "download"}
          className="space-y-3"
        >
          <h1 id="download-heading" className="sr-only">
            Download
          </h1>

          {/* Compact single-stack controls: Family + Current/Legacy */}
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <SEISegmentedControl
              aria-label="Select font family"
              value={dlFont}
              onValueChange={(next) => {
                setDlFont(next);
                syncHash("download", fontTab, next, dlTab);
              }}
              className="w-full sm:w-auto [&>button]:flex-1 sm:[&>button]:flex-none [&>button]:min-h-10"
              options={[
                { value: "sans", label: "Sans" },
                { value: "noto", label: "Noto" },
                { value: "display", label: "Display" },
              ]}
            />

            <SEISegmentedControl
              aria-label="Release type"
              value={dlTab}
              onValueChange={(next) => {
                setDlTab(next);
                syncHash("download", fontTab, dlFont, next);
              }}
              className="w-full sm:w-auto [&>button]:flex-1 sm:[&>button]:flex-none [&>button]:min-h-10"
              options={[
                { value: "current", label: "Current" },
                { value: "legacy", label: "Legacy", count: legacyCount },
              ]}
            />
          </div>

          {/* SUB-CATEGORY: CURRENT */}
          <div id="panel-dl-current" hidden={dlTab !== "current"} className="space-y-3">
            {/* Format chips */}
            <div className="flex items-center gap-1.5" role="group" aria-label="Download format">
              {(
                [
                  ["otf", "Desktop (.OTF)"],
                  ["woff2", "Web (.WOFF2)"],
                  ["docs", "CSS & Guides"],
                ] as const
              ).map(([fmt, label]) => (
                <SEIFilterChip
                  key={fmt}
                  label={label}
                  size="sm"
                  selected={dlFormat === fmt}
                  onSelectedChange={() => setDlFormat(fmt)}
                  className="min-h-8 px-3 text-xs"
                />
              ))}
            </div>

            {/* Current: SEIHouse Sans */}
            <SEICard
              padding="sm"
              accentColor="var(--fl-sans)"
              hidden={dlFont !== "sans"}
              className="gap-3"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-semibold text-[var(--sh-text-primary)]">
                    SEIHouse Sans
                  </h2>
                  <SEIBadge size="sm" className="fl-pill--sans font-semibold" data-sans-version="">
                    {sansVersion}
                  </SEIBadge>
                </div>
                <span className="text-xs text-[var(--sh-text-subtle)]">5 weights · Italics</span>
              </div>

              <div hidden={dlFormat !== "otf"} className="space-y-2.5">
                <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
                  {SANS_STD_FACES.map(([label, file]) => (
                    <a
                      key={file}
                      className={cn("fl-dl-pill", file === "Regular" && "fl-dl-pill--featured")}
                      href={`./fonts/SEIReader-${file}.otf`}
                      download
                    >
                      <span className="truncate">{label}</span>
                      <DownloadIcon className="size-3.5 shrink-0 opacity-60" aria-hidden="true" />
                    </a>
                  ))}
                </div>
                <SEIDisclosure heading="Night grades" meta="6 .otf" size="compact" headingLevel="none">
                  <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-3">
                    {SANS_NIGHT_FACES.map(([label, file]) => (
                      <a
                        key={file}
                        className="fl-dl-pill"
                        href={`./fonts/SEIReader-${file}.otf`}
                        download
                      >
                        <span className="truncate">{label}</span>
                        <DownloadIcon className="size-3.5 shrink-0 opacity-60" aria-hidden="true" />
                      </a>
                    ))}
                  </div>
                </SEIDisclosure>
              </div>

              <div hidden={dlFormat !== "woff2"} className="space-y-2.5">
                <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
                  {SANS_STD_FACES.map(([label, file]) => (
                    <a
                      key={file}
                      className={cn("fl-dl-pill", file === "Regular" && "fl-dl-pill--featured")}
                      href={`./fonts/SEIReader-${file}.woff2`}
                      download
                    >
                      <span className="truncate">{label}</span>
                      <DownloadIcon className="size-3.5 shrink-0 opacity-60" aria-hidden="true" />
                    </a>
                  ))}
                </div>
                <SEIDisclosure heading="Night grades" meta="6 .woff2" size="compact" headingLevel="none">
                  <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-3">
                    {SANS_NIGHT_FACES.map(([label, file]) => (
                      <a
                        key={file}
                        className="fl-dl-pill"
                        href={`./fonts/SEIReader-${file}.woff2`}
                        download
                      >
                        <span className="truncate">{label}</span>
                        <DownloadIcon className="size-3.5 shrink-0 opacity-60" aria-hidden="true" />
                      </a>
                    ))}
                  </div>
                </SEIDisclosure>
              </div>

              <div hidden={dlFormat !== "docs"} className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                <a className="fl-dl-pill" href="./fonts-sans.css" download>
                  <span>SEIHouse Sans CSS</span>
                  <span className="font-mono text-[11px] text-[var(--sh-text-subtle)]">fonts-sans.css ↓</span>
                </a>
                <a className="fl-dl-pill" href="./fonts-full.css" download>
                  <span>Full CSS + Night grades</span>
                  <span className="font-mono text-[11px] text-[var(--sh-text-subtle)]">fonts-full.css ↓</span>
                </a>
                <a className="fl-dl-pill" href="./docs/APP-INSTALL.md" download>
                  <span>App Install Guide</span>
                  <span className="font-mono text-[11px] text-[var(--sh-text-subtle)]">APP-INSTALL.md ↓</span>
                </a>
                <a className="fl-dl-pill" href="./docs/HOW-TO-USE.txt" download>
                  <span>OpenType Features</span>
                  <span className="font-mono text-[11px] text-[var(--sh-text-subtle)]">HOW-TO-USE.txt ↓</span>
                </a>
              </div>
            </SEICard>

            {/* Current: SEIHouse Noto */}
            <SEICard
              padding="sm"
              accentColor="var(--fl-noto)"
              hidden={dlFont !== "noto"}
              className="gap-3"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-semibold text-[var(--sh-text-primary)]">
                    SEIHouse Noto
                  </h2>
                  <SEIBadge size="sm" className="fl-pill--noto font-semibold">
                    Redraw 02
                  </SEIBadge>
                </div>
                <span className="text-xs text-[var(--sh-text-subtle)]">5 weights · Hinting</span>
              </div>

              <div hidden={dlFormat !== "otf"} className="space-y-2.5">
                <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
                  {SANS_STD_FACES.map(([label, file]) => (
                    <a
                      key={file}
                      className={cn("fl-dl-pill", file === "Regular" && "fl-dl-pill--featured")}
                      href={`./noto/studies/redraw/fonts/SEIHouseNoto-${file}.otf`}
                      download
                    >
                      <span className="truncate">{label}</span>
                      <DownloadIcon className="size-3.5 shrink-0 opacity-60" aria-hidden="true" />
                    </a>
                  ))}
                </div>
                <SEIDisclosure heading="Night grades" meta="8 .otf" size="compact" headingLevel="none">
                  <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
                    {NOTO_NIGHT_FACES.map(([label, file]) => (
                      <a
                        key={file}
                        className="fl-dl-pill"
                        href={`./noto/studies/redraw/fonts/SEIHouseNoto-${file}.otf`}
                        download
                      >
                        <span className="truncate">{label}</span>
                        <DownloadIcon className="size-3.5 shrink-0 opacity-60" aria-hidden="true" />
                      </a>
                    ))}
                  </div>
                </SEIDisclosure>
              </div>

              <div hidden={dlFormat !== "woff2"} className="space-y-2.5">
                <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
                  {SANS_STD_FACES.map(([label, file]) => (
                    <a
                      key={file}
                      className={cn("fl-dl-pill", file === "Regular" && "fl-dl-pill--featured")}
                      href={`./noto/studies/redraw/fonts/SEIHouseNoto-${file}.woff2`}
                      download
                    >
                      <span className="truncate">{label}</span>
                      <DownloadIcon className="size-3.5 shrink-0 opacity-60" aria-hidden="true" />
                    </a>
                  ))}
                </div>
                <SEIDisclosure heading="Night grades" meta="8 .woff2" size="compact" headingLevel="none">
                  <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
                    {NOTO_NIGHT_FACES.map(([label, file]) => (
                      <a
                        key={file}
                        className="fl-dl-pill"
                        href={`./noto/studies/redraw/fonts/SEIHouseNoto-${file}.woff2`}
                        download
                      >
                        <span className="truncate">{label}</span>
                        <DownloadIcon className="size-3.5 shrink-0 opacity-60" aria-hidden="true" />
                      </a>
                    ))}
                  </div>
                </SEIDisclosure>
              </div>

              <div hidden={dlFormat !== "docs"} className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                <a className="fl-dl-pill" href="./noto/DESIGN.md" download>
                  <span>Noto Design Notes</span>
                  <span className="font-mono text-[11px] text-[var(--sh-text-subtle)]">DESIGN.md ↓</span>
                </a>
                <a className="fl-dl-pill" href="./noto/studies/redraw/manifest.json" download>
                  <span>Character Manifest</span>
                  <span className="font-mono text-[11px] text-[var(--sh-text-subtle)]">manifest.json ↓</span>
                </a>
              </div>
            </SEICard>

            {/* Current: SEIHouse Display */}
            <SEICard
              padding="sm"
              accentColor="var(--fl-display)"
              hidden={dlFont !== "display"}
              className="gap-3"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-semibold text-[var(--sh-text-primary)]">
                    SEIHouse Display
                  </h2>
                  <SEIBadge size="sm" className="fl-pill--display font-semibold">
                    0.1
                  </SEIBadge>
                </div>
                <span className="text-xs text-[var(--sh-text-subtle)]">4 cuts</span>
              </div>

              <div hidden={dlFormat !== "otf"} className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
                {DISPLAY_FILES.map(([label, dir, name]) => (
                  <a
                    key={dir}
                    className="fl-dl-pill fl-dl-pill--featured"
                    href={`./display/fonts/${dir}/${name}.otf`}
                    download
                  >
                    <span>{label}</span>
                    <DownloadIcon className="size-3.5 shrink-0 opacity-60" aria-hidden="true" />
                  </a>
                ))}
              </div>

              <div hidden={dlFormat !== "woff2"} className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
                {DISPLAY_FILES.map(([label, dir, name]) => (
                  <a
                    key={dir}
                    className="fl-dl-pill"
                    href={`./display/fonts/${dir}/${name}.woff2`}
                    download
                  >
                    <span>{label}</span>
                    <DownloadIcon className="size-3.5 shrink-0 opacity-60" aria-hidden="true" />
                  </a>
                ))}
              </div>

              <div hidden={dlFormat !== "docs"} className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                <a className="fl-dl-pill" href="./display/fonts.css" download>
                  <span>Display Cuts CSS</span>
                  <span className="font-mono text-[11px] text-[var(--sh-text-subtle)]">fonts.css ↓</span>
                </a>
                <a className="fl-dl-pill" href="./display/README.md" download>
                  <span>Display Guide</span>
                  <span className="font-mono text-[11px] text-[var(--sh-text-subtle)]">README.md ↓</span>
                </a>
                <a className="fl-dl-pill" href="./packages/living-titles/README.md" download>
                  <span>Living Titles</span>
                  <span className="font-mono text-[11px] text-[var(--sh-text-subtle)]">README.md ↓</span>
                </a>
                <a className="fl-dl-pill" href="./packages/elemental-title/README.md" download>
                  <span>Elemental Title</span>
                  <span className="font-mono text-[11px] text-[var(--sh-text-subtle)]">README.md ↓</span>
                </a>
                <a className="fl-dl-pill" href="./docs/DISPLAY-LIVING-TITLES-STEP6.md" download>
                  <span>Motion Profiles</span>
                  <span className="font-mono text-[11px] text-[var(--sh-text-subtle)]">STEP6.md ↓</span>
                </a>
              </div>
            </SEICard>
          </div>

          {/* SUB-CATEGORY: LEGACY */}
          <div id="panel-dl-legacy" hidden={dlTab !== "legacy"}>
            <SEICard padding="sm" accentColor={activeDlMeta.accent} className="gap-3">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-semibold text-[var(--sh-text-primary)]">
                    {`${activeDlMeta.label} · Legacy`}
                  </h2>
                  <SEIBadge size="sm" className={cn(activeDlMeta.pillClass, "font-semibold")}>
                    {`${legacyCount}`}
                  </SEIBadge>
                </div>
                <a
                  href={`./site/versions/index.html?track=${encodeURIComponent(dlFont)}`}
                  className={cn(
                    seiButtonVariants({ variant: "secondary", size: "sm" }),
                    "h-8 min-h-8 px-2.5 text-xs",
                  )}
                >
                  Compare <ArrowUpRight className="size-3.5" aria-hidden="true" />
                </a>
              </div>

              <div className="space-y-2" aria-live="polite">
                {manifestError ? (
                  <p className="text-xs text-[var(--sh-text-muted)]">
                    Could not load archive here. Open Version Compare instead.
                  </p>
                ) : !manifest ? (
                  <p className="text-xs text-[var(--sh-text-muted)]">Loading archive…</p>
                ) : !legacyVersions.length ? (
                  <p className="text-xs text-[var(--sh-text-muted)]">No older versions archived.</p>
                ) : (
                  legacyVersions.map((entry) => {
                    const key = `${dlFont}:${entry.version}`;
                    const expanded = Boolean(expandedLegacy[key]);
                    const faces = entry.faces || [];
                    const shown = expanded ? faces : faces.slice(0, 3);
                    const hiddenCount = faces.length - shown.length;

                    return (
                      <article
                        key={key}
                        className="rounded-xl border border-[var(--sh-border)] bg-[var(--sh-surface-elevated)] p-2.5 space-y-2"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <div className="min-w-0">
                            <span className="font-mono text-xs font-bold text-[var(--sh-text-primary)]">
                              {entry.version}
                            </span>
                            <span className="ml-2 text-xs text-[var(--sh-text-muted)]">
                              {entry.shortTitle || entry.label || ""}
                            </span>
                          </div>
                          <a
                            href={`./site/versions/index.html?track=${encodeURIComponent(dlFont)}&right=${encodeURIComponent(entry.version)}`}
                            className={cn(
                              seiButtonVariants({ variant: "ghost", size: "sm" }),
                              "h-7 min-h-7 shrink-0 px-2 text-xs",
                            )}
                          >
                            Diff ↗
                          </a>
                        </div>

                        <div className="flex flex-wrap gap-1.5">
                          {shown.map((face) => (
                            <a
                              key={face.path}
                              href={`./${face.path}`}
                              download
                              className="inline-flex min-h-8 items-center gap-1.5 rounded-full border border-[var(--sh-border)] bg-[var(--sh-surface)] px-2.5 text-xs text-[var(--sh-text-primary)] hover:border-[var(--sh-focus-ring)]"
                            >
                              <span>{formatFaceLabel(face)}</span>
                              <span className="font-mono text-[10px] text-[var(--sh-text-subtle)]">
                                {formatBytes(face.bytes) || "↓"}
                              </span>
                            </a>
                          ))}
                          {hiddenCount > 0 || expanded ? (
                            <button
                              type="button"
                              onClick={() =>
                                setExpandedLegacy((prev) => ({ ...prev, [key]: !expanded }))
                              }
                              className="inline-flex min-h-8 items-center rounded-full border border-dashed border-[var(--sh-border-strong)] px-2.5 text-xs font-medium text-[var(--sh-text-muted)] hover:text-[var(--sh-text-primary)]"
                            >
                              {expanded ? "Less" : `+${hiddenCount} more`}
                            </button>
                          ) : null}
                        </div>
                      </article>
                    );
                  })
                )}
              </div>
            </SEICard>
          </div>

          {/* Quiet collapsible licenses & QA docs */}
          <SEIDisclosure
            heading="Licenses & Reports"
            icon={FileText}
            size="compact"
            headingLevel="none"
            className="rounded-xl border border-[var(--sh-border)] bg-[var(--sh-surface)] px-3"
          >
            <div className="grid grid-cols-2 gap-1.5 pb-1 sm:grid-cols-3">
              <a className="fl-dl-pill" href="./LICENSE">
                <span>Ecosystem License</span>
                <ArrowUpRight className="size-3.5 opacity-60" aria-hidden="true" />
              </a>
              <a className="fl-dl-pill" href="./FONT-LICENSE.txt" download>
                <span>Font License</span>
                <DownloadIcon className="size-3.5 opacity-60" aria-hidden="true" />
              </a>
              <a className="fl-dl-pill" href="./docs/DEVICE-TEST.md" download>
                <span>Device Checklist</span>
                <DownloadIcon className="size-3.5 opacity-60" aria-hidden="true" />
              </a>
              <a className="fl-dl-pill" href="./docs/HEALTH-CHECK.txt" download>
                <span>FontBakery QA</span>
                <DownloadIcon className="size-3.5 opacity-60" aria-hidden="true" />
              </a>
              <a className="fl-dl-pill" href="./docs/DESIGN-GOALS.md" download>
                <span>Design Goals</span>
                <DownloadIcon className="size-3.5 opacity-60" aria-hidden="true" />
              </a>
              <a className="fl-dl-pill" href="./docs/WEBSITE.md" download>
                <span>Website Guide</span>
                <DownloadIcon className="size-3.5 opacity-60" aria-hidden="true" />
              </a>
            </div>
          </SEIDisclosure>
        </section>
      </div>
    </FontLabShell>
  );
}
