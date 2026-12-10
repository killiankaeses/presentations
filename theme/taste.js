/* Taste layer glue (7 December 2026). build.py appends this to theme/vendor/diagram.js, in one inline
   module, only in a deck that has a diagram. It:
   - draws every [data-diagram] at the deck's own scale (the kit lays out in CSS px at a 1920 design,
     then zoom scales it like the rest of the slide, so text stays the size the slide was drawn at);
   - plays a diagram's pulse only on the slide on screen, from its first beat each time the slide opens;
   - holds the still in print-mode, so the PDF shows the busiest moment, never a half-drawn line. */
(function () {
  const api = window.TPDiagram;
  if (!api) return;
  // the icons build.py embedded (window.TASTE_ICONS, path -> SVG text): diagram.js fetches an icon by its
  // path, which a deck opened from a file or a mail cannot do, so the fetch is answered from the deck itself
  const ICONS = window.TASTE_ICONS || {}, fetch0 = window.fetch.bind(window);
  window.fetch = (u, o) => {
    const url = String(u && u.url || u), k = Object.keys(ICONS).find(k => url === k || url.endsWith('/' + k));
    return k ? Promise.resolve(new Response(ICONS[k], { headers: { 'Content-Type': 'image/svg+xml' } })) : fetch0(u, o);
  };
  const SCALE = 1.7;                        // diagram text 14px at the 1920 design reads as about 24px
  const boxes = [...document.querySelectorAll('.kd-box')];
  function fit() {
    const z = parseFloat(getComputedStyle(document.documentElement).fontSize) / 20 * SCALE;
    boxes.forEach(b => {
      const dg = b.querySelector('.dg');
      if (!dg) return;
      dg.style.zoom = z;
      dg.style.width = (b.clientWidth / z) + 'px';
      dg.style.height = (b.clientHeight / z) + 'px';
    });
  }
  fit();
  addEventListener('resize', fit);
  api.auto(document).then(list => {
    const slideOf = d => d.el.closest('.slide');
    function sync() {
      const print = document.body.classList.contains('print-mode');
      list.forEach(d => {
        const on = !print && slideOf(d) && slideOf(d).classList.contains('active');
        if (on && d.held) { d.held = false; d.restart && d.restart(); d.sync(); }
        else if (!on) {
          d.held = true; d.stop();
          if (d.stillT != null && d.render) { d.t = d.stillT; d.render(d.stillT); }
        }
      });
    }
    list.forEach(d => { d.held = true; });
    const mo = new MutationObserver(sync);
    document.querySelectorAll('.slide').forEach(s => mo.observe(s, { attributes: true, attributeFilter: ['class'] }));
    mo.observe(document.body, { attributes: true, attributeFilter: ['class'] });
    addEventListener('beforeprint', sync);
    api.ready().then(sync);
  });
})();
