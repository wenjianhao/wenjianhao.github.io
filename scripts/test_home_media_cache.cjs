const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const handlers = {};
const entries = new Map();
let fetches = 0;
let storageFails = false;
const cache = {
  match: async request => entries.get(request.url)?.clone(),
  put: async (request, response) => {
    if (storageFails) throw Error('quota');
    entries.set(request.url, response);
  },
  keys: async () => [...entries.keys()].map(url => new Request(url)),
  delete: async request => entries.delete(request.url),
};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../home-media-worker.js'), 'utf8'), {
  URL,
  self: {
    location: {origin: 'https://example.test'},
    addEventListener: (name, callback) => { handlers[name] = callback; },
    skipWaiting: async () => {}, clients: {claim: async () => {}},
  },
  caches: {open: async () => {
    if (storageFails) throw Error('storage unavailable');
    return cache;
  }},
  fetch: async () => { fetches++; return new Response('unchanged-media-bytes'); },
});

async function request(pathname, options) {
  let response, completion;
  handlers.fetch({
    request: new Request(new URL(pathname, 'https://example.test'), options),
    respondWith: value => { response = value; },
    waitUntil: value => { completion = value; },
  });
  if (!response) return null;
  const resolved = await response;
  assert.equal(await resolved.text(), 'unchanged-media-bytes');
  await completion;
  return true;
}

(async () => {
  const gif = '/home-media/example.gif?v=123456789abc';
  await request(gif);
  await request(gif);
  assert.equal(fetches, 1, 'Repeat requests must reuse cached media');
  await request('/home-media/example.gif?v=abcdef123456');
  assert.equal(fetches, 2, 'Changed content hash must request new media');
  assert.equal(entries.size, 1, 'Discard obsolete versions of the same asset');
  for (const path of ['/', '/index.html', '/css/site.css', '/home-media/no-version.gif',
    '/papers/example/', 'https://other.test/home-media/example.gif?v=123456789abc']) {
    assert.equal(await request(path), null, 'Do not intercept unrelated requests');
  }
  assert.equal(await request(gif, {headers: {Range: 'bytes=0-100'}}), null);
  storageFails = true;
  await request(gif);
  assert.equal(fetches, 3, 'Loading works when persistent storage is unavailable');
  storageFails = false;
  for (let i = 0; i < 42; i++) await request(`/home-media/test-${i}.webp?v=123456789abc`);
  assert.equal(entries.size, 40, 'Bound stored entries');
  console.log('PASS: cache hits, version changes, scope, storage fallback, and cache limit.');
})().catch(error => { console.error(error); process.exitCode = 1; });
