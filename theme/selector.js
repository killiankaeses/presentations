/* ============================================================
   MODULE SELECTOR
   The drawer on the left (M, or "Modules" in the nav bar) that decides
   which modules this deck shows, and in which order.

   - tick a module on or off; off modules are skipped and not printed
   - drag a row, or use the arrows, to move a module
   - a preset (decks/<deck>.json: presets) sets order and selection at once
   - the choice is saved in this browser, per deck, and survives a rebuild:
     modules that are new in the build land at their default place

   Reads the deck description that build.py writes into #deck-config.
   Loads before engine.js, which calls restore() before its first render.
   ============================================================ */
(function(){
  'use strict';
  var cfgEl = document.getElementById('deck-config');
  if(!cfgEl) return;
  var cfg = JSON.parse(cfgEl.textContent);
  var stage = document.getElementById('stage');
  var KEY = 'deck-modules:' + cfg.id;
  var meta = {}, defOrder = [], defOff = [];
  cfg.modules.forEach(function(m){
    meta[m.id] = m;
    defOrder.push(m.id);
    if(!m.on) defOff.push(m.id);
  });
  /* the deck file's own order and selection: a saved choice made on another
     version of the deck is dropped, so a new order in the deck file always shows */
  var BASE = defOrder.join('|') + '#' + defOff.join('|');
  var state = {order: defOrder.slice(), off: defOff.slice(), preset: 'Default', base: BASE};

  /* ---------- storage: wrapped, a private window may refuse it ---------- */
  function load(){
    try {
      var raw = localStorage.getItem(KEY), saved = raw ? JSON.parse(raw) : null;
      return saved && saved.base === BASE ? saved : null;
    } catch(e){ return null; }
  }
  function save(){
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch(e){}
  }

  /* every module missing from an order goes right after its default
     predecessor, so a deep dive stays next to its overview */
  function complete(order){
    defOrder.forEach(function(id, k){
      if(order.indexOf(id) >= 0) return;
      var at = 0;
      for(var p = k - 1; p >= 0; p--){
        var q = order.indexOf(defOrder[p]);
        if(q >= 0){ at = q + 1; break; }
      }
      order.splice(at, 0, id);
    });
    return order;
  }

  /* a saved order may predate this build: drop ids that are gone, and
     place ids that are new */
  function merge(saved){
    var order = complete((saved.order || []).filter(function(id){ return meta[id]; }));
    var known = {};
    (saved.order || []).forEach(function(id){ known[id] = 1; });
    var off = (saved.off || []).filter(function(id){ return meta[id]; });
    defOff.forEach(function(id){ if(!known[id] && off.indexOf(id) < 0) off.push(id); });
    return {order: order, off: off, preset: saved.preset || null, base: BASE};
  }

  function sectionOf(id){ return stage.querySelector(':scope > .slide[data-id="' + id + '"]'); }

  /* the deck follows the state: DOM order and .mod-off */
  function apply(){
    state.order.forEach(function(id){
      var s = sectionOf(id);
      if(s){
        stage.appendChild(s);
        s.classList.toggle('mod-off', state.off.indexOf(id) >= 0);
      }
    });
  }

  function changed(keepPreset){
    if(!keepPreset) state.preset = null;
    save();
    apply();
    if(window.Deck) window.Deck.refresh();
    draw();
  }

  /* ---------- toast ---------- */
  var toast = document.getElementById('toast'), toastT;
  function say(msg){
    if(!toast) return;
    toast.textContent = msg;
    toast.classList.add('on');
    clearTimeout(toastT);
    toastT = setTimeout(function(){ toast.classList.remove('on'); }, 2400);
  }

  /* ---------- the drawer ---------- */
  var panel = document.getElementById('modsel');
  var list = panel.querySelector('.ms-list');
  var btn = document.getElementById('mods');
  var dragId = null;

  function isOpen(){ return document.body.classList.contains('sel-open'); }
  function open(v){
    document.body.classList.toggle('sel-open', v);
    panel.setAttribute('aria-hidden', v ? 'false' : 'true');
    if(btn) btn.classList.toggle('on', v);
    if(v){ draw(); var c = list.querySelector('.ms-row.cur'); if(c) c.scrollIntoView({block: 'nearest'}); }
  }

  function minutes(n){ return n ? (Math.round(n * 2) / 2) + '′' : ''; }

  function draw(){
    var curId = (window.Deck && window.Deck.slides()[window.Deck.index()] || {}).dataset;
    curId = curId ? curId.id : null;
    list.innerHTML = '';
    var lastCh = null, n = 0, on = 0, mins = 0, todos = [];
    state.order.forEach(function(id){
      var m = meta[id], off = state.off.indexOf(id) >= 0;
      if(m.chapter !== lastCh){
        var h = document.createElement('li');
        h.className = 'ms-ch';
        h.textContent = m.chapter || 'Modules';
        list.appendChild(h);
        lastCh = m.chapter;
      }
      if(!off){ n++; on++; mins += m.min || 0; if(m.todo) todos.push(m.name); }
      var li = document.createElement('li');
      li.className = 'ms-row' + (off ? ' off' : '') + (id === curId ? ' cur' : '');
      li.draggable = true;
      li.dataset.id = id;
      li.innerHTML = '<span class="ms-grip" aria-hidden="true">⋮⋮</span>' +
        '<input type="checkbox"' + (off ? '' : ' checked') + ' aria-label="Show this module">' +
        '<span class="ms-n">' + (off ? '' : n) + '</span>' +
        '<button type="button" class="ms-name"></button>' +
        (m.todo ? '<span class="ms-tag" title="This module still contains TODO markers">TODO</span>' : '') +
        '<span class="ms-min">' + minutes(m.min) + '</span>' +
        '<button type="button" class="ms-mv" data-mv="-1" aria-label="Move up">↑</button>' +
        '<button type="button" class="ms-mv" data-mv="1" aria-label="Move down">↓</button>';
      var nm = li.querySelector('.ms-name');
      nm.textContent = m.name;
      nm.title = id + (m.says ? ' · ' + m.says : '');
      list.appendChild(li);
    });
    panel.querySelector('#ms-count').textContent = on;
    panel.querySelector('#ms-total').textContent = state.order.length;
    panel.querySelector('#ms-min').textContent = Math.round(mins);
    panel.querySelector('.ms-warn').textContent = todos.length ?
      todos.length + (todos.length > 1 ? ' modules' : ' module') + ' with TODO markers: ' + todos.join(', ') : '';
    panel.querySelectorAll('.ms-preset').forEach(function(b){ b.classList.toggle('on', b.dataset.preset === state.preset); });
  }

  function move(id, d){
    var k = state.order.indexOf(id), t = k + d;
    if(k < 0 || t < 0 || t >= state.order.length) return;
    state.order.splice(k, 1);
    state.order.splice(t, 0, id);
    changed();
  }

  list.addEventListener('change', function(e){
    var row = e.target.closest('.ms-row');
    if(!row) return;
    var id = row.dataset.id, k = state.off.indexOf(id);
    if(e.target.checked && k >= 0) state.off.splice(k, 1);
    if(!e.target.checked && k < 0) state.off.push(id);
    changed();
  });
  list.addEventListener('click', function(e){
    var row = e.target.closest('.ms-row');
    if(!row) return;
    var mv = e.target.closest('.ms-mv');
    if(mv){ move(row.dataset.id, +mv.dataset.mv); return; }
    if(e.target.closest('.ms-name')){
      if(state.off.indexOf(row.dataset.id) >= 0){ say('Tick the module to show it'); return; }
      window.Deck.goId(row.dataset.id);
      draw();
    }
  });

  /* drag and drop: drop a row onto another to put it just before that one */
  list.addEventListener('dragstart', function(e){
    var row = e.target.closest('.ms-row');
    if(!row) return;
    dragId = row.dataset.id;
    row.classList.add('drag');
    try { e.dataTransfer.setData('text/plain', dragId); e.dataTransfer.effectAllowed = 'move'; } catch(err){}
  });
  list.addEventListener('dragover', function(e){
    var row = e.target.closest('.ms-row');
    if(!row || !dragId) return;
    e.preventDefault();
    list.querySelectorAll('.over').forEach(function(r){ r.classList.remove('over'); });
    row.classList.add('over');
  });
  list.addEventListener('drop', function(e){
    var row = e.target.closest('.ms-row');
    e.preventDefault();
    if(!row || !dragId || row.dataset.id === dragId){ dragId = null; draw(); return; }
    var k = state.order.indexOf(dragId);
    state.order.splice(k, 1);
    state.order.splice(state.order.indexOf(row.dataset.id), 0, dragId);
    dragId = null;
    changed();
  });
  list.addEventListener('dragend', function(){ dragId = null; draw(); });

  function applyPreset(name){
    var ids = null;
    if(name === 'Default'){ state.order = defOrder.slice(); state.off = defOff.slice(); }
    else {
      cfg.presets.forEach(function(p){ if(p.name === name) ids = p.modules.filter(function(id){ return meta[id]; }); });
      if(!ids) return;
      state.order = complete(ids.slice());
      state.off = defOrder.filter(function(id){ return ids.indexOf(id) < 0; });
    }
    state.preset = name;
    changed(true);
    window.Deck.go(0, false);
    say(name === 'Default' ? 'Back to the default deck' : 'Preset: ' + name);
  }
  panel.querySelector('.ms-pp').addEventListener('click', function(e){
    var b = e.target.closest('.ms-preset');
    if(b) applyPreset(b.dataset.preset);
  });
  panel.querySelector('.ms-tools').addEventListener('click', function(e){
    var b = e.target.closest('.ms-tool');
    if(!b) return;
    if(b.dataset.tool === 'all'){ state.off = []; changed(); }
    if(b.dataset.tool === 'none'){
      // keep the slide that is showing, so the deck is never empty
      var keep = (window.Deck.slides()[window.Deck.index()] || {}).dataset;
      state.off = state.order.filter(function(id){ return !keep || id !== keep.id; });
      changed();
    }
    if(b.dataset.tool === 'reset') applyPreset('Default');
  });
  panel.querySelector('.ms-x').addEventListener('click', function(){ open(false); });
  if(btn) btn.addEventListener('click', function(){ open(!isOpen()); });

  document.addEventListener('keydown', function(e){
    if(e.target.closest && e.target.closest('input[type=text],textarea,[contenteditable]')) return;
    if(e.key === 'm' || e.key === 'M'){ e.preventDefault(); open(!isOpen()); }
    else if(e.key === 'Escape' && isOpen()){ e.stopPropagation(); open(false); }
  }, true);
  document.addEventListener('deck:slide', function(){ if(isOpen()) draw(); });

  /* presets as buttons, Default first */
  var pp = panel.querySelector('.ms-pp');
  ['Default'].concat(cfg.presets.map(function(p){ return p.name; })).forEach(function(name){
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'ms-preset';
    b.dataset.preset = name;
    b.textContent = name;
    var p = cfg.presets.filter(function(x){ return x.name === name; })[0];
    if(p && p.note) b.title = p.note;
    pp.appendChild(b);
  });

  window.DeckSelector = {
    /* before the first render: bring back what this browser saved */
    restore: function(){
      var saved = load();
      if(saved){ state = merge(saved); apply(); }
    },
    /* a jump to a module that is off switches it on, and says so */
    enable: function(id){
      var k = state.off.indexOf(id);
      if(k < 0) return;
      state.off.splice(k, 1);
      changed();
      say('Added to this deck: ' + (meta[id] ? meta[id].name : id));
    },
    open: open
  };
})();
