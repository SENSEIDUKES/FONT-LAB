/**
 * Compile @seihouse/ui-powered Font Lab CSS, JS bundles, and SSR-prerendered HTML shells.
 *
 * Consumes @seihouse/ui directly from the sibling SENSEIDUKES/UI workspace (or SEIHOUSE_UI_REPO)
 * with full ESM tree-shaking so Vercel deploys remain static and dependency-free via `node build_site.mjs`.
 */
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const uiRepo = resolve(process.env.SEIHOUSE_UI_REPO || join(root, "../../SENSEIDUKES/UI"));
const uiPkgDir = join(uiRepo, "packages/seihouse-ui");
const uiDistDir = join(uiPkgDir, "dist");

if (!existsSync(join(uiDistDir, "index.js"))) {
  throw new Error(
    `Missing built @seihouse/ui at ${uiDistDir}. Run \`pnpm --dir ${uiRepo} build:package\` first.`,
  );
}

const uiReq = createRequire(join(uiRepo, "package.json"));
const pkgReq = createRequire(join(uiPkgDir, "package.json"));
const esbuild = await import(pathToFileURL(join(root, "display/node_modules/esbuild/lib/main.js")).href);
const twPostcssPath = uiReq.resolve("@tailwindcss/postcss");
const postcss = createRequire(twPostcssPath)("postcss");
const tailwindcss = uiReq("@tailwindcss/postcss");

const resolveNodeModules = [
  join(uiRepo, "node_modules"),
  join(uiPkgDir, "node_modules"),
  join(root, "display/node_modules"),
];

/**
 * Resolve bare package specifiers using ESM entrypoints (via package.json exports/module)
 * so esbuild tree-shakes lucide-react, @seihouse/ui, react-aria-components, and @base-ui/react.
 */
function uiPackagePlugin() {
  const pkgRootCache = new Map();

  function findPkgDir(pkgName) {
    if (pkgRootCache.has(pkgName)) return pkgRootCache.get(pkgName);
    for (const r of [pkgReq, uiReq]) {
      try {
        const pkgJson = r.resolve(`${pkgName}/package.json`);
        const dir = dirname(pkgJson);
        pkgRootCache.set(pkgName, dir);
        return dir;
      } catch {
        /* try resolving main and walking up */
        try {
          let cur = dirname(r.resolve(pkgName));
          for (let i = 0; i < 6; i++) {
            const candidate = join(cur, "package.json");
            if (existsSync(candidate)) {
              const meta = JSON.parse(readFileSync(candidate, "utf8"));
              if (meta.name === pkgName) {
                pkgRootCache.set(pkgName, cur);
                return cur;
              }
            }
            const next = dirname(cur);
            if (next === cur) break;
            cur = next;
          }
        } catch {
          /* continue */
        }
      }
    }
    return null;
  }

  return {
    name: "seihouse-ui-esm-resolver",
    setup(buildApi) {
      buildApi.onResolve({ filter: /^@seihouse\/ui(\/.*)?$/ }, (args) => {
        if (args.path === "@seihouse/ui") return { path: join(uiDistDir, "index.js") };
        if (args.path === "@seihouse/ui/sen") return { path: join(uiDistDir, "sen/index.js") };
        const sub = args.path.slice("@seihouse/ui/".length);
        const direct = join(uiDistDir, sub.endsWith(".js") ? sub : `${sub}.js`);
        if (existsSync(direct)) return { path: direct };
        return null;
      });

      buildApi.onResolve(
        {
          filter:
            /^(react|react-dom|react-aria-components|@base-ui\/react|lucide-react|clsx|tailwind-merge|tailwind-variants|vaul|@tanstack\/react-virtual|motion)(\/.*)?$/,
        },
        async (args) => {
          if (args.pluginData?.fromUiResolver) return null;
          const parts = args.path.split("/");
          const pkgName = args.path.startsWith("@") ? `${parts[0]}/${parts[1]}` : parts[0];
          const pkgDir = findPkgDir(pkgName);
          if (!pkgDir) return null;
          const res = await buildApi.resolve(args.path, {
            resolveDir: dirname(pkgDir),
            kind: args.kind,
            pluginData: { fromUiResolver: true },
          });
          return res.errors.length === 0 ? res : null;
        },
      );
    },
  };
}

/** Compile a Tailwind v4 + @seihouse/ui stylesheet to a single checked-in CSS file. */
async function compileCss(srcFile, outFile, banner, { leanShell = false } = {}) {
  const distPosix = uiDistDir.replace(/\\/g, "/");
  const stylesBlock = leanShell
    ? [
        `@import "${distPosix}/tokens.css";`,
        `@import "${distPosix}/bottom-navigation.css";`,
        `@import "${distPosix}/overlay-scrollbar.css";`,
        `@import "${distPosix}/skin-slots.css";`,
        `@source "${distPosix}/layout/sei-app-shell.js";`,
        `@source "${distPosix}/layout/sei-app-header.js";`,
        `@source "${distPosix}/layout/sei-bottom-navigation.js";`,
        `@source "${distPosix}/primitives/sei-button.js";`,
        `@source "${distPosix}/styles/variants.js";`,
        `@source "${distPosix}/styles/layering.js";`,
      ].join("\n")
    : `@import "${distPosix}/styles.css";`;

  const twPkgDir = dirname(uiReq.resolve("tailwindcss/package.json")).replace(/\\/g, "/");
  const raw = readFileSync(srcFile, "utf8")
    .replace(/@import\s+["']@seihouse\/ui\/styles\.css["']\s*;/g, stylesBlock)
    .replace(/@import\s+["']tailwindcss["']\s*;/g, `@import "${twPkgDir}/index.css";`)
    .replace(
      /@import\s+["']tailwindcss\/([^"']+)["']/g,
      (_m, sub) => `@import "${twPkgDir}/${sub}"`,
    );

  const result = await postcss([tailwindcss({ base: root, optimize: { minify: true } })]).process(
    raw,
    { from: srcFile, to: outFile },
  );
  const css = `${banner}\n${result.css.replace(/\r\n/g, "\n").trimEnd()}\n`;
  writeFileSync(outFile, css, "utf8");
  console.log(`CSS -> ${outFile.slice(root.length + 1)} (${(Buffer.byteLength(css) / 1024).toFixed(1)} KB)`);
}

/** Bundle a browser ESM entry point with esbuild + @seihouse/ui ESM tree-shaking. */
async function bundleBrowser(entryFile, outFile, banner, extraAlias = {}) {
  const built = await esbuild.build({
    entryPoints: [entryFile],
    bundle: true,
    format: "esm",
    platform: "browser",
    target: ["es2022"],
    jsx: "automatic",
    minify: true,
    treeShaking: true,
    define: { "process.env.NODE_ENV": '"production"' },
    nodePaths: resolveNodeModules,
    alias: extraAlias,
    plugins: [uiPackagePlugin()],
    write: false,
  });
  const js = `${banner}\n${built.outputFiles[0].text.replace(/\r\n/g, "\n").trimEnd()}\n`;
  writeFileSync(outFile, js, "utf8");
  console.log(`JS  -> ${outFile.slice(root.length + 1)} (${(Buffer.byteLength(js) / 1024).toFixed(1)} KB)`);
}

/** Render a React component to HTML string for zero-FOUC SSR + static test compatibility. */
async function prerenderComponent(entrySource) {
  const tmp = mkdtempSync(join(tmpdir(), "fontlab-ssr-"));
  const outCjs = join(tmp, "ssr.cjs");
  try {
    await esbuild.build({
      stdin: {
        contents: entrySource,
        resolveDir: join(root, "site/src"),
        loader: "tsx",
      },
      bundle: true,
      format: "cjs",
      platform: "node",
      target: ["node22"],
      jsx: "automatic",
      define: { "process.env.NODE_ENV": '"production"' },
      nodePaths: resolveNodeModules,
      plugins: [uiPackagePlugin()],
      outfile: outCjs,
    });
    const req = createRequire(import.meta.url);
    const mod = req(outCjs);
    return mod.render();
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}

const phase4 = JSON.parse(readFileSync(join(root, "phase4.json"), "utf8"));
const sansVersion = String(phase4.version || "0.43").trim();

// 1. Compile shared Tailwind v4 + @seihouse/ui CSS stylesheets
await compileCss(
  join(root, "site/src/ui.css"),
  join(root, "site/seihouse-ui.css"),
  "/* Generated by site/build_site_ui.mjs from @seihouse/ui + site/src/ui.css — do not edit directly. */",
);
await compileCss(
  join(root, "site/src/shell.css"),
  join(root, "site/shell-ui.css"),
  "/* Generated by site/build_site_ui.mjs from @seihouse/ui + site/src/shell.css — do not edit directly. */",
  { leanShell: true },
);

// 2. Bundle browser ESM apps
await bundleBrowser(
  join(root, "site/src/home-entry.tsx"),
  join(root, "site/home.js"),
  "/* Generated by site/build_site_ui.mjs — do not edit directly. */",
);
await bundleBrowser(
  join(root, "site/src/versions-entry.tsx"),
  join(root, "site/versions/versions.js"),
  "/* Generated by site/build_site_ui.mjs — do not edit directly. */",
);
await bundleBrowser(
  join(root, "site/src/shell-mount.tsx"),
  join(root, "site/shell-mount.js"),
  "/* Generated by site/build_site_ui.mjs — do not edit directly. */",
);

// Keep site/home.css and site/versions/versions.css minimal (referenced by build_site.mjs & version_inventory)
writeFileSync(
  join(root, "site/home.css"),
  "/* Homepage styles are compiled into site/seihouse-ui.css by site/build_site_ui.mjs. */\n",
  "utf8",
);
writeFileSync(
  join(root, "site/versions/versions.css"),
  "/* Version Compare styles are compiled into site/seihouse-ui.css by site/build_site_ui.mjs. */\n",
  "utf8",
);

const themeInitScript = `<script>
    try {
      if (localStorage.getItem('seihouse.home.theme') === 'day') {
        document.documentElement.dataset.theme = 'day';
        document.querySelector('meta[name="color-scheme"]').content = 'light';
        document.querySelector('meta[name="theme-color"]').content = '#f5f4ec';
      }
    } catch {}
  </script>`;

// 3. Prerender index.html (Homepage)
const homeMarkup = await prerenderComponent(`
  import { renderToString } from "react-dom/server";
  import { HomeApp } from "./home-app";
  export function render() {
    return renderToString(<HomeApp sansVersion=${JSON.stringify(sansVersion)} />);
  }
`);

const indexHtml = `<!doctype html>
<html lang="en" data-theme="night">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="description" content="SEIHouse Font Lab: Normal, Title, and Special fonts, interactive Labs, and Current or Legacy downloads.">
  <meta name="color-scheme" content="dark">
  <meta name="theme-color" content="#0f1311">
  ${themeInitScript}
  <title>SEIHouse Font Lab</title>
  <link rel="icon" href="./site/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="./fonts-full.css">
  <link rel="stylesheet" href="./site/seihouse-ui.css">
  <link rel="stylesheet" href="./site/home.css">
</head>
<body>
  <a class="fl-skip" href="#main">Skip to content</a>
  <div id="fontlab-root" data-sans-version="${sansVersion}">${homeMarkup}</div>
  <script type="module" src="./site/home.js"></script>
</body>
</html>
`;
writeFileSync(join(root, "index.html"), indexHtml, "utf8");
console.log(`HTML -> index.html (Sans ${sansVersion}, SSR prerendered)`);

// 4. Prerender site/versions/index.html
const versionsMarkup = await prerenderComponent(`
  import { renderToString } from "react-dom/server";
  import { VersionsApp } from "./versions-app";
  export function render() {
    return renderToString(<VersionsApp />);
  }
`);

const versionsHtml = `<!doctype html>
<html lang="en" data-theme="night">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="description" content="Compare SEIHouse Sans, Display, and Noto across archived versions.">
  <meta name="color-scheme" content="dark">
  <meta name="theme-color" content="#0f1311">
  ${themeInitScript}
  <title>Version Compare — SEIHouse Font Lab</title>
  <link rel="icon" href="../favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="../../fonts-full.css">
  <link rel="stylesheet" href="../seihouse-ui.css">
  <link rel="stylesheet" href="./versions.css">
</head>
<body>
  <a class="fl-skip" href="#main">Skip to content</a>
  <div id="versions-root">${versionsMarkup}</div>
  <script type="module" src="./versions.js"></script>
</body>
</html>
`;
writeFileSync(join(root, "site/versions/index.html"), versionsHtml, "utf8");
console.log("HTML -> site/versions/index.html (SSR prerendered)");

// 5. Bundle App Stress Test (site/app-stress/{app.js,app.css})
await bundleBrowser(
  join(root, "site/app-stress/src/main.tsx"),
  join(root, "site/app-stress/app.js"),
  "/* Generated by site/build_site_ui.mjs — do not edit directly. */",
  { "@seihouse/living-titles": join(root, "display/novel-expanded/runtime/index.js") },
);
const stressCss =
  "/* Generated by site/build_site_ui.mjs — elemental-title.css + src/app.css */\n\n" +
  readFileSync(join(root, "packages/elemental-title/src/elemental-title.css"), "utf8").replace(/\r\n/g, "\n") +
  "\n" +
  readFileSync(join(root, "site/app-stress/src/app.css"), "utf8").replace(/\r\n/g, "\n");
writeFileSync(join(root, "site/app-stress/app.css"), stressCss, "utf8");
console.log(`CSS -> site/app-stress/app.css (${(Buffer.byteLength(stressCss) / 1024).toFixed(1)} KB)`);

// 6. Bundle standalone Elemental Title Lab via its own CI-independent builder
const elementalRes = spawnSync(process.execPath, [join(root, "display/build_elemental_lab.mjs")], {
  stdio: "inherit",
});
if (elementalRes.status !== 0) process.exit(elementalRes.status ?? 1);
