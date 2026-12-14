(() => {
  // Cache only versioned homepage media, never HTML or article content.
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/home-media-worker.js').catch(() => {});
  }
  const images = [...document.querySelectorAll('img[data-home-gif]')];
  if (!images.length) return;

  const pending = new Set();
  const finished = new WeakSet();
  const active = new Map();
  const saveData = navigator.connection?.saveData;
  const margin = saveData ? 80 : 250;
  let firstFinished = false;
  let headStartExpired = false;
  let headStart;

  const distance = image => {
    const rect = image.getBoundingClientRect();
    return Math.max(0, rect.top - innerHeight, -rect.bottom);
  };

  const drain = () => {
    while (pending.size) {
      const candidates = [...pending].filter(image => distance(image) <= margin);
      candidates.sort((a, b) => distance(a) - distance(b)
        || a.getBoundingClientRect().top - b.getBoundingClientRect().top);
      const image = candidates[0];
      if (!image) return;
      const visible = distance(image) === 0;
      // Give the first GIF a head start, not a veto over the next visible one.
      const limit = !saveData && (firstFinished || (visible && headStartExpired)) ? 2 : 1;
      if (active.size >= limit) {
        if (!visible) return;
        const distant = [...active.keys()].sort((a, b) => distance(b) - distance(a))[0];
        if (distance(distant) <= margin) return;
        active.get(distant)();
      }
      pending.delete(image);

      const picture = image.parentElement;
      const poster = picture.querySelector('source[data-home-poster]');
      const expected = new URL(image.getAttribute('src'), document.baseURI).href;
      let settled = false;
      const finish = (failed, interrupted = false) => {
        if (settled) return;
        settled = true;
        image.removeEventListener('load', onLoad);
        image.removeEventListener('error', onError);
        active.delete(image);
        if (failed && poster) {
          image.loading = 'lazy';
          image.fetchPriority = 'low';
          picture.insertBefore(poster, image);
        }
        if (interrupted) return;
        finished.add(image);
        firstFinished = true;
        clearTimeout(headStart);
        drain();
      };
      const onLoad = () => {
        // Ignore a still-preview load event already queued when its source changed.
        if (image.currentSrc === expected) finish(false);
      };
      const onError = () => {
        if (!image.currentSrc || image.currentSrc === expected) finish(true);
      };
      active.set(image, () => finish(true, true));
      if (!firstFinished && !saveData && headStart === undefined) {
        headStart = setTimeout(() => {
          headStartExpired = true;
          drain();
        }, 800);
      }
      image.addEventListener('load', onLoad);
      image.addEventListener('error', onError);
      image.fetchPriority = visible && active.size === 1 ? 'high' : 'auto';
      image.loading = 'eager';
      poster?.remove();
      if (image.complete && image.naturalWidth && image.currentSrc === expected) {
        finish(false);
      }
    }
  };

  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      for (const {target, isIntersecting} of entries) {
        if (finished.has(target) || active.has(target)) continue;
        if (isIntersecting) pending.add(target);
        else pending.delete(target);
      }
      drain();
    }, {rootMargin: `${margin}px 0px`});
    images.forEach(image => observer.observe(image));
    // A nearby poster can become visible without crossing the observer margin.
    let scheduled = false;
    const reprioritize = () => {
      if (!pending.size || scheduled) return;
      scheduled = true;
      requestAnimationFrame(() => {
        scheduled = false;
        drain();
      });
    };
    addEventListener('scroll', reprioritize, {passive: true});
    addEventListener('resize', reprioritize);
  } else {
    const update = () => {
      images.forEach(image => {
        if (!finished.has(image) && !active.has(image) && distance(image) <= margin) pending.add(image);
        else pending.delete(image);
      });
      drain();
    };
    addEventListener('scroll', update, {passive: true});
    addEventListener('resize', update, {passive: true});
    update();
  }
})();
