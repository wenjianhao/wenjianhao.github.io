const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const script = fs.readFileSync(path.join(__dirname, '../js/home-media.js'), 'utf8');

function setup({observer = true, saveData = false} = {}) {
  let intersect;
  const events = {};
  const starts = [];
  const images = [20, 200, 400, 5000].map((top, id) => {
    const listeners = new Map();
    const image = {
      id, top, complete: false, naturalWidth: 0,
      currentSrc: `http://localhost/poster-${id}.webp`,
      getBoundingClientRect() { return {top: this.top, bottom: this.top + 100}; },
      getAttribute() { return `/animation-${id}.gif`; },
      addEventListener(name, callback) { listeners.set(name, callback); },
      removeEventListener(name) { listeners.delete(name); },
      emit(name) { listeners.get(name)?.(); },
      finish() { this.complete = true; this.naturalWidth = 300; this.emit('load'); },
    };
    const poster = {
      remove() {
        starts.push(id);
        image.currentSrc = `http://localhost/animation-${id}.gif`;
      },
    };
    image.parentElement = {
      querySelector: () => poster,
      insertBefore: () => { image.currentSrc = `http://localhost/poster-${id}.webp`; },
    };
    return image;
  });
  const window = {};
  const context = {
    document: {querySelectorAll: () => images, baseURI: 'http://localhost/'},
    navigator: {connection: {saveData}}, innerHeight: 600, URL, window,
    setTimeout: callback => { events.timeout = callback; return 1; },
    clearTimeout: () => { delete events.timeout; },
    requestAnimationFrame: callback => callback(),
    addEventListener: (name, callback) => { events[name] = callback; },
  };
  if (observer) {
    window.IntersectionObserver = context.IntersectionObserver = class {
      constructor(callback) { intersect = callback; }
      observe() {}
    };
  }
  vm.runInNewContext(script, context);
  return {images, starts, events, enter: ids => intersect(ids.map(id => ({target: images[id], isIntersecting: true})))};
}

const normal = setup();
assert.deepEqual(normal.starts, [], 'Do not request GIFs before viewport observation');
normal.enter([0, 1, 2, 3]);
assert.deepEqual(normal.starts, [0], 'First visible GIF gets exclusive bandwidth');
normal.images[0].currentSrc = 'http://localhost/poster-0.webp';
normal.images[0].emit('load');
assert.deepEqual(normal.starts, [0], 'Poster load must not release the GIF slot');
normal.images[0].currentSrc = 'http://localhost/animation-0.gif';
normal.images[0].finish();
assert.deepEqual(normal.starts, [0, 1, 2], 'Warm at most two nearby GIFs after the first');
normal.images[1].emit('error');
assert.equal(normal.images[1].currentSrc, 'http://localhost/poster-1.webp');
normal.images[2].finish();
assert.deepEqual(normal.starts, [0, 1, 2], 'Do not request the off-screen GIF');
normal.images[3].top = 100;
normal.enter([3]);
assert.deepEqual(normal.starts, [0, 1, 2, 3]);

const saver = setup({saveData: true});
saver.enter([0, 1, 2]);
saver.images[0].finish();
assert.deepEqual(saver.starts, [0, 1], 'Data Saver keeps one active request');

const delayed = setup();
delayed.enter([0, 1, 2]);
delayed.events.timeout();
assert.deepEqual(delayed.starts, [0, 1], 'A slow first GIF must not block other visible GIFs');
delayed.images[0].top = -1800;
delayed.images[1].top = -1200;
delayed.images[2].top = -1000;
delayed.images[3].top = 50;
delayed.enter([3]);
assert.deepEqual(delayed.starts, [0, 1, 3], 'Scrolling past a full queue should start the new visible GIF');
assert.match(delayed.images[0].currentSrc, /poster-0/);
delayed.images[0].top = 10;
delayed.enter([0]);
assert.deepEqual(delayed.starts, [0, 1, 3, 0], 'Scroll back resumes an interrupted GIF');

const near = setup();
near.images[1].top = 690;
near.enter([0, 1]);
near.events.timeout();
assert.deepEqual(near.starts, [0], 'Only visible GIFs can bypass a slow first request');
near.images[1].top = 590;
near.events.scroll();
assert.deepEqual(near.starts, [0, 1]);

const fallback = setup({observer: false});
assert.deepEqual(fallback.starts, [0]);
fallback.images[0].finish();
fallback.images[1].finish();
fallback.images[2].finish();
fallback.images[3].top = 100;
fallback.events.scroll();
assert.deepEqual(fallback.starts, [0, 1, 2, 3], 'Fallback also discovers GIFs on scroll');
console.log('PASS: priority, concurrency, stale events, off-screen deferral, error recovery, Data Saver, and fallback.');
