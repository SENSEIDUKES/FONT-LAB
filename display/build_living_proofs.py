"""Generate reviewed per-cut title proofs through the Lab's prepared frame renderer."""
import html
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from playwright.sync_api import sync_playwright
from display.living_build import profiles_for_lab


def build():
    """Write transparent SVGs and an accessible responsive gallery for all certified cuts."""
    profiles=profiles_for_lab()['profiles']
    if len(profiles)!=4 or not all(profile.get('certified') for profile in profiles):
        raise ValueError('All four profiles must be certified before publishing animated proofs')
    destination=ROOT/'docs/proofs/display-step6';destination.mkdir(parents=True,exist_ok=True)
    cards=[]
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page()
        page.goto((HERE/'lab/index.html').as_uri());page.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)");page.wait_for_function('LivingTitleUI.inspect().prepared')
        for profile in profiles:
            cut=profile['cut'];slug=cut.lower()
            page.locator(f'#presets [data-p="{cut}"]').click()
            for kind,text,cpsp in (('caps','LA AV THE LAST LOTUS',True),('mixed','A Quiet Bloom',False)):
                page.locator('#t-title').fill(text);page.locator('#cpsp').set_checked(cpsp)
                page.locator('#lt-prepare').click();page.wait_for_function('LivingTitleUI.inspect().prepared && !LivingTitleUI.inspect().busy')
                svg=page.evaluate('LivingTitles.animatedSVG(LivingTitleUI.snapshot(),"#eef1f6",1080)')
                file=f'{slug}-{kind}.svg';(destination/file).write_text(svg+'\n',encoding='utf-8',newline='\n')
                cards.append(f'<article><h2>{html.escape(cut)} · {kind}</h2><p>{html.escape(profile["id"])} · '
                             f'+{profile["thickness"]*100}% thickness / +{profile["slant"]}° slant / +{profile["penAngle"]}° pen · '
                             f'{"cpsp on" if cpsp else "cpsp off"}</p><img src="{file}" loading="lazy" alt="{html.escape(text)} in {cut}">'
                             f'<a href="{file}" download>Download transparent animated SVG</a></article>')
        browser.close()
    (destination/'index.html').write_text('''<!doctype html><html lang="en" data-theme="night"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="dark"><meta name="theme-color" content="#0f1311">
<link rel="icon" href="../../../site/favicon.svg" type="image/svg+xml">
<title>Living Title proofs · SEIHouse</title>
<link rel="stylesheet" href="../../../site/shell-ui.css">
<script type="module" src="../../../site/shell-mount.js"></script>
<style>*{box-sizing:border-box}body{margin:0;background:var(--sh-page-background,#0f1115);color:var(--sh-text-primary,#eef1f6);font:14px/1.45 system-ui}
.proofs-wrap{max-width:1120px;margin:auto;padding:12px 14px 24px;display:grid;gap:12px}
.proofs-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px}
.proofs-head h1{font-size:18px;margin:0}
.proofs-head p{margin:0;font-size:12px;color:var(--sh-text-muted,#9aa3b2)}
.proofs-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
@media(max-width:720px){.proofs-grid{grid-template-columns:1fr}}
.proofs-grid article{border:1px solid var(--sh-border,#3c4457);border-radius:14px;padding:14px;background:var(--sh-surface,#151922);min-width:0;display:grid;gap:8px}
.proofs-grid h2{font-size:15px;margin:0}
.proofs-grid p{margin:0;font-size:12px;color:var(--sh-text-muted,#9aa3b2);overflow-wrap:anywhere}
.proofs-grid img{display:block;width:100%;height:auto;max-height:220px;margin:4px 0}
.proofs-grid a{color:var(--fl-display,#d98a5b);font-size:12.5px;font-weight:600;text-decoration:none}
.proofs-grid a:hover{text-decoration:underline}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto}}</style></head><body>
<div data-slot="app-shell" data-fontlab-shell data-base="../../../" data-active="lab" data-context="SVG Proofs" data-back-href="../../../index.html#fonts/special" data-theme-mode="none" class="fl-app-shell">
<header data-slot="app-shell-header"></header>
<main data-slot="app-shell-main">
<div class="proofs-wrap">
<div class="proofs-head"><h1>Living Titles · reviewed cuts</h1><p>120 BPM · 4 beats · 2 s · 30 FPS · 1080 px</p></div>
<div class="proofs-grid">'''+''.join(cards)+'''</div>
</div></main>
<footer data-slot="app-shell-footer"></footer>
</div></body></html>
''',encoding='utf-8',newline='\n')
    print(f'Living proofs: {len(cards)} SVGs -> {destination.relative_to(ROOT)}')


if __name__=='__main__':build()
