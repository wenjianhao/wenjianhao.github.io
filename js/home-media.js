(() => {
  // Cache only versioned homepage media, never HTML or article content.
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/home-media-worker.js').catch(() => {});
  }
  const images = [...document.querySelectorAll('img[data-home-gif]')];
  if (!images.length) return;

  const pending = new Set();
  const started = new WeakSet();
  let active = 0;
  let firstFinished = false;
  const margin = navigator.connection?.saveData ? 80 : 250;

  const distance = image => {
    const rect = image.getBoundingClientRect();
    return Math.max(0, rect.top - innerHeight, -rect.bottom);
  };

  const drain = () => {
    // Give the first visible animation the connection before warming more GIFs.
    const limit = firstFinished && !navigator.connection?.saveData ? 2 : 1;
    while (active < limit) {
      const candidates = [...pending].filter(image => distance(image) <= margin);
      candidates.sort((a, b) => distance(a) - distance(b)
        || a.getBoundingClientRect().top - b.getBoundingClientRect().top);
      const image = candidates[0];
      if (!image) return;
      pending.delete(image);
      started.add(image);
      active += 1;

      const picture = image.parentElement;
      const poster = picture.querySelector('source[data-home-poster]');
      const expected = new URL(image.getAttribute('src'), document.baseURI).href;
      let settled = false;
      const finish = failed => {
        if (settled) return;
        settled = true;
        image.removeEventListener('load', onLoad);
        image.removeEventListener('error', onError);
        if (failed && poster) picture.insertBefore(poster, image);
        active -= 1;
        firstFinished = true;
        drain();
      };
      const onLoad = () => {
        // Ignore a still-preview load event already queued when its source changed.
        if (image.currentSrc === expected) finish(false);
      };
      const onError = () => finish(true);
      image.addEventListener('load', onLoad);
      image.addEventListener('error', onError);
      image.fetchPriority = firstFinished ? 'auto' : 'high';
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
        if (started.has(target)) continue;
        if (isIntersecting) pending.add(target);
        else pending.delete(target);
      }
      drain();
    }, {rootMargin: `${margin}px 0px`});
    images.forEach(image => observer.observe(image));
  } else {
    const update = () => {
      images.forEach(image => {
        if (!started.has(image) && distance(image) <= margin) pending.add(image);
      });
      drain();
    };
    addEventListener('scroll', update, {passive: true});
    addEventListener('resize', update, {passive: true});
    update();
  }
})();
