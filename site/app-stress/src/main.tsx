/** App-screen stress test: SEA and SEN screens set with the four SEIHouse type roles. */
import { StrictMode, useEffect, useMemo, useState, type CSSProperties, type PointerEvent } from "react";
import { createRoot } from "react-dom/client";
import { Layers, SlidersHorizontal, Table2 } from "lucide-react";
import { SEIDisclosure, SEISegmentedControl } from "@seihouse/ui";

import { FontLabShell } from "../../src/fontlab-shell";
import { applyDocumentTheme, writeStoredTheme } from "../../src/theme";
import { ROLES } from "./data";
import { CharsetContext, SettingsContext, describe, roleTags, type Settings } from "./parts";
import {
  AlbumScreen, ArtistScreen, NovelScreen, NowPlayingScreen, ProfileScreen, ReaderScreen, SearchScreen, WorldScreen,
} from "./screens";
import { Sheet } from "./sheet";

type World = "sea" | "sen";
type ScreenIdx = "0" | "1" | "2" | "3";

const STORE = "seihouse-app-stress";
const DEFAULTS: Settings = {
  theme: "night", scale: 1, width: 390, cut: "Soft", living: true, element: "lightning",
  rarity: "rare", elementalFace: "noto", metaFace: "seihouse", labels: "tags",
};

const WORLD_SCREENS: Record<World, { value: ScreenIdx; label: string }[]> = {
  sea: [
    { value: "0", label: "Album" },
    { value: "1", label: "Player" },
    { value: "2", label: "Artist" },
    { value: "3", label: "Search" },
  ],
  sen: [
    { value: "0", label: "Novel" },
    { value: "1", label: "Reader" },
    { value: "2", label: "World" },
    { value: "3", label: "Profile" },
  ],
};

function load(): Settings {
  try {
    const { roles, ...saved } = JSON.parse(localStorage.getItem(STORE) || "{}");
    const homeTheme = localStorage.getItem("seihouse.home.theme");
    const fallbackTheme = homeTheme === "day" ? "day" : "night";
    return { ...DEFAULTS, theme: fallbackTheme, ...(roles === true ? { labels: "outline" } : {}), ...saved };
  } catch {
    return DEFAULTS;
  }
}

function worldFromHash(): World {
  return location.hash === "#sen" ? "sen" : "sea";
}

function App() {
  const [s, setS] = useState<Settings>(load);
  const [world, setWorld] = useState<World>(worldFromHash);
  const [mobileScreen, setMobileScreen] = useState<ScreenIdx>("0");
  const [charset, setCharset] = useState<Set<string> | null>(null);
  const [probe, setProbe] = useState<{ text: string; x: number; y: number } | null>(null);
  const set = <K extends keyof Settings>(key: K, value: Settings[K]) => setS((prev) => ({ ...prev, [key]: value }));

  useEffect(() => {
    try { localStorage.setItem(STORE, JSON.stringify(s)); } catch { /* storage is optional */ }
    applyDocumentTheme(s.theme);
    writeStoredTheme(s.theme);
  }, [s]);

  useEffect(() => {
    const onHash = () => setWorld(worldFromHash());
    addEventListener("hashchange", onHash);
    return () => removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    fetch("../../noto/studies/redraw/manifest.json")
      .then((r) => r.json())
      .then((m: { fonts: { characters: string }[] }) => setCharset(new Set([...m.fonts[0].characters])))
      .catch(() => setCharset(null));
  }, []);

  const night = s.theme === "night";
  const tags = useMemo(() => roleTags(s), [s]);
  const inspect = (e: PointerEvent<HTMLDivElement>) => {
    const target = e.target instanceof Element ? e.target : null;
    const text = target && target.closest(".phones-area, .sheet") ? describe(target, tags) : null;
    setProbe(text ? { text, x: e.clientX, y: e.clientY } : null);
  };
  const style = useMemo(() => ({
    "--s": String(s.scale),
    "--w": `${s.width}px`,
    "--noto": s.metaFace === "reference" ? '"Noto Sans Reference", sans-serif'
      : s.metaFace === "system" ? 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'
      : night ? '"AS Noto Night", "AS Noto", sans-serif' : '"AS Noto", sans-serif',
    "--sans": night ? '"SEIHouse Sans Night", "SEIHouse Sans", sans-serif' : '"SEIHouse Sans", sans-serif',
    "--display": `"SEIHouse Display ${s.cut}", "SEIHouse Sans", sans-serif`,
    ...Object.fromEntries(Object.entries(tags).map(([role, tag]) => [`--tag-${role}`, JSON.stringify(tag)])),
  }) as CSSProperties, [s, night, tags]);

  const go = (w: World) => {
    history.replaceState(null, "", `#${w}`);
    setWorld(w);
    setMobileScreen("0");
  };

  const seaNodes = [
    <AlbumScreen key="sea-0" />,
    <NowPlayingScreen key="sea-1" />,
    <ArtistScreen key="sea-2" />,
    <SearchScreen key="sea-3" />,
  ];
  const senNodes = [
    <NovelScreen key="sen-0" />,
    <ReaderScreen key="sen-1" />,
    <WorldScreen key="sen-2" />,
    <ProfileScreen key="sen-3" />,
  ];
  const activeNodes = world === "sea" ? seaNodes : senNodes;

  return (
    <SettingsContext.Provider value={s}>
      <CharsetContext.Provider value={charset}>
        <FontLabShell
          activeNav="lab"
          baseHref="../../"
          contextLabel="App Stress"
          backHref="../../index.html#lab"
          backLabel="Back to Font Lab"
          theme={s.theme}
          onToggleTheme={() => set("theme", night ? "day" : "night")}
        >
          <div
            className={`app world-${world} ${s.labels !== "off" ? "show-tags" : ""} ${s.labels === "outline" ? "show-roles" : ""}`}
            style={style}
            onPointerMove={inspect}
            onPointerDown={inspect}
            onPointerLeave={() => setProbe(null)}
          >
            <h1 className="sr-only">App Stress Test — SEA and SEN screens</h1>

            {/* Compact mobile-first switcher bar */}
            <div className="space-y-2 mb-3">
              <div className="flex flex-wrap items-center gap-2">
                <SEISegmentedControl
                  aria-label="App world"
                  value={world}
                  onValueChange={go}
                  className="w-full sm:w-auto [&>button]:flex-1 sm:[&>button]:flex-none [&>button]:min-h-10"
                  options={[
                    { value: "sea", label: "SEA · Albums" },
                    { value: "sen", label: "SEN · Novels" },
                  ]}
                />

                {/* On mobile, switch 1 phone at a time so the live phone sits right above the fold */}
                <SEISegmentedControl
                  aria-label="Screen preview"
                  value={mobileScreen}
                  onValueChange={setMobileScreen}
                  className="w-full md:hidden [&>button]:flex-1 [&>button]:min-h-9 [&>button]:px-2 [&>button]:text-xs"
                  options={WORLD_SCREENS[world]}
                />
              </div>

              {s.metaFace !== "seihouse" ? (
                <p className="notice">
                  Comparing against {s.metaFace === "reference" ? "Google Noto Sans" : "System UI"}.
                </p>
              ) : null}

              {/* Collapsible Controls & Legend so screens appear immediately */}
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <SEIDisclosure
                  heading="Controls"
                  icon={SlidersHorizontal}
                  meta={`${Math.round(s.scale * 100)}% · ${s.cut}`}
                  size="compact"
                  headingLevel="none"
                  className="rounded-xl border border-[var(--sh-border)] bg-[var(--sh-surface)] px-3"
                >
                  <div className="controls border-0 bg-transparent p-0 pb-2">
                    <Seg label="Text size" value={String(s.scale)} options={[["0.85", "85%"], ["1", "100%"], ["1.15", "115%"], ["1.3", "130%"]]} onChange={(v) => set("scale", Number(v))} />
                    <Seg label="Phone width" value={String(s.width)} options={[["360", "360"], ["390", "390"], ["430", "430"]]} onChange={(v) => set("width", Number(v))} />
                    <Seg label="Title cut" value={s.cut} options={[["Soft", "Soft"], ["Edge", "Edge"], ["Ink", "Ink"], ["Wide", "Wide"]]} onChange={(v) => set("cut", v)} />
                    <Seg label="Title motion" value={s.living ? "on" : "off"} options={[["on", "Living"], ["off", "Still"]]} onChange={(v) => set("living", v === "on")} />
                    <Pick label="Element" value={s.element} options={["none", "lightning", "fire", "water", "frost", "poison", "celestial", "void"]} onChange={(v) => set("element", v)} />
                    <Pick label="Rarity" value={s.rarity} options={["common", "rare", "epic", "legendary"]} onChange={(v) => set("rarity", v)} />
                    <Seg label="Name face" value={s.elementalFace} options={[["noto", "Noto"], ["sans", "Sans"], ["display", "Cut"]]} onChange={(v) => set("elementalFace", v)} />
                    <Seg label="Meta face" value={s.metaFace} options={[["seihouse", "SEIHouse Noto"], ["reference", "Noto Sans"], ["system", "System"]]} onChange={(v) => set("metaFace", v)} />
                    <Seg label="Labels" value={s.labels} options={[["tags", "Tags"], ["outline", "Outlines"], ["off", "Off"]]} onChange={(v) => set("labels", v as Settings["labels"])} />
                  </div>
                </SEIDisclosure>

                <SEIDisclosure
                  heading="Type Roles"
                  icon={Layers}
                  meta="5"
                  size="compact"
                  headingLevel="none"
                  className="rounded-xl border border-[var(--sh-border)] bg-[var(--sh-surface)] px-3"
                >
                  <ul className="legend mt-0 pb-2">
                    {ROLES.map((r) => (
                      <li key={r.id} className={`lg-${r.id}`}>
                        <span className="swatch" aria-hidden="true" />
                        <div><strong>{r.label}</strong> <span className="muted">— {r.face}</span></div>
                      </li>
                    ))}
                  </ul>
                </SEIDisclosure>
              </div>
            </div>

            <div className="phones-area">
              <div className="screens">
                {activeNodes.map((node, index) => (
                  <div key={index} className={String(index) === mobileScreen ? "block" : "hidden md:block"}>
                    {node}
                  </div>
                ))}
              </div>

              <div className="mt-4">
                <SEIDisclosure
                  heading="Noto Close-Up Sheet"
                  icon={Table2}
                  size="compact"
                  headingLevel="none"
                  className="rounded-xl border border-[var(--sh-border)] bg-[var(--sh-surface)] px-3"
                >
                  <div className="pb-2">
                    <Sheet world={world} />
                  </div>
                </SEIDisclosure>
              </div>
            </div>

            {probe ? (
              <div className="probe" role="status" style={{ left: probe.x + 14, top: probe.y + 16 }}>
                {probe.text}
              </div>
            ) : null}
          </div>
        </FontLabShell>
      </CharsetContext.Provider>
    </SettingsContext.Provider>
  );
}

function Seg<T extends string>({ label, value, options, onChange }: {
  label: string; value: string; options: [T, string][]; onChange: (value: T) => void;
}) {
  return (
    <fieldset className="seg">
      <legend>{label}</legend>
      <div>
        {options.map(([v, text]) => (
          <button key={v} type="button" aria-pressed={value === v} onClick={() => onChange(v)}>{text}</button>
        ))}
      </div>
    </fieldset>
  );
}

function Pick<T extends string>({ label, value, options, onChange }: {
  label: string; value: string; options: T[]; onChange: (value: T) => void;
}) {
  return (
    <label className="seg pick">
      <span className="legend-text">{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value as T)}>
        {options.map((o) => <option key={o} value={o}>{o}</option>)}
      </select>
    </label>
  );
}

createRoot(document.getElementById("app-stress-root")!).render(<StrictMode><App /></StrictMode>);
