/**
 * Build the app-screen stress test (and shared @seihouse/ui Font Lab UI bundles).
 * Delegates to site/build_site_ui.mjs so @seihouse/ui CSS/JS stay in lockstep.
 */
import { spawnSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = dirname(fileURLToPath(import.meta.url));
const res = spawnSync(process.execPath, [join(dir, 'build_site_ui.mjs')], { stdio: 'inherit' });
if (res.status !== 0) process.exit(res.status ?? 1);
