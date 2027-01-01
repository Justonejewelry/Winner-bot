/* Synthetic, offline unit tests of app and worker transport handling. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync('index.html', 'utf8');
const marker = 'X-Chica-Discovery-Source';
const stamp = new Date().toISOString();
const payload = { generatedAt: stamp, items: [], errors: [] };
const extract = (start, end) => {
  const a = html.indexOf(start), b = html.indexOf(end, a);
  assert(a >= 0 && b > a);
  return html.slice(a, b);
};

async function appCases() {
  const elements = new Map();
  const navigator = { onLine: true, serviceWorker: { controller: null } };
  const ctx = {
    navigator, discoveryData: { items: [] }, discoveryLoadState: 'idle',
    discoveryLoadError: '', discoveryTransport: 'unknown',
    $: key => { if (!elements.has(key)) elements.set(key, {}); return elements.get(key); },
    renderToday() {}, relativeScanTime() {}, discoveryHealth() {}, healthText() {},
    scanWarningDetails() {}, renderRetainedSources() {}, renderSamples() {},
    renderDiscoveryList() {}, renderSweepstakes() {}, save() {},
    importSampleDiscoveries: () => ({fresh: ctx.intelFresh(), added: 0, updated: 0, expired: 0, fee: 0}),
    topDiscoveryRecommendations: () => { throw Error('stale top import escaped guard'); }
  };
  vm.createContext(ctx);
  vm.runInContext(extract('function discoveryRecordSummary(', 'function updateScanMeta(') +
    extract('function sampleImportSummary(', '/* CC-004:') +
    extract('async function loadDiscoveries(){', 'function normalizeUrl(') +
    extract('function intelFresh(', 'function intelChanged(') +
    extract('function importTopRecommendations(){', 'function sampleReviewCandidates('), ctx);
  async function check(source, before, after, expected) {
    navigator.serviceWorker.controller = before ? {} : null;
    ctx.fetch = async () => {
      navigator.serviceWorker.controller = after ? {} : null;
      return new Response(JSON.stringify(payload), { headers: source === null ? {} : { [marker]: source } });
    };
    assert.equal(await vm.runInContext('loadDiscoveries()', ctx), true, ctx.discoveryLoadError);
    assert.match(elements.get('discoveryMeta').textContent, /0 source records/);
    assert.match(elements.get('sampleImportStatus').textContent, expected === 'network' ? /0 new leads/ : /no automatic sample imports/);
    assert.equal(ctx.discoveryTransport, expected);
    assert.equal(vm.runInContext('intelFresh()', ctx), expected === 'network');
    if (expected !== 'network') assert.equal(vm.runInContext('importTopRecommendations()', ctx), 0);
  }
  await check('network', true, true, 'network');
  await check('cache', true, true, 'cache');
  await check(null, true, true, 'unknown');
  await check(null, true, false, 'unknown');
  await check(null, false, true, 'unknown');
  await check('unexpected', false, false, 'unknown');
  await check(null, false, false, 'network');
  navigator.onLine = false;
  assert.equal(vm.runInContext('intelFresh()', ctx), false);
  navigator.onLine = true;
  assert.equal(vm.runInContext('intelFresh(discoveryData, Date.now()+19*3600000)', ctx), false);
  ctx.fetch = async () => new Response('unavailable', { status: 503 });
  assert.equal(await vm.runInContext('loadDiscoveries()', ctx), false);
  assert.equal(vm.runInContext('intelFresh()', ctx), false);
  console.log('PASS: client network/cache/legacy/uncontrolled/race/age/offline/HTTP freshness and top-import guard.');
}

async function workerCases() {
  const handlers = {};
  let cached, failWrites = false;
  const ctx = {
    self: { location: { origin: 'https://example.test' }, addEventListener: (name, handler) => { handlers[name] = handler; } },
    URL, Response, Headers,
    caches: {
      open: async () => ({ put: async (key, value) => {
        assert.equal(key, './data/discoveries.json');
        if (failWrites) throw Error('synthetic cache failure');
        cached = value;
      }}),
      match: async key => { assert.equal(key, './data/discoveries.json'); return cached?.clone(); }
    }
  };
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync('sw.js', 'utf8'), ctx);
  async function request() {
    let result;
    const pending = [];
    handlers.fetch({
      request: { method: 'GET', url: 'https://example.test/data/discoveries.json?fixture=1' },
      respondWith: promise => { result = promise; }, waitUntil: promise => pending.push(promise)
    });
    assert(result);
    const res = await result;
    await Promise.all(pending);
    return res;
  }
  ctx.fetch = async () => new Response(JSON.stringify(payload), { headers: { 'Content-Type': 'application/json', [marker]: 'cache' } });
  let res = await request();
  assert.equal(res.headers.get(marker), 'network');
  assert.deepEqual(await res.json(), payload);
  assert.equal(cached.headers.get(marker), 'cache'); // raw response cached, label on delivery
  ctx.fetch = async () => { throw Error('synthetic transport failure'); };
  res = await request();
  assert.equal(res.headers.get(marker), 'cache');
  assert.deepEqual(await res.json(), payload);
  ctx.fetch = async () => new Response('unavailable', { status: 503 });
  res = await request();
  assert.equal(res.status, 503);
  assert.equal(res.headers.get(marker), null);
  ctx.fetch = async () => new Response(JSON.stringify(payload));
  failWrites = true;
  res = await request();
  assert.equal(res.headers.get(marker), 'network');
  cached = undefined;
  ctx.fetch = async () => { throw Error('synthetic transport failure'); };
  assert.equal((await request()).type, 'error');
  console.log('PASS: service worker network, fallback, non-OK, cache failure and empty-cache response.');
}

(async () => { await appCases(); await workerCases(); })().catch(error => { console.error(error); process.exitCode = 1; });
