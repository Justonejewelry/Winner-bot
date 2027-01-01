"""Pinned deployed-v24 -> design-v24 rehearsal, using only disposable profiles."""
import http.server
import json
import os
from pathlib import Path
import runpy
import sys
import threading
from datetime import datetime, timedelta, timezone

from playwright.sync_api import sync_playwright

# Reuse the existing read-only diagnostics and record assertions without running its v23 test.
legacy = runpy.run_path(str(Path(__file__).with_name('os-offline-upgrade.py')))
wait_cache = legacy['wait_cache']
wait_storage = legacy['wait_storage']
wait_index = legacy['wait_index']
wait_cached_index = legacy['wait_cached_index']
cache_snapshot = legacy['cache_snapshot']
offline_diagnostics = legacy['offline_diagnostics']
snapshot = legacy['snapshot']
saved_record = legacy['saved_record']
assert_preserved = legacy['assert_preserved']
TITLE, NOTES = legacy['TITLE'], legacy['NOTES']
CACHE = legacy['NEW_CACHE']
MARK = 'assets/chica-map-green.svg'


def stamp_fixtures(old_root, new_root):
    """Only change generatedAt in staged copies; no Sw/JS changes or cache injection."""
    public_data = json.loads((old_root / 'data/discoveries.json').read_text())
    now = datetime.now(timezone.utc)
    for root, stamp in ((old_root, now - timedelta(minutes=1)), (new_root, now)):
        fixture = dict(public_data, generatedAt=stamp.isoformat())
        (root / 'data/discoveries.json').write_text(json.dumps(fixture))


def assert_mascot(page):
    mark = page.locator('header .brandmark img')
    assert mark.get_attribute('src') == MARK
    mark.evaluate("img => img.decode()")
    pixels = mark.evaluate("""img => {
      const canvas=document.createElement('canvas'); canvas.width=canvas.height=512;
      const ctx=canvas.getContext('2d'); ctx.drawImage(img,0,0,512,512);
      return [[150,270],[255,70],[300,300]].map(([x,y])=>Array.from(ctx.getImageData(x,y,1,1).data));
    }""")
    for actual, expected in zip(pixels, ([53,208,127,255], [255,255,255,255], [0,0,0,255])):
        assert all(abs(a-b) <= 3 for a,b in zip(actual,expected)), pixels
    assert mark.evaluate('img => img.naturalWidth') == 512
    print('OFFLINE_MASCOT_PIXELS', json.dumps(pixels), flush=True)


def assert_clearview(page, original):
    assert_preserved(page, original)
    assert page.locator('html').get_attribute('data-cv-color') == 'yellow'
    assert page.locator('#cvDialog').is_hidden()
    settings = page.evaluate("JSON.parse(localStorage.getItem('chica.clearview.v1'))")
    assert settings['size'] == '32' and settings['color'] == 'yellow', settings
    page.locator('#cvNav').select_option('discoveries')
    assert page.locator('#discoveryList .evidence-card').count() > 0


def run_arm(browser, old_root, new_root, refresh):
    arm = 'after_online_refresh' if refresh else 'immediate_after_activation'
    old, new = snapshot(old_root), snapshot(new_root)
    root = {'path':old_root}

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(root['path']), **kwargs)
        def end_headers(self):
            self.send_header('Cache-Control', 'no-store')
            super().end_headers()
        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{server.server_port}/'
    context = browser.new_context(viewport={'width':390,'height':844}, service_workers='allow')
    errors, responses, failures = [], [], []

    def watch(page):
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('response', lambda r: responses.append({
            'url':r.url, 'status':r.status, 'from_service_worker':r.from_service_worker
        }) if any(x in r.url for x in ('discoveries.json', 'discovery-evidence.js', MARK, '?view=discoveries')) else None)
        page.on('requestfailed', lambda r: failures.append({'url':r.url, 'error':r.failure}))

    try:
        page = context.new_page()
        watch(page)
        page.goto(base+'?view=board', wait_until='networkidle')
        wait_cache(page, CACHE)
        page.reload(wait_until='networkidle')
        page.locator('#cvDialog').wait_for(state='visible')
        page.locator('#cvChooseStandard').click()
        wait_index(page, old)
        wait_cached_index(page, CACHE, old[0])
        page.locator('#addOpp').click()
        page.locator('#oppTitle').fill(TITLE)
        page.locator('#oppStatus').select_option('candidate')
        page.locator('#oppNotes').fill(NOTES)
        page.get_by_role('button', name='Save opportunity', exact=True).click()
        page.locator('#oppDialog').wait_for(state='hidden')
        original = saved_record(page)
        assert original and original['status']=='candidate' and original['notes']==NOTES
        page.locator('#cvOpen').click()
        page.locator('#cvChooseClear').click()
        page.locator('#cvColor').select_option('yellow')
        page.locator('#cvSize').select_option('32')
        page.locator('#cvSave').click()
        page.locator('#cvSkip').click()
        assert_clearview(page, original)
        cache_snapshot(page, arm+'_old_warmed')

        # Deploy #43 at same origin; the cache already exists. Await actual controller identity change.
        root['path'] = new_root
        page.evaluate("""async () => {
          window.preUpgradeController=navigator.serviceWorker.controller;
          const reg=await navigator.serviceWorker.ready; await reg.update();
        }""")
        wait_storage(page, """async cacheName => {
          const ctl=navigator.serviceWorker.controller;
          return ctl?.state==='activated' && ctl!==window.preUpgradeController &&
            (await caches.keys()).includes(cacheName);
        }""", CACHE)
        print('SAME_CACHE_ACTIVATED',arm,flush=True)
        # No fetch and no artificial warming in immediate arm. Check existing shell/logo entries read-only.
        installed=page.evaluate("""async ([cacheName,mark]) => {
          const opts={cacheName,ignoreSearch:true};
          const shell=await caches.match('./index.html',opts);
          const logo=await caches.match('./'+mark,opts);
          return {shell:!!shell?.ok && (await shell.text()).includes(mark), logo:!!logo?.ok};
        }""",[CACHE,MARK])
        assert installed == {'shell':True,'logo':True}, installed
        if refresh:
            page.goto(base+'?view=discoveries',wait_until='networkidle')
            wait_index(page,new)
            wait_cached_index(page,CACHE,new[0])
            assert_clearview(page,original)
        expected = new if refresh else old
        wait_cached_index(page,CACHE,expected[0])
        cache_snapshot(page,arm+'_before_offline')
        context.set_offline(True)
        page.close()
        assert not context.pages, 'Final tab must actually be closed'
        responses.clear()
        failures.clear()
        page=context.new_page()
        watch(page)
        try:
            page.goto(base+'?view=discoveries',wait_until='domcontentloaded')
            wait_index(page,expected)
            assert_clearview(page,original)
            assert_mascot(page)
            assert not page.evaluate('navigator.onLine')
            assert any(MARK in r['url'] and r['status']==200 and r['from_service_worker'] for r in responses), responses
            print('PASS: same-cache offline shell, mascot, evidence, prior record and ClearView',arm,flush=True)
        finally:
            cache_snapshot(page,arm+'_reopened')
            offline_diagnostics(page,responses,failures,errors,expected)

        context.set_offline(False)
        with page.expect_response(lambda res:'/data/discoveries.json?' in res.url) as response:
            page.locator('#discoveryReload').click()
        assert response.value.ok
        wait_index(page,new)
        wait_cached_index(page,CACHE,new[0])
        assert_clearview(page,original)
        assert not errors, errors
        print('PASS: same-cache reconnect',arm,flush=True)
    finally:
        context.close()
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('Usage: python3 tests/os-same-cache-upgrade.py OLD_V24_ROOT DESIGN_V24_ROOT')
    old_root,new_root=map(lambda x:Path(x).resolve(),sys.argv[1:])
    stamp_fixtures(old_root,new_root)
    results=[]
    with sync_playwright() as p:
        options={'executable_path':os.environ['CHROMIUM_PATH']} if os.environ.get('CHROMIUM_PATH') else {}
        browser=p.chromium.launch(headless=True,**options)
        try:
            for refresh in (False,True):
                try:
                    run_arm(browser,old_root,new_root,refresh)
                    results.append(True)
                except Exception:
                    import traceback
                    traceback.print_exc()
                    results.append(False)
        finally:
            browser.close()
    print('SAME_CACHE_UPGRADE_RESULT',json.dumps(results),flush=True)
    assert all(results), results
