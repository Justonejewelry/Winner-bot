"""Real service-worker upgrade test; disposable browser profile and local fixtures only."""
import http.server
import json
import os
from pathlib import Path
import sys
import threading
import time

from playwright.sync_api import sync_playwright

OLD_CACHE = 'winner-bot-os-v23'
NEW_CACHE = 'winner-bot-os-v24'
TITLE = 'Offline QA synthetic candidate'
NOTES = 'Synthetic record for service-worker upgrade; no real offer or permission.'


def snapshot(root):
    data = json.loads((root / 'data/discoveries.json').read_text())
    return data['generatedAt'], len(data['items'])


def wait_index(page, expected):
    stamp, count = expected
    page.wait_for_function(
        "expected => typeof discoveryData !== 'undefined' && "
        "discoveryData.generatedAt === expected[0] && discoveryData.items.length === expected[1]",
        arg=[stamp, count],
    )


def wait_storage(page, predicate, arg):
    # wait_for_function can treat the Promise itself as truthy. Evaluate awaits
    # its value, so an unresolved write or worker transition cannot pass.
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if page.evaluate(predicate, arg) is True:
            return
        page.wait_for_timeout(50)
    cache_snapshot(page, 'storage_timeout')
    raise AssertionError(f'Expected storage state not reached: {arg}')


def wait_cache(page, current, retired=None):
    wait_storage(page,
        """async keys => {
          const names=await caches.keys();
          return names.includes(keys[0]) && (!keys[1] || !names.includes(keys[1])) &&
            navigator.serviceWorker.controller?.state === 'activated' &&
            (!keys[1] || navigator.serviceWorker.controller !== window.preUpgradeController);
        }""",
        arg=[current, retired],
    )


def wait_cached_index(page, cache_name, stamp):
    wait_storage(page,
        """async args => {
          try {
            const response=await caches.match('./data/discoveries.json',
                {cacheName:args[0],ignoreSearch:true});
            if (!response) return false;
            return (await response.json()).generatedAt===args[1];
          } catch (_) { return false; }
        }""",
        arg=[cache_name, stamp],
    )


def cache_snapshot(page, phase):
    """Inspect existing caches without creating missing ones or fetching data."""
    try:
        state = page.evaluate("""async () => {
          const names = await caches.keys();
          const snapshots = [];
          for (const cacheName of names) {
            const options = {cacheName, ignoreSearch:true};
            const shell = await caches.match('./index.html', options);
            const data = await caches.match('./data/discoveries.json', options);
            snapshots.push({cacheName, shell:shell?.status, index:data?.status,
                            generatedAt:data ? (await data.json()).generatedAt : null});
          }
          return {snapshots, controlled:!!navigator.serviceWorker.controller,
                  online:navigator.onLine};
        }""")
    except Exception as exc:
        state = {'diagnostic_error':str(exc)}
    print('CACHE_SNAPSHOT', phase, json.dumps(state), flush=True)


def offline_diagnostics(page, responses, failures, errors, expected):
    """Report separate evidence on a disposable profile; never print real records."""
    try:
        state = page.evaluate("""async (title) => {
          let cache = null, cacheError = '';
          try {
            const r = await caches.match('./data/discoveries.json',
                {cacheName:'winner-bot-os-v24', ignoreSearch:true});
            if(r){const j=await r.json();cache={status:r.status,stamp:j.generatedAt,count:j.items?.length}}
          }catch(e){cacheError=String(e)}
          let index=null,record=false;
          try { index={state:discoveryLoadState,error:discoveryLoadError,stamp:discoveryData.generatedAt,count:discoveryData.items?.length}; }catch(e){index={error:String(e)}}
          try {record=!!JSON.parse(localStorage.getItem('fve-v1')||'{}').opportunities?.find(x=>x.title===title)}catch(e){}
          return {controller:navigator.serviceWorker.controller?.scriptURL||null,online:navigator.onLine,cache,cacheError,index,record,
            choice:document.querySelector('#cvDialog')?.open??null,clearView:document.documentElement.getAttribute('data-cv-color'),
            statusText:document.querySelector('#discoveryMeta')?.textContent?.slice(0,240)||null};
        }""", TITLE)
    except Exception as exc:
        state = {'diagnostic_error':str(exc)}
    print('OFFLINE_DIAGNOSTICS '+json.dumps({'expected':list(expected),'state':state,'responses':responses[-12:],'request_failures':failures[-12:],'page_errors':errors[-12:]}, default=str), flush=True)


def saved_record(page):
    return page.evaluate(
        "(title) => JSON.parse(localStorage.getItem('fve-v1') || '{}')"
        ".opportunities?.find(item => item.title === title) || null",
        TITLE,
    )


def assert_preserved(page, original):
    current = saved_record(page)
    assert current, 'Synthetic candidate was lost'
    for key in ('id', 'title', 'status', 'notes'):
        assert current.get(key) == original.get(key), (key, current.get(key), original.get(key))


def run(old_root, new_root):
    old, new = snapshot(old_root), snapshot(new_root)
    root = {'path': old_root}

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(root['path']), **kwargs)

        def end_headers(self):
            # Prevent HTTP cache from concealing the service-worker version change.
            self.send_header('Cache-Control', 'no-store')
            super().end_headers()

        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{server.server_port}/'

    try:
        with sync_playwright() as p:
            options = {'executable_path': os.environ['CHROMIUM_PATH']} if os.environ.get('CHROMIUM_PATH') else {}
            browser = p.chromium.launch(headless=True, **options)
            context = browser.new_context(viewport={'width':390,'height':844}, service_workers='allow')
            errors = []
            page = context.new_page()
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(base+'?view=board', wait_until='networkidle')
            wait_cache(page, OLD_CACHE)
            page.reload(wait_until='networkidle')
            wait_index(page, old)
            wait_cached_index(page, OLD_CACHE, old[0])
            page.locator('#addOpp').click()
            page.locator('#oppTitle').fill(TITLE)
            page.locator('#oppStatus').select_option('candidate')
            page.locator('#oppNotes').fill(NOTES)
            page.get_by_role('button', name='Save opportunity', exact=True).click()
            page.locator('#oppDialog').wait_for(state='hidden')
            original = saved_record(page)
            assert original and original['status']=='candidate' and original['notes']==NOTES
            print('PASS: pre-release v23 worker controlled page, cached index and saved synthetic candidate.')

            # Same origin, different published files. Force the ordinary update check, not cache writes.
            root['path'] = new_root
            page.evaluate("async () => { window.preUpgradeController=navigator.serviceWorker.controller; const reg=await navigator.serviceWorker.ready; await reg.update(); }")
            wait_cache(page, NEW_CACHE, OLD_CACHE)
            page.goto(base+'?view=discoveries', wait_until='networkidle')
            page.locator('#cvDialog').wait_for(state='visible')
            page.locator('#cvChooseClear').click()
            page.locator('#cvColor').select_option('yellow')
            page.locator('#cvSize').select_option('32')
            page.locator('#cvSave').click()
            page.locator('#cvSkip').click()
            page.locator('#cvNav').select_option('discoveries')
            wait_index(page, new)
            wait_cached_index(page, NEW_CACHE, new[0])
            assert_preserved(page, original)
            assert page.locator('html').get_attribute('data-cv-color')=='yellow'
            assert page.locator('#discoveryList .evidence-card').count() > 0
            print('PASS: v24 activated, old cache removed, app loaded current evidence and preserved local record.')

            # Reopen in a new tab of the same isolated profile, with the network disabled.
            cache_snapshot(page, 'before_network_disable')
            context.set_offline(True)
            page.close()
            page = context.new_page()
            page.on('pageerror', lambda e: errors.append(str(e)))
            responses, failures = [], []
            page.on('response', lambda res: responses.append({'url':res.url,'status':res.status,'from_service_worker':res.from_service_worker}) if 'discoveries.json' in res.url or 'discovery-evidence.js' in res.url or '?view=discoveries' in res.url else None)
            page.on('requestfailed', lambda req: failures.append({'url':req.url,'error':req.failure}))
            try:
                page.goto(base+'?view=discoveries', wait_until='domcontentloaded')
                wait_index(page, new)
            finally:
                cache_snapshot(page, 'reopened_tab')
                offline_diagnostics(page, responses, failures, errors, new)
            assert_preserved(page, original)
            assert page.locator('html').get_attribute('data-cv-color')=='yellow'
            assert page.locator('#cvDialog').is_hidden()
            page.locator('#cvNav').select_option('discoveries')
            assert page.locator('#discoveryList .evidence-card').count() > 0
            print('PASS: offline reopen loaded cached evidence, ClearView setting and synthetic record.')

            context.set_offline(False)
            with page.expect_response(lambda res: '/data/discoveries.json?' in res.url) as response:
                page.locator('#discoveryReload').click()
            assert response.value.ok
            page.wait_for_function("discoveryLoadState === 'loaded'")
            wait_index(page, new)
            assert_preserved(page, original)
            assert not errors, errors
            print('PASS: reconnect and reload index succeeded; no JS page errors or record loss.')
            context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python3 tests/os-offline-upgrade.py OLD_WEB_ROOT NEW_WEB_ROOT')
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
