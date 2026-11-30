import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ArrowUpRight, SlidersHorizontal, History } from "lucide-react";
import {
  SEIBadge,
  SEICard,
  SEIDisclosure,
  SEIFilterChip,
  SEISegmentedControl,
  SEISelect,
  SEISlider,
  cn,
  seiButtonVariants,
} from "@seihouse/ui";

import { FontLabShell } from "./fontlab-shell";
import { useFontLabTheme } from "./theme";

type TrackId = "sans" | "display" | "noto";
type DisplayCut = "soft" | "edge" | "ink" | "wide";

interface FaceEntry {
  path: string;
  cut?: string;
  weight?: number;
  style?: string;
  night?: boolean;
}

interface VersionEntry {
  version: string;
  current?: boolean;
  shortTitle?: string;
  date?: string;
  summary?: string;
  capabilities?: { weights: number[]; italic: boolean; nightWeights?: number[] };
  faces: FaceEntry[];
}

interface TrackData {
  currentVersion: string;
  defaultCompareVersion?: string;
  versions: VersionEntry[];
}

interface Manifest {
  tracks: Record<TrackId, TrackData>;
}

const DEFAULT_SAMPLES: Record<TrackId, string> = {
  sans: "The mountain was still asleep when Mei opened the gate.\n“Lian,” Iñés said—1,234.56 · One more chapter?",
  display: "Make Your Mark.\nThe Nine Heavens",
  noto: "A familiar warmth. The morning light settled gently over the quiet library.",
};

const WORKSPACES: Record<TrackId, { href: string; label: string; accent: string; pill: string }> = {
  sans: {
    href: "../../lab/index.html",
    label: "Reader Lab",
    accent: "var(--fl-sans)",
    pill: "fl-pill--sans",
  },
  display: {
    href: "../../display/lab/index.html",
    label: "Display Lab",
    accent: "var(--fl-display)",
    pill: "fl-pill--display",
  },
  noto: {
    href: "../../noto/studies/redraw/index.html",
    label: "Noto",
    accent: "var(--fl-noto)",
    pill: "fl-pill--noto",
  },
};

export function VersionsApp() {
  const { theme, isDay, toggleTheme } = useFontLabTheme();
  const [manifest, setManifest] = useState<Manifest | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [track, setTrack] = useState<TrackId>("sans");
  const [leftVersion, setLeftVersion] = useState("");
  const [rightVersion, setRightVersion] = useState("");
  const [cut, setCut] = useState<DisplayCut>("edge");
  const [weight, setWeight] = useState("400");
  const [size, setSize] = useState(21);
  const [italic, setItalic] = useState(false);
  const [allCaps, setAllCaps] = useState(false);
  const [sampleText, setSampleText] = useState(DEFAULT_SAMPLES.sans);
  const [customEdited, setCustomEdited] = useState(false);

  const [leftStyle, setLeftStyle] = useState<{
    fontFamily: string;
    fontWeight: number;
    fontStyle: string;
    note: string;
  }>({ fontFamily: "sans-serif", fontWeight: 400, fontStyle: "normal", note: "" });
  const [rightStyle, setRightStyle] = useState<{
    fontFamily: string;
    fontWeight: number;
    fontStyle: string;
    note: string;
  }>({ fontFamily: "sans-serif", fontWeight: 400, fontStyle: "normal", note: "" });

  const loadedFacesRef = useRef<Map<string, Promise<string>>>(new Map());
  const renderSeqRef = useRef(0);

  // Read URL params and fetch manifest once on mount
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const paramTrack = params.get("track");
    const initTrack: TrackId =
      paramTrack === "display" || paramTrack === "noto" ? paramTrack : "sans";
    const paramCut = params.get("cut");
    const initCut: DisplayCut =
      paramCut === "soft" || paramCut === "ink" || paramCut === "wide" ? paramCut : "edge";
    const initLeft = params.get("left") || "";
    const initRight = params.get("right") || "";

    setTrack(initTrack);
    setCut(initCut);
    setSampleText(DEFAULT_SAMPLES[initTrack]);
    if (initTrack === "display") setSize(34);

    fetch("../versions.json")
      .then((res) => {
        if (!res.ok) throw new Error("Could not load version history.");
        return res.json() as Promise<Manifest>;
      })
      .then((data) => {
        setManifest(data);
        const td = data.tracks[initTrack];
        const left = td.versions.some((v) => v.version === initLeft)
          ? initLeft
          : td.currentVersion || td.versions[0]?.version || "";
        const right = td.versions.some((v) => v.version === initRight)
          ? initRight
          : td.defaultCompareVersion ||
            td.versions.find((v) => v.version !== left)?.version ||
            td.versions[0]?.version ||
            "";
        setLeftVersion(left);
        setRightVersion(right);
      })
      .catch((err) => {
        setLoadError(err instanceof Error ? err.message : "Could not load version history.");
      });
  }, []);

  const handleTrackChange = useCallback(
    (next: TrackId) => {
      setTrack(next);
      if (!customEdited) setSampleText(DEFAULT_SAMPLES[next]);
      setSize(next === "display" ? 34 : 21);
      if (!manifest) return;
      const td = manifest.tracks[next];
      const left = td.currentVersion || td.versions[0]?.version || "";
      const right =
        td.defaultCompareVersion ||
        td.versions.find((v) => v.version !== left)?.version ||
        td.versions[0]?.version ||
        "";
      setLeftVersion(left);
      setRightVersion(right);
    },
    [manifest, customEdited],
  );

  // Sync URL query params
  useEffect(() => {
    if (!manifest || !leftVersion) return;
    const params = new URLSearchParams();
    params.set("track", track);
    params.set("left", leftVersion);
    if (rightVersion) params.set("right", rightVersion);
    if (track === "display") params.set("cut", cut);
    window.history.replaceState(null, "", `${window.location.pathname}?${params.toString()}`);
  }, [manifest, track, leftVersion, rightVersion, cut]);

  const loadEntryFace = useCallback(
    async (entry: VersionEntry, trackId: TrackId) => {
      let faceObj: FaceEntry;
      let resolvedWeight = 400;
      let resolvedItalic = false;
      let useNight = false;
      let note = "";

      if (trackId === "display") {
        faceObj = entry.faces.find((f) => f.cut === cut) || entry.faces[0];
      } else {
        const caps = entry.capabilities || { weights: [400], italic: false, nightWeights: [] };
        const isNight = !isDay;
        const targetWeight = Number(weight);
        resolvedWeight = caps.weights.includes(targetWeight) ? targetWeight : 400;
        resolvedItalic = Boolean(italic && caps.italic);
        useNight = Boolean(isNight && (caps.nightWeights || []).includes(resolvedWeight));
        const styleStr = resolvedItalic ? "italic" : "normal";
        faceObj =
          entry.faces.find(
            (f) => f.weight === resolvedWeight && f.style === styleStr && Boolean(f.night) === useNight,
          ) || entry.faces[0];

        if (resolvedWeight !== targetWeight || resolvedItalic !== italic) {
          note = "Regular upright only in this version.";
        } else if (
          isNight &&
          (trackId === "noto" ? [300, 400, 500, 600] : [300, 400, 500]).includes(targetWeight) &&
          !useNight
        ) {
          note = "Predates Night grade for this weight.";
        }
      }

      const safeVer = entry.version.replace(/[^a-zA-Z0-9]/g, "_");
      const cutPart = faceObj.cut ? `_${faceObj.cut}` : "";
      const nightPart = useNight ? "_Night" : "";
      const familyName = `VF_${trackId}_${safeVer}${cutPart}${nightPart}`;
      const cacheKey = `${familyName}:${faceObj.weight || 400}:${faceObj.style || "normal"}:${faceObj.path}`;

      if (!loadedFacesRef.current.has(cacheKey) && typeof FontFace === "function") {
        const promise = (async () => {
          const ff = new FontFace(familyName, `url("../../${faceObj.path}") format("woff2")`, {
            weight: String(faceObj.weight || 400),
            style: faceObj.style || "normal",
            display: "swap",
          });
          const loaded = await ff.load();
          document.fonts.add(loaded);
          return familyName;
        })();
        loadedFacesRef.current.set(cacheKey, promise);
      }
      if (loadedFacesRef.current.has(cacheKey)) {
        await loadedFacesRef.current.get(cacheKey);
      }

      return {
        fontFamily: `"${familyName}", sans-serif`,
        fontWeight: resolvedWeight,
        fontStyle: resolvedItalic ? "italic" : "normal",
        note,
      };
    },
    [cut, isDay, weight, italic],
  );

  useEffect(() => {
    if (!manifest) return;
    const versions = manifest.tracks[track]?.versions || [];
    const leftEntry = versions.find((v) => v.version === leftVersion) || versions[0];
    const rightEntry = versions.find((v) => v.version === rightVersion) || versions[1] || versions[0];
    if (!leftEntry || !rightEntry) return;

    const seq = ++renderSeqRef.current;
    Promise.all([loadEntryFace(leftEntry, track), loadEntryFace(rightEntry, track)])
      .then(([leftRes, rightRes]) => {
        if (seq !== renderSeqRef.current) return;
        setLeftStyle(leftRes);
        setRightStyle(rightRes);
      })
      .catch(() => {});
  }, [manifest, track, leftVersion, rightVersion, loadEntryFace]);

  const trackVersions = useMemo(() => manifest?.tracks?.[track]?.versions || [], [manifest, track]);
  const leftEntry = trackVersions.find((v) => v.version === leftVersion);
  const rightEntry = trackVersions.find((v) => v.version === rightVersion);
  const ws = WORKSPACES[track];

  return (
    <FontLabShell
      activeNav="lab"
      baseHref="../../"
      contextLabel="Versions"
      backHref="../../index.html#lab"
      backLabel="Back to Font Lab"
      theme={theme}
      onToggleTheme={toggleTheme}
      headerActions={
        <a
          href={ws.href}
          className={cn(
            seiButtonVariants({ variant: "ghost", size: "sm" }),
            "hidden sm:inline-flex h-9 min-h-9 px-2.5 text-xs",
          )}
        >
          {ws.label} <ArrowUpRight className="size-3.5" aria-hidden="true" />
        </a>
      }
    >
      <div className="mx-auto w-full max-w-[70rem] px-3 py-3 sm:px-6 sm:py-4 space-y-3">
        <h1 className="sr-only">Past versions and compare</h1>

        {/* Track selector */}
        <SEISegmentedControl
          aria-label="Font families"
          value={track}
          onValueChange={handleTrackChange}
          className="w-full sm:w-auto [&>button]:flex-1 sm:[&>button]:flex-none [&>button]:min-h-10"
          options={[
            { value: "sans", label: "Sans" },
            { value: "display", label: "Display" },
            { value: "noto", label: "Noto" },
          ]}
        />

        {loadError ? (
          <div className="rounded-xl border border-[var(--sh-status-danger-border)] bg-[var(--sh-status-danger-bg)] p-3 text-xs text-[var(--sh-status-danger-text)]">
            {loadError}
          </div>
        ) : null}

        {/* Side-by-side / stacked compare cards right above the fold */}
        <div className="grid grid-cols-1 gap-2.5 md:grid-cols-2">
          {/* Base / Current Card */}
          <SEICard as="article" padding="sm" accentColor={ws.accent} className="gap-2.5">
            <div className="flex items-center gap-2">
              <SEIBadge size="sm" className={cn(ws.pill, "shrink-0 font-semibold")}>
                {leftEntry?.current ? "Current" : "Base"}
              </SEIBadge>
              <SEISelect
                id="left-version"
                size="compact"
                aria-label="Base version"
                value={leftVersion}
                onChange={(e) => setLeftVersion(e.target.value)}
                className="h-9 sm:h-9 text-xs"
              >
                {trackVersions.map((entry) => (
                  <option key={entry.version} value={entry.version}>
                    {`${entry.version} · ${entry.shortTitle || ""}`}
                  </option>
                ))}
              </SEISelect>
            </div>

            <div
              className="rounded-xl border border-[var(--sh-border)] bg-[var(--sh-field-surface)] p-3 whitespace-pre-wrap break-words leading-snug text-[var(--sh-text-primary)]"
              style={{
                fontFamily: leftStyle.fontFamily,
                fontSize: `${size}px`,
                fontWeight: leftStyle.fontWeight,
                fontStyle: leftStyle.fontStyle,
                textTransform: track === "display" && allCaps ? "uppercase" : "none",
                fontFeatureSettings: track === "display" && allCaps ? '"cpsp" 1' : "normal",
              }}
            >
              {sampleText}
            </div>

            {leftStyle.note || leftEntry?.shortTitle ? (
              <p className="text-[11px] text-[var(--sh-text-muted)]">
                {leftStyle.note || leftEntry?.shortTitle}
              </p>
            ) : null}
          </SEICard>

          {/* Compare Card */}
          <SEICard as="article" padding="sm" className="gap-2.5">
            <div className="flex items-center gap-2">
              <SEIBadge size="sm" className="shrink-0">
                Compare
              </SEIBadge>
              <SEISelect
                id="right-version"
                size="compact"
                aria-label="Compare version"
                value={rightVersion}
                onChange={(e) => setRightVersion(e.target.value)}
                className="h-9 sm:h-9 text-xs"
              >
                {trackVersions.map((entry) => (
                  <option key={entry.version} value={entry.version}>
                    {`${entry.version} · ${entry.shortTitle || ""}`}
                  </option>
                ))}
              </SEISelect>
            </div>

            <div
              className="rounded-xl border border-[var(--sh-border)] bg-[var(--sh-field-surface)] p-3 whitespace-pre-wrap break-words leading-snug text-[var(--sh-text-primary)]"
              style={{
                fontFamily: rightStyle.fontFamily,
                fontSize: `${size}px`,
                fontWeight: rightStyle.fontWeight,
                fontStyle: rightStyle.fontStyle,
                textTransform: track === "display" && allCaps ? "uppercase" : "none",
                fontFeatureSettings: track === "display" && allCaps ? '"cpsp" 1' : "normal",
              }}
            >
              {sampleText}
            </div>

            {rightStyle.note || rightEntry?.shortTitle ? (
              <p className="text-[11px] text-[var(--sh-text-muted)]">
                {rightStyle.note || rightEntry?.shortTitle}
              </p>
            ) : null}
          </SEICard>
        </div>

        {/* Collapsible text & style controls */}
        <SEIDisclosure
          heading="Text & Controls"
          icon={SlidersHorizontal}
          meta={`${size}px`}
          size="compact"
          headingLevel="none"
          className="rounded-xl border border-[var(--sh-border)] bg-[var(--sh-surface)] px-3"
        >
          <div className="space-y-2.5 pb-1">
            <label className="sr-only" htmlFor="sample-input">
              Sample text
            </label>
            <textarea
              id="sample-input"
              rows={2}
              spellCheck={false}
              value={sampleText}
              onChange={(e) => {
                setCustomEdited(true);
                setSampleText(e.target.value);
              }}
              className="w-full rounded-lg border border-[var(--sh-field-border)] bg-[var(--sh-field-surface)] p-2.5 text-sm text-[var(--sh-text-primary)]"
            />

            <div className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-2">
              {track === "display" ? (
                <SEISelect
                  id="display-cut"
                  size="compact"
                  aria-label="Display cut"
                  value={cut}
                  onChange={(e) => setCut(e.target.value as DisplayCut)}
                  className="h-9 sm:h-9 text-xs"
                >
                  <option value="soft">Soft</option>
                  <option value="edge">Edge</option>
                  <option value="ink">Ink</option>
                  <option value="wide">Wide</option>
                </SEISelect>
              ) : (
                <SEISelect
                  id="weight"
                  size="compact"
                  aria-label="Font weight"
                  value={weight}
                  onChange={(e) => setWeight(e.target.value)}
                  className="h-9 sm:h-9 text-xs"
                >
                  <option value="300">Light</option>
                  <option value="400">Regular</option>
                  <option value="500">Medium</option>
                  <option value="600">SemiBold</option>
                  <option value="700">Bold</option>
                </SEISelect>
              )}

              {track === "display" ? (
                <SEIFilterChip
                  label="All caps"
                  size="sm"
                  selected={allCaps}
                  onSelectedChange={setAllCaps}
                  className="min-h-9 px-3 text-xs"
                />
              ) : (
                <SEIFilterChip
                  label="Italic"
                  size="sm"
                  selected={italic}
                  onSelectedChange={setItalic}
                  className="min-h-9 px-3 text-xs"
                />
              )}
            </div>

            <SEISlider
              aria-label="Sample size"
              label={<span className="text-xs">Size (px)</span>}
              showValue
              minValue={14}
              maxValue={56}
              step={1}
              value={size}
              onChange={setSize}
              className="gap-0.5"
            />
          </div>
        </SEIDisclosure>

        {/* Collapsible release timeline */}
        <SEIDisclosure
          heading="All Releases"
          icon={History}
          meta={`${trackVersions.length}`}
          size="compact"
          headingLevel="none"
          className="rounded-xl border border-[var(--sh-border)] bg-[var(--sh-surface)] px-3"
        >
          <ol className="space-y-1.5 pb-1">
            {trackVersions.map((entry) => {
              const isRight = entry.version === rightVersion;
              const isLeft = entry.version === leftVersion;
              return (
                <li key={entry.version}>
                  <button
                    type="button"
                    onClick={() => setRightVersion(entry.version)}
                    className={cn(
                      "flex w-full items-center justify-between gap-2 rounded-lg border px-2.5 py-2 text-left text-xs transition-colors",
                      isRight
                        ? "border-[var(--sh-interactive-selected-border)] bg-[var(--sh-interactive-selected)] text-[var(--sh-interactive-selected-text)]"
                        : "border-[var(--sh-border)] bg-[var(--sh-surface-elevated)] text-[var(--sh-text-primary)] hover:border-[var(--sh-border-strong)]",
                    )}
                  >
                    <span className="min-w-0 truncate">
                      <strong className="font-mono">{entry.version}</strong>
                      <span className="ml-2 text-[var(--sh-text-muted)]">
                        {entry.shortTitle || ""}
                      </span>
                    </span>
                    <span className="shrink-0 font-mono text-[10px] text-[var(--sh-text-subtle)]">
                      {isLeft ? "Base" : isRight ? "Comparing" : entry.date || ""}
                    </span>
                  </button>
                </li>
              );
            })}
          </ol>
        </SEIDisclosure>
      </div>
    </FontLabShell>
  );
}
