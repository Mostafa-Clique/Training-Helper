"""Smoke test: serve site/ and open the plan, all 84 day pages and the dashboard in headless Chrome.

Needs Playwright and a Chrome/Chromium binary:  python3 tools/browser_check.py [/path/to/chrome]
"""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']

async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8765', '--directory', os.path.join(ROOT, 'site')],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            kw = {'executable_path': sys.argv[1]} if len(sys.argv) > 1 else {}
            b = await p.chromium.launch(args=ARGS, **kw)
            pg = await b.new_page(viewport={'width': 1280, 'height': 900})
            errors = []
            pg.on('pageerror', lambda e: errors.append(str(e)))
            failed = []
            pg.on('requestfailed', lambda r: failed.append(r.url) if 'localhost' in r.url else None)
            pg.on('response', lambda r: failed.append(str(r.status) + ' ' + r.url) if 'localhost' in r.url and r.status >= 400 and 'favicon' not in r.url else None)
            await pg.goto('http://localhost:8765/index.html', wait_until='load')
            await pg.wait_for_timeout(1500)
            assert await pg.is_hidden('#stage-msg'), 'plan viewer did not load a model'
            empty = []
            for g in range(1, 85):
                await pg.evaluate("g => { location.hash = '#day-' + g }", g)
                await pg.wait_for_timeout(60)
                name = await pg.inner_text('#d-name')
                steps = await pg.locator('#p-queue [data-step]').count()
                if not name or (steps == 0 and g % 28 != 0):
                    empty.append(g)
            await pg.evaluate("location.hash = '#day-1'")
            await pg.wait_for_timeout(800)
            await pg.click('#p-main')
            await pg.wait_for_timeout(1500)
            clock = await pg.inner_text('#p-clock')
            await pg.click('#p-main')
            await pg.evaluate("location.hash = '#dashboard'")
            await pg.wait_for_timeout(600)
            charts = await pg.locator('#view-dash svg').count()
            await b.close()
            print('day pages without steps:', empty or 'none')
            print('timer after 1.5 s:', clock, '| dashboard charts:', charts)
            print('failed requests:', failed or 'none')
            print('script errors:', errors or 'none')
            return 1 if (errors or empty or failed or charts < 7) else 0
    finally:
        srv.terminate()

sys.exit(asyncio.run(main()))
