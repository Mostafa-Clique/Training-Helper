"""Check the "Steps from your phone" card: website fallback, and the phone app flow with a fake native bridge.

The fake stands in for the app's Steps plugin (ios/App/App/StepsPlugin.swift, android/.../StepsPlugin.kt) the way Capacitor exposes it:
window.Capacitor.nativePromise('Steps', method, options).  Usage: python3 tools/steps_check.py [/path/to/chrome]
"""
import asyncio, datetime, os, subprocess, sys, time
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FAKE = """
(() => {
  const iso = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  window.__calls = [];
  window.Capacitor = {
    isNativePlatform: () => true, getPlatform: () => 'ios',
    nativePromise: (plugin, method, opts) => {
      window.__calls.push(plugin + '.' + method);
      if (plugin !== 'Steps') return Promise.reject(new Error('no plugin'));
      if (method === 'available') return Promise.resolve({available: true, source: 'apple-health'});
      if (method === 'request') return Promise.resolve({granted: true});
      if (method === 'daily') {
        const days = [], d = new Date(opts.to + 'T12:00:00');
        for (let i = 0; i < 10; i++) { days.push({date: iso(d), steps: 5000 + i * 100}); d.setDate(d.getDate() - 1); }
        return Promise.resolve({days});
      }
      return Promise.resolve({});
    }
  };
})();
"""

async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8766', '--directory', os.path.join(ROOT, 'site')],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    bad = []
    try:
        async with async_playwright() as p:
            kw = {'executable_path': sys.argv[1]} if len(sys.argv) > 1 else {}
            b = await p.chromium.launch(**kw)
            # 1. website: no bridge, so the card explains and offers no button, and no dialog opens
            pg = await b.new_page()
            errors = []
            pg.on('pageerror', lambda e: errors.append(str(e)))
            await pg.goto('http://localhost:8766/index.html#dashboard')
            await pg.wait_for_timeout(800)
            web = await pg.inner_text('#ph-body')
            if 'website cannot read' not in web: bad.append('web card text: ' + web)
            if await pg.locator('#ph-allow').count(): bad.append('web card shows an allow button')
            if await pg.evaluate("document.getElementById('ph-ask').open"): bad.append('web opened the consent dialog')
            await pg.close()
            # 2. phone app: first launch asks once, allow reads totals, a recorded day fills, typed steps stay
            ctx = await b.new_context()
            await ctx.add_init_script(FAKE)
            pg = await ctx.new_page()
            pg.on('pageerror', lambda e: errors.append(str(e)))
            today = datetime.date.today()
            y = today - datetime.timedelta(days=1)
            await pg.goto('http://localhost:8766/index.html')
            await pg.evaluate("""([a, b]) => { const s = JSON.parse(localStorage.getItem('m12.state') || 'null') || {days: {}, base: {}};
                s.days[1] = {done: true, date: a, ts: 1}; s.days[2] = {done: true, date: b, steps: 1234, ts: 1};
                localStorage.setItem('m12.state', JSON.stringify(s)); }""", [y.isoformat(), today.isoformat()])
            await pg.goto('http://localhost:8766/index.html')   # first launch opens on the plan page
            await pg.reload()
            await pg.wait_for_timeout(800)
            if not await pg.evaluate("document.getElementById('ph-ask').open"): bad.append('app did not ask on first launch')
            if not await pg.is_visible('#ph-ask-yes'): bad.append('consent question is open but not visible on the plan page')
            await pg.click('#ph-ask-yes', timeout=3000)
            await pg.wait_for_timeout(500)
            await pg.click('#prefs summary', timeout=3000)   # the page answers taps again
            await pg.wait_for_timeout(500)
            st = await pg.evaluate("JSON.parse(localStorage.getItem('m12.state'))")
            if st['days']['1'].get('steps') != 5100 or st['days']['1'].get('stepsSrc') != 'phone': bad.append('day 1 not filled: ' + str(st['days']['1']))
            if st['days']['2'].get('steps') != 1234: bad.append('typed steps overwritten: ' + str(st['days']['2']))
            card = await pg.inner_text('#ph-body')
            if 'Apple Health' not in card or '5,000' not in card: bad.append('app card: ' + card)
            await pg.reload()
            await pg.wait_for_timeout(600)
            if await pg.evaluate("document.getElementById('ph-ask').open"): bad.append('asked again after a choice')
            await pg.evaluate("location.hash = '#day-3'")
            await pg.wait_for_timeout(600)
            await pg.evaluate("document.getElementById('t-rec') && document.getElementById('t-rec').click()")
            v = await pg.input_value('#r-steps')
            hint = await pg.inner_text('#r-steps-src')
            if v != '5000' or 'Apple Health' not in hint: bad.append('record form prefill: %r %r' % (v, hint))
            await pg.evaluate("location.hash = '#dashboard'")
            await pg.wait_for_timeout(400)
            await pg.click('#ph-stop')
            await pg.wait_for_timeout(300)
            if not await pg.locator('#ph-allow').count(): bad.append('stop did not return to the allow button')
            st = await pg.evaluate("JSON.parse(localStorage.getItem('m12.state'))")
            if st['days']['1'].get('steps') != 5100: bad.append('stop removed saved steps')
            # 3. Arabic: the card is translated
            await pg.evaluate("localStorage.setItem('m12.lang', JSON.stringify('ar'))")
            await pg.reload()
            await pg.wait_for_timeout(600)
            if 'Health' not in await pg.inner_text('#ph-body') or 'هاتفك' not in await pg.inner_text('#phone-steps h3'): bad.append('arabic card not translated')
            await b.close()
            bad += ['script error: ' + e for e in errors]
    finally:
        srv.terminate()
    print('\n'.join(bad) or 'steps card: all checks passed')
    return 1 if bad else 0

sys.exit(asyncio.run(main()))
