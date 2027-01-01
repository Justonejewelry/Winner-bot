"""Real service-worker transport regression; localhost, synthetic records, disposable profiles."""
import argparse
import http.server
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import socket
import subprocess
import threading
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

LEGACY_COMMIT = '5a49b3e248680facef962fc7cee17efd86e6e31e'
CACHE = 'winner-bot-os-v24'
MARKER = 'X-Chica-Discovery-Source'
TITLE = 'Synthetic transport QA sample'
URL = 'https://example.test/qa-sample'


def run(root, legacy_worker):
    stamp = datetime.now(timezone.utc).isoformat()
    report = {'generatedAt': stamp, 'items': [{
        'id': 'transport-qa', 'title': TITLE, 'url': URL, 'category': 'Free sample',
        'status': 'listed', 'source': 'Synthetic fixture', 'dateState': 'none',
        'changeStatus': 'new', 'eligibility': 'unknown', 'qualityScore': 60,
        'evidence': {'schemaVersion': 1, 'sourceKind': 'third-party-listing',
                     'costState': 'unknown', 'deadlineState': 'not-reported'}
    }], 'sources': [], 'errors': [], 'intelligence': {
        'schemaVersion': 1, 'summary': {'new': 1, 'records': 1,
                                        'sourcesChecked': 1, 'sourcesHealthy': 1},
        'sourceHealth': [], 'history': []
    }}
    payload = json.dumps(report).encode()
    current = (root / 'sw.js').read_bytes()
    state = {'worker': legacy_worker, 'data': 'drop'}

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(root), **kwargs)

        def log_message(self, *_):
            pass

        def end_headers(self):
            self.send_header('Cache-Control', 'no-store')
            super().end_headers()

        def respond(self, body, content_type):
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == '/bootstrap.html':
                self.respond(b'<!doctype html><title>Local SW fixture</title>', 'text/html')
            elif path == '/sw.js':
                self.respond(state['worker'], 'text/javascript')
            elif path == '/data/discoveries.json':
                if state['data'] == 'drop':
                    # Real transport failure with navigator.onLine still true.
                    self.close_connection = True
                    self.connection.shutdown(socket.SHUT_RDWR)
                    self.connection.close()
                elif state['data'] == 'http':
                    self.send_error(503, 'Synthetic service outage')
                else:
                    self.respond(payload, 'application/json')
            else:
                super().do_GET()

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{server.server_port}/'

    def count(page):
        return page.evaluate("(url) => db.sampleRequests.filter(x => x.url === url).length", URL)

    def assert_cached(page, expected_count):
        assert page.evaluate('navigator.onLine'), 'Failure must not simulate browser offline'
        assert page.evaluate('discoveryLoadState') == 'loaded'
        assert page.evaluate('discoveryData.generatedAt') == stamp
        assert page.evaluate('intelFresh()') is False, 'Cached payload mistaken for fresh network response'
        assert count(page) == expected_count, 'Cached data imported a new sample'
        assert page.locator('#osIntelReview').is_disabled()
        assert page.locator('#importTopBtn').count() == 0
        assert page.evaluate('importTopRecommendations()') == 0
        assert 'Cached / stale' in page.locator('#discoveryMeta').text_content()
        page.evaluate("tab('discoveries')")
        page.locator('#discoverySearch').fill(TITLE)
        assert page.locator('#discoveryList article').filter(has_text=TITLE).count() == 1

    try:
        with sync_playwright() as p:
            options = {'executable_path': os.environ['CHROMIUM_PATH']} if os.environ.get('CHROMIUM_PATH') else {}
            browser = p.chromium.launch(headless=True, **options)
            context = browser.new_context(viewport={'width': 390, 'height': 844}, service_workers='allow')
            errors = []
            page = context.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(base + 'bootstrap.html')
            page.evaluate("async () => { await navigator.serviceWorker.register('/sw.js'); await navigator.serviceWorker.ready; }")
            page.wait_for_function('!!navigator.serviceWorker.controller')
            # A recent cached payload deliberately not yet present in local records.
            page.evaluate("""async args => {
                const c=await caches.open(args[0]);
                await c.put('/data/discoveries.json',new Response(args[1],{headers:{'Content-Type':'application/json'}}));
            }""", [CACHE, payload.decode()])
            def trace(response):
                if urlsplit(response.url).path == '/data/discoveries.json':
                    print('Discovery response', response.status, response.from_service_worker,
                          response.headers.get(MARKER.lower()), flush=True)
            page.on('response', trace)
            page.goto(base + '?view=discoveries', wait_until='networkidle')
            page.locator('#cvChooseStandard').click()
            page.wait_for_function("discoveryLoadState === 'loaded'")
            assert_cached(page, 0)
            print('PASS: legacy controlling worker, unmarked cached response: read-only and no fresh imports.')

            # Install the updated worker via normal same-origin update flow.
            state['worker'] = current
            page.evaluate("""async () => {
                const reg=await navigator.serviceWorker.ready;
                window.previousWorker=navigator.serviceWorker.controller;
                await reg.update();
            }""")
            page.wait_for_function("""() => {
                const worker=navigator.serviceWorker.controller;
                return worker && worker!==window.previousWorker && worker.state==='activated';
            }""")
            assert page.evaluate("""async marker => {
                try {
                    const response=await fetch('/data/discoveries.json?probe='+Date.now(),{cache:'no-store'});
                    return response.headers.get(marker)==='cache';
                } catch (_) { return false; }
            }""", MARKER) is True, 'Activated worker did not label cached probe'
            assert page.evaluate('loadDiscoveries()') is True
            assert_cached(page, 0)
            assert page.evaluate('discoveryTransport') == 'cache', 'Updated worker must identify cached responses'
            print('PASS: updated worker marks transport fallback as cache; sample and top import blocked.')

            state['data'] = 'network'
            assert page.evaluate('loadDiscoveries()') is True
            assert page.evaluate('intelFresh()') is True, page.evaluate(
                '({source:discoveryTransport, online:navigator.onLine, state:discoveryLoadState, age:Date.now()-Date.parse(discoveryData.generatedAt)})'
            )
            assert count(page) == 1, 'Fresh network response should allow one local candidate'
            assert page.evaluate("""async marker => {
                const response=await fetch('/data/discoveries.json?probe='+Date.now(),{cache:'no-store'});
                return response.headers.get(marker)==='network';
            }""", MARKER)
            print('PASS: recovery returns network-marked snapshot, imports exactly once.')

            state['data'] = 'http'
            assert page.evaluate('loadDiscoveries()') is False
            assert page.evaluate('intelFresh()') is False
            assert count(page) == 1
            print('PASS: HTTP failure does not claim fresh data or change existing local sample.')

            state['data'] = 'drop'
            assert page.evaluate('loadDiscoveries()') is True
            assert_cached(page, 1)
            context.set_offline(True)
            page.reload(wait_until='domcontentloaded')
            page.wait_for_function("discoveryLoadState === 'loaded'")
            assert not page.evaluate('intelFresh()')
            assert count(page) == 1
            assert not errors, errors
            context.close()

            # No controlling service worker: direct, no-store network load continues to work.
            state['data'] = 'network'
            direct = browser.new_context(service_workers='block')
            page = direct.new_page()
            page.goto(base, wait_until='networkidle')
            page.locator('#cvChooseStandard').click()
            assert page.evaluate('intelFresh()') is True
            assert count(page) == 1
            direct.close()
            browser.close()
            print('PASS: offline reopen preserves local record; direct network without worker stays fresh.')
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--legacy-worker', type=Path, help='Pinned legacy worker for isolated local checkout')
    args = parser.parse_args()
    root = Path.cwd()
    old = args.legacy_worker.read_bytes() if args.legacy_worker else subprocess.check_output(
        ['git', 'show', f'{LEGACY_COMMIT}:sw.js'], cwd=root)
    run(root, old)
