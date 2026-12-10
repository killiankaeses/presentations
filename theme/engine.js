/* ============================================================
   DECK ENGINE
   Drives slide navigation, step reveals, count-ups, fullscreen,
   PDF, the rings and the pointer parallax.

   Modular: every slide is a module (data-id). A module switched off
   in the selector carries .mod-off and is skipped everywhere: in the
   arrows, the dots, the numbering, the notes window and the PDF. The
   order of the deck is the order of the sections in #stage, so the
   selector reorders the DOM and calls Deck.refresh().

   No customer content and no deck content: everything this file
   touches is already in the markup.
   ============================================================ */
(function(){
  'use strict';
  var stage = document.getElementById('stage');
  var all = [], slides = [], N = 0, i = 0, f = 0;
  var reduce = matchMedia('(prefers-reduced-motion:reduce)').matches;
  /* "steps": "auto" in the deck file: a click always goes to the next slide,
     and the steps (.frag) of a slide reveal themselves one after the other
     when it opens; data-pace on a section sets the gap between two steps in ms
     (default 800). When they are all out, the slide gets .steps-done. */
  var autoSteps = false, timers = [];
  try { autoSteps = JSON.parse(document.getElementById('deck-config').textContent).steps === 'auto'; } catch(e){}
  var cur = document.getElementById('cur'), tot = document.getElementById('tot');
  var dotsWrap = document.getElementById('dots'), dots = [];

  /* the active list: every section in DOM order that is not switched off */
  function collect(){
    all = [].slice.call(stage.querySelectorAll(':scope > .slide'));
    slides = all.filter(function(s){ return !s.classList.contains('mod-off'); });
    N = slides.length;
  }

  /* footers are numbered here, not in the markup, so reordering or
     switching modules never leaves a stale number behind */
  function number(){
    slides.forEach(function(s, idx){
      var n = s.querySelector('.s-foot .num');
      if(n) n.textContent = String(idx + 1).padStart(2, '0');
    });
    if(tot) tot.textContent = N;
  }

  function buildDots(){
    if(!dotsWrap) return;
    dotsWrap.innerHTML = '';
    slides.forEach(function(s, idx){
      var b = document.createElement('button');
      b.className = 'dot';
      b.type = 'button';
      b.title = s.dataset.name || ('Slide ' + (idx + 1));
      b.setAttribute('aria-label', b.title);
      b.onclick = function(){ go(idx, true); };
      dotsWrap.appendChild(b);
    });
    dots = [].slice.call(dotsWrap.children);
  }

  /* agenda: any [data-agenda] list is filled with the chapters of the
     modules that are on, with their minutes, so the agenda always matches
     the deck that is actually shown */
  function fillAgenda(){
    var lists = document.querySelectorAll('[data-agenda]');
    if(!lists.length) return;
    var skip = {}, chapters = [], byName = {};
    lists.forEach(function(l){ (l.dataset.skip || '').split('|').forEach(function(c){ if(c) skip[c] = 1; }); });
    slides.forEach(function(s){
      var c = s.dataset.chapter;
      if(!c || skip[c]) return;
      if(!byName[c]){ byName[c] = {name: c, min: 0, n: 0, first: s.dataset.id}; chapters.push(byName[c]); }
      byName[c].min += parseFloat(s.dataset.min || 0);
      byName[c].n++;
    });
    lists.forEach(function(l){
      l.innerHTML = '';
      chapters.forEach(function(c, k){
        var li = document.createElement('li');
        li.className = 'ag-i';
        li.innerHTML = '<button type="button" class="ag-b" data-jump="' + c.first + '">' +
          '<span class="ag-n">' + String(k + 1).padStart(2, '0') + '</span>' +
          '<span class="ag-t"></span>' +
          '<span class="ag-m">' + (c.min ? Math.round(c.min) + ' min' : '') + '</span></button>';
        li.querySelector('.ag-t').textContent = c.name;
        l.appendChild(li);
      });
    });
  }

  function fragsOf(s){
    return [].slice.call(s.querySelectorAll('.frag'))
      .sort(function(a, b){ return (+a.dataset.fo || 0) - (+b.dataset.fo || 0); });
  }
  function autoReveal(){
    timers.forEach(clearTimeout); timers = [];
    all.forEach(function(s){
      if(s === slides[i]) return;
      s.classList.remove('steps-done');
      s.querySelectorAll('.frag.shown').forEach(function(el){ el.classList.remove('shown'); });
    });
    var s = slides[i], fr = fragsOf(s), pace = +(s.dataset.pace || 800);
    s.classList.remove('steps-done');
    fr.forEach(function(el){ el.classList.remove('shown'); });
    if(reduce || document.body.classList.contains('print-mode') || !fr.length){
      fr.forEach(function(el){ el.classList.add('shown'); });
      s.classList.add('steps-done');
      return;
    }
    fr.forEach(function(el, k){
      timers.push(setTimeout(function(){ el.classList.add('shown'); }, 900 + k * pace));
    });
    timers.push(setTimeout(function(){ s.classList.add('steps-done'); }, 900 + (fr.length - 1) * pace + pace));
  }
  function applyFrags(){
    if(!slides[i]) return;
    if(autoSteps){ autoReveal(); return; }
    fragsOf(slides[i]).forEach(function(el, idx){ el.classList.toggle('shown', idx < f); });
  }

  function animateActive(s){
    s.querySelectorAll('.countup').forEach(function(el){
      var to = parseFloat(el.dataset.to),
          pre = el.dataset.pre || '', suf = el.dataset.suf || '',
          dec = +(el.dataset.dec || 0);
      function fmt(n){ return dec ? n.toFixed(dec) : Math.round(n).toLocaleString('en-US'); }
      if(reduce){ el.textContent = pre + fmt(to) + suf; return; }
      var dur = 1150, t0 = performance.now();
      (function step(t){
        var k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3);
        el.textContent = pre + fmt(e * to) + suf;
        if(k < 1) requestAnimationFrame(step);
      })(performance.now());
    });
    if(!reduce) s.querySelectorAll('.replay').forEach(function(el){
      el.classList.remove('go'); void el.offsetWidth; el.classList.add('go');
    });
  }

  function render(){
    all.forEach(function(s){ s.classList.toggle('active', s === slides[i]); });
    dots.forEach(function(d, idx){ d.classList.toggle('on', idx === i); });
    if(cur) cur.textContent = N ? i + 1 : 0;
    if(!slides[i]) return;
    applyFrags();
    animateActive(slides[i]);
    if(location.hash.slice(1) !== String(i + 1)) history.replaceState(null, '', '#' + (i + 1));
    syncNotes();
    document.dispatchEvent(new CustomEvent('deck:slide', {detail: {index: i, id: slides[i].dataset.id}}));
  }
  function go(n, showAll){
    n = Math.max(0, Math.min(N - 1, n));
    if(n !== i){ i = n; f = showAll ? fragsOf(slides[i]).length : 0; }
    else if(showAll){ f = fragsOf(slides[i]).length; }
    render();
  }
  function next(){
    if(autoSteps){ go(i + 1, false); return; }
    var fr = fragsOf(slides[i]);
    if(f < fr.length){ f++; applyFrags(); } else { go(i + 1, false); }
  }
  function prev(){
    if(autoSteps){ go(i - 1, false); return; }
    if(f > 0){ f--; applyFrags(); } else { go(i - 1, true); }
  }

  /* after the selector changed the deck: recount, renumber, and stay on
     the slide that was showing if it is still on, else the nearest one */
  function refresh(){
    var was = slides[i];
    collect();
    number();
    buildDots();
    fillAgenda();
    var k = slides.indexOf(was);
    if(k < 0 && was){
      var pos = all.indexOf(was);
      k = 0;
      slides.forEach(function(s, idx){ if(all.indexOf(s) < pos) k = idx + 1; });
    }
    i = Math.max(0, Math.min(N - 1, k < 0 ? 0 : k));
    render();
  }

  /* jump to a module by id; a module that is off is switched on first
     (the selector saves that and says so), a number is a slide number */
  function goId(id){
    if(/^\d+$/.test(id)){ go(parseInt(id, 10) - 1, true); return; }
    var s = stage.querySelector(':scope > .slide[data-id="' + id + '"]');
    if(!s) return;
    if(s.classList.contains('mod-off') && window.DeckSelector) window.DeckSelector.enable(id);
    var k = slides.indexOf(s);
    if(k >= 0) go(k, true);
  }

  window.Deck = {
    refresh: refresh, go: go, goId: goId, next: next, prev: prev,
    slides: function(){ return slides.slice(); },
    all: function(){ return all.slice(); },
    index: function(){ return i; },
    /* show the first n fragments of the current slide, so a slide that is
       also driven by clicks keeps the arrow keys in step with what it shows */
    frag: function(n){
      f = Math.max(0, Math.min(fragsOf(slides[i]).length, n));
      applyFrags();
    }
  };

  var nb = document.getElementById('next'), pb = document.getElementById('prev');
  if(nb) nb.onclick = next;
  if(pb) pb.onclick = prev;

  function typing(e){ return e.target.closest && e.target.closest('input,textarea,select,[contenteditable]'); }
  document.addEventListener('keydown', function(e){
    if(typing(e) || document.body.classList.contains('sel-open')) return;
    if(e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' '){ e.preventDefault(); next(); }
    else if(e.key === 'ArrowLeft' || e.key === 'PageUp'){ e.preventDefault(); prev(); }
    else if(e.key === 'Home') go(0, false);
    else if(e.key === 'End') go(N - 1, false);
    else if(e.key === 'f' || e.key === 'F') togglePresent();
    else if(e.key === 'Escape' && document.fullscreenElement) document.exitFullscreen();
  });

  function togglePresent(){
    if(!document.fullscreenElement){
      if(document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
    } else if(document.exitFullscreen) document.exitFullscreen();
  }
  var presentBtn = document.getElementById('present');
  if(presentBtn) presentBtn.onclick = togglePresent;

  /* PDF: print-mode lays the slides out one per page at 1920x1080. The
     rings place their nodes by script, so they are laid out again at that
     size (a resize event), and again for the screen afterwards. Cmd+P goes
     the same way, through beforeprint and afterprint. */
  function enterPrint(){
    document.body.classList.add('print-mode');
    /* the count-ups only run on the active slide, so they export as 0
       unless they are filled in up front */
    document.querySelectorAll('.countup').forEach(function(el){
      var to = parseFloat(el.dataset.to), dec = +(el.dataset.dec || 0);
      el.textContent = (el.dataset.pre || '') +
        (dec ? to.toFixed(dec) : Math.round(to).toLocaleString('en-US')) +
        (el.dataset.suf || '');
    });
    window.dispatchEvent(new Event('resize'));
  }
  function leavePrint(){
    if(!document.body.classList.contains('print-mode')) return;
    document.body.classList.remove('print-mode');
    window.dispatchEvent(new Event('resize'));
  }
  window.addEventListener('beforeprint', enterPrint);
  window.addEventListener('afterprint', leavePrint);
  var pdfBtn = document.getElementById('pdf');
  if(pdfBtn) pdfBtn.onclick = function(){
    enterPrint();
    setTimeout(function(){
      window.print();
      leavePrint();
    }, 250);
  };

  /* jump links: by module id, or by slide number in older decks.
     Delegated, so links drawn later (the agenda) work too. */
  document.addEventListener('click', function(e){
    var el = e.target.closest('[data-jump]');
    if(!el || !stage.contains(el)) return;
    goId(el.dataset.jump);
  });

  /* ================= THE RINGS =================
     Positions the nodes of every [data-ring] and their labels, and drives
     open/close. All content is already in the markup; this only does
     geometry and state, so a slide still reads with scripting off. */
  [].slice.call(document.querySelectorAll('[data-ring]')).forEach(function ring(stageEl){
    var group = stageEl.querySelector('[data-ring-group]');
    var spokes = stageEl.querySelector('.ring-spokes');
    var panel = stageEl.querySelector('[data-ring-panel]');
    var connLine = stageEl.querySelector('.connector line');
    var hub = stageEl.querySelector('[data-ring-hub]');
    var nodes = [].slice.call(stageEl.querySelectorAll('.rnode'));
    var section = stageEl.closest('.slide');
    var pills = section ? [].slice.call(section.querySelectorAll('.rpill')) : [];
    var current = null;

    function labelFor(id){ return stageEl.querySelector('.rlabel[data-dom="' + id + '"]'); }
    function lineFor(id){ return spokes ? spokes.querySelector('line[data-dom="' + id + '"]') : null; }

    function layout(){
      var W = stageEl.clientWidth, H = stageEl.clientHeight;
      if(!W || !H) return;
      var cx = W / 2, cy = H / 2;
      // node and hub diameters scale with the stage, so the ring holds its
      // proportions at 1280x720 and in the 1920x1080 export alike
      var Nd = Math.min(96, H * 0.16), Cd = Nd * 2.4;
      var R = Math.min((H - 128 - Nd) / 2, W * 0.30);
      if(hub){ hub.style.width = Cd + 'px'; hub.style.height = Cd + 'px'; }

      nodes.forEach(function(node, k){
        node.style.width = Nd + 'px';
        node.style.height = Nd + 'px';
        var a = (-90 + k * (360 / nodes.length)) * Math.PI / 180;
        var nx = cx + R * Math.cos(a), ny = cy + R * Math.sin(a);
        node.style.left = nx + 'px';
        node.style.top = ny + 'px';

        var ln = lineFor(node.dataset.dom);
        if(ln){
          ln.setAttribute('x2', (nx / W * 100).toFixed(2));
          ln.setAttribute('y2', (ny / H * 100).toFixed(2));
        }

        // the label sits on the outside of whichever arc the node landed on,
        // so it never crosses the hub or runs off the slide
        var lab = labelFor(node.dataset.dom);
        if(!lab) return;
        var cos = Math.cos(a), sin = Math.sin(a), gap = Nd / 2 + 14;
        // the transform is set as important, or the print reset
        // (transform:none on every element) would move the label
        function shift(t){ lab.style.setProperty('transform', t, 'important'); }
        lab.classList.remove('lr', 'rr', 'rc');
        if(cos > 0.34){
          lab.classList.add('lr');
          lab.style.left = (nx + gap) + 'px'; lab.style.top = ny + 'px';
          shift('translateY(-50%)');
        } else if(cos < -0.34){
          lab.classList.add('rr');
          lab.style.left = (nx - gap) + 'px'; lab.style.top = ny + 'px';
          shift('translate(-100%,-50%)');
        } else if(sin > 0){
          lab.classList.add('rc');
          lab.style.left = nx + 'px'; lab.style.top = (ny + gap) + 'px';
          shift('translate(-50%,0)');
        } else {
          lab.classList.add('rc');
          lab.style.left = nx + 'px'; lab.style.top = (ny - gap) + 'px';
          shift('translate(-50%,-100%)');
        }
      });
      if(current) drawConnector();
    }

    function collapseConnector(){
      if(!connLine) return;
      connLine.setAttribute('x2', connLine.getAttribute('x1'));
      connLine.setAttribute('y2', connLine.getAttribute('y1'));
    }

    function drawConnector(){
      if(!connLine) return;
      var node = stageEl.querySelector('.rnode.sel');
      // a thread or delivery pill has no node on the ring to draw from, so the
      // line collapses rather than being left pointing at the last domain
      if(!current || !node){ collapseConnector(); return; }
      var sr = stageEl.getBoundingClientRect(),
          nr = node.getBoundingClientRect(),
          pr = panel.getBoundingClientRect();
      var x1 = nr.left + nr.width / 2 - sr.left, y1 = nr.top + nr.height / 2 - sr.top;
      var y2 = Math.max(pr.top - sr.top + 34, Math.min(pr.bottom - sr.top - 34, y1));
      connLine.setAttribute('x1', x1); connLine.setAttribute('y1', y1);
      connLine.setAttribute('x2', pr.left - sr.left); connLine.setAttribute('y2', y2);
    }

    function openItem(id){
      var card = stageEl.querySelector('.dp-card[data-card="' + id + '"]');
      if(!card) return;
      current = id;
      if(group) group.classList.remove('hot');
      stageEl.querySelectorAll('.dp-card').forEach(function(c){ c.hidden = c !== card; });
      nodes.forEach(function(n){
        n.classList.toggle('sel', n.dataset.dom === id);
        n.classList.remove('hov');
      });
      stageEl.querySelectorAll('.rlabel').forEach(function(l){
        l.classList.toggle('sell', l.dataset.dom === id);
        l.classList.remove('hov');
      });
      if(spokes) spokes.querySelectorAll('line').forEach(function(l){
        l.classList.toggle('on', l.dataset.dom === id);
      });
      pills.forEach(function(p){ p.classList.toggle('sel', p.dataset.chip === id); });
      stageEl.classList.add('open');
      setTimeout(drawConnector, 430);
    }

    function closeItem(){
      current = null;
      stageEl.classList.remove('open');
      stageEl.querySelectorAll('.dp-card').forEach(function(c){ c.hidden = true; });
      stageEl.querySelectorAll('.rnode.sel,.rlabel.sell').forEach(function(n){
        n.classList.remove('sel', 'sell');
      });
      pills.forEach(function(p){ p.classList.remove('sel'); });
      if(spokes) spokes.querySelectorAll('line.on').forEach(function(l){ l.classList.remove('on'); });
      collapseConnector();
    }

    nodes.forEach(function(node){
      var id = node.dataset.dom, lab = labelFor(id), ln = lineFor(id);
      function enter(){
        if(stageEl.classList.contains('open')) return;
        if(group) group.classList.add('hot');
        node.classList.add('hov');
        if(lab) lab.classList.add('hov');
        if(ln) ln.classList.add('on');
      }
      function leave(){
        if(group) group.classList.remove('hot');
        node.classList.remove('hov');
        if(lab) lab.classList.remove('hov');
        if(ln && !node.classList.contains('sel')) ln.classList.remove('on');
      }
      node.addEventListener('mouseenter', enter);
      node.addEventListener('mouseleave', leave);
      if(lab){ lab.addEventListener('mouseenter', enter); lab.addEventListener('mouseleave', leave); }
      node.addEventListener('click', function(e){
        e.stopPropagation();
        current === id ? closeItem() : openItem(id);
      });
    });

    pills.forEach(function(p){
      p.addEventListener('click', function(e){
        e.stopPropagation();
        current === p.dataset.chip ? closeItem() : openItem(p.dataset.chip);
      });
    });
    stageEl.querySelectorAll('[data-ring-close]').forEach(function(b){
      b.addEventListener('click', function(e){ e.stopPropagation(); closeItem(); });
    });
    if(hub) hub.addEventListener('click', function(e){ e.stopPropagation(); closeItem(); });
    stageEl.addEventListener('click', function(e){
      if(stageEl.classList.contains('open') && !e.target.closest('.detail-panel') &&
         !e.target.closest('.rnode') && !e.target.closest('.ring-center')) closeItem();
    });
    document.addEventListener('keydown', function(e){
      if(e.key === 'Escape' && current && section && section.classList.contains('active')) closeItem();
    }, true);

    layout();
    window.addEventListener('resize', layout);

    // The slide is laid out while hidden, and the stage has no size until its
    // slide is the active one in some browsers. Re-run on activation, and close
    // any open panel when the deck moves on.
    if(section){
      new MutationObserver(function(){
        if(section.classList.contains('active')) layout();
        else if(current) closeItem();
      }).observe(section, {attributes: true, attributeFilter: ['class']});
    }
  });

  /* offer detail panels */
  function closeOffx(){
    document.querySelectorAll('.offx.on').forEach(function(p){
      p.classList.remove('on');
      p.setAttribute('aria-hidden', 'true');
    });
  }
  document.querySelectorAll('[data-offx]').forEach(function(el){
    el.addEventListener('click', function(e){
      e.stopPropagation();
      var panel = document.getElementById('offx-' + el.dataset.offx);
      if(!panel) return;
      closeOffx();
      panel.classList.add('on');
      panel.setAttribute('aria-hidden', 'false');
    });
  });
  document.querySelectorAll('[data-offx-close]').forEach(function(el){
    el.addEventListener('click', closeOffx);
  });
  document.querySelectorAll('.offx').forEach(function(p){
    p.addEventListener('click', function(e){ if(e.target === p) closeOffx(); });
  });
  document.addEventListener('keydown', function(e){
    if(e.key === 'Escape') closeOffx();
  }, true);

  /* exclusive pick on next-step blocks */
  document.querySelectorAll('.ns-block').forEach(function(b){
    b.addEventListener('click', function(){
      var was = b.classList.contains('on');
      document.querySelectorAll('.ns-block.on').forEach(function(x){ x.classList.remove('on'); });
      if(!was) b.classList.add('on');
    });
  });

  /* touch swipe */
  var tx = 0;
  document.addEventListener('touchstart', function(e){ tx = e.touches[0].clientX; }, {passive:true});
  document.addEventListener('touchend', function(e){
    if(document.body.classList.contains('sel-open')) return;
    var dx = e.changedTouches[0].clientX - tx;
    if(Math.abs(dx) > 55){ dx < 0 ? next() : prev(); }
  }, {passive:true});

  /* auto-hide the bar while presenting */
  var bar = document.getElementById('bar'), idleT;
  function showBar(){
    if(!bar) return;
    bar.classList.remove('hidden');
    clearTimeout(idleT);
    idleT = setTimeout(function(){ if(document.fullscreenElement) bar.classList.add('hidden'); }, 2600);
  }
  ['mousemove','touchstart','keydown'].forEach(function(ev){
    document.addEventListener(ev, showBar, {passive:true});
  });
  if(bar) bar.addEventListener('mouseenter', function(){ bar.classList.remove('hidden'); clearTimeout(idleT); });

  /* pointer parallax on the background orbs */
  if(!reduce){
    var tpx = 0, tpy = 0, raf = null;
    function applyP(){
      var a = slides[i];
      if(a){ a.style.setProperty('--px', tpx.toFixed(3)); a.style.setProperty('--py', tpy.toFixed(3)); }
      raf = null;
    }
    document.addEventListener('mousemove', function(e){
      tpx = (e.clientX / innerWidth - .5) * 2;
      tpy = (e.clientY / innerHeight - .5) * 2;
      if(!raf) raf = requestAnimationFrame(applyP);
    }, {passive:true});
  }

  /* ================= SPEAKER NOTES =================
     N opens a presenter window with the notes of the current slide, the
     next slide's name and a clock. Arrow keys in that window drive the deck.
     The notes live in the markup (.s-notes) and are never shown on a slide. */
  var notesWin = null, t0 = Date.now();
  function syncNotes(){
    if(!notesWin || notesWin.closed) return;
    var s = slides[i], n = s.querySelector('.s-notes'), nx = slides[i + 1];
    var d = notesWin.document, el = function(id){ return d.getElementById(id); };
    if(!el('nt')) return;
    el('nt').textContent = (i + 1) + ' / ' + N + '  ·  ' + (s.dataset.name || '');
    el('nb').innerHTML = n ? n.innerHTML : '<p class="none">No notes for this slide.</p>';
    el('nx').textContent = nx ? 'Next: ' + (nx.dataset.name || '') : 'Last slide';
    el('ns').textContent = s.dataset.says ? s.dataset.says : '';
  }
  function openNotes(){
    if(notesWin && !notesWin.closed){ notesWin.focus(); syncNotes(); return; }
    notesWin = window.open('', 'deck-notes', 'width=760,height=620');
    if(!notesWin) return;
    notesWin.document.write('<!DOCTYPE html><html><head><meta charset="utf-8"><title>Speaker notes</title>' +
      '<style>body{font-family:Montserrat,-apple-system,sans-serif;margin:0;padding:22px 26px;color:#3C3C3A;background:#faf9f7}' +
      '#bar{display:flex;justify-content:space-between;align-items:center;font-size:13px;color:#6f6f6a;font-weight:600}' +
      '#nt{font-size:15px;color:#F8485E;font-weight:700}#ns{margin:10px 0 14px;font-size:14px;font-style:italic;color:#6f6f6a}' +
      '#nb p{font-size:19px;line-height:1.5;margin:0 0 12px}#nb .none{color:#9a9a95}' +
      '#nx{margin-top:18px;padding-top:12px;border-top:1px solid #eceae7;font-size:13px;color:#6f6f6a}</style></head>' +
      '<body><div id="bar"><span id="nt"></span><span id="clock"></span></div><div id="ns"></div><div id="nb"></div><div id="nx"></div></body></html>');
    notesWin.document.close();
    notesWin.document.addEventListener('keydown', function(e){
      if(e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' '){ e.preventDefault(); next(); }
      else if(e.key === 'ArrowLeft' || e.key === 'PageUp'){ e.preventDefault(); prev(); }
    });
    t0 = Date.now();
    var tick = function(){
      if(!notesWin || notesWin.closed) return;
      var m = Math.floor((Date.now() - t0) / 60000), sec = Math.floor((Date.now() - t0) / 1000) % 60;
      var c = notesWin.document.getElementById('clock');
      if(c) c.textContent = m + ':' + String(sec).padStart(2, '0') + ' elapsed';
      setTimeout(tick, 1000);
    };
    tick();
    syncNotes();
  }
  document.addEventListener('keydown', function(e){
    if((e.key === 'n' || e.key === 'N') && !typing(e) && !document.body.classList.contains('sel-open')) openNotes();
  });

  /* the selector (selector.js) restores the saved module choice before the
     first render; then the deep link: #7 opens the seventh slide that is on */
  if(window.DeckSelector) window.DeckSelector.restore();
  collect();
  number();
  buildDots();
  fillAgenda();
  var start = parseInt(location.hash.slice(1), 10);
  if(!isNaN(start) && start >= 1 && start <= N) i = start - 1;
  render();
  /* typing #7 in the address bar of an open deck goes there too */
  window.addEventListener('hashchange', function(){
    var n = parseInt(location.hash.slice(1), 10);
    if(!isNaN(n) && n - 1 !== i) go(n - 1, true);
  });
})();
