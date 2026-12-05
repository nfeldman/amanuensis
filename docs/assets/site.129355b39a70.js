(() => {
  const root = document.documentElement;
  const body = document.body;
  const themeButton = document.querySelector('[data-theme-toggle]');
  const themeStorageKey = 'amanuensis-theme';
  const systemTheme = matchMedia('(prefers-color-scheme: dark)');
  let storedTheme = null;
  try { storedTheme = localStorage.getItem(themeStorageKey); } catch (_) {}
  if (storedTheme === 'light' || storedTheme === 'dark') root.dataset.theme = storedTheme;

  const updateThemeLabel = () => {
    if (!themeButton) return;
    const dark = root.dataset.theme === 'dark' || (!root.dataset.theme && systemTheme.matches);
    themeButton.textContent = dark ? 'Light theme' : 'Dark theme';
    themeButton.setAttribute('aria-label', dark ? 'Use light theme' : 'Use dark theme');
  };
  const applyTheme = (theme) => {
    if (theme === 'light' || theme === 'dark') root.dataset.theme = theme;
    else delete root.dataset.theme;
    updateThemeLabel();
  };
  updateThemeLabel();
  themeButton?.addEventListener('click', () => {
    const dark = root.dataset.theme === 'dark' || (!root.dataset.theme && systemTheme.matches);
    const theme = dark ? 'light' : 'dark';
    applyTheme(theme);
    try { localStorage.setItem(themeStorageKey, theme); } catch (_) {}
  });
  window.addEventListener('storage', (event) => {
    if (event.key !== themeStorageKey) return;
    applyTheme(event.newValue);
  });
  systemTheme.addEventListener?.('change', updateThemeLabel);

  const menuButton = document.querySelector('[data-nav-toggle]');
  const navRail = document.querySelector('.nav-rail');
  const documentInner = document.querySelector('.document-inner');
  const narrow = matchMedia('(max-width: 900px)');
  // Bring the current page's link into view inside the rail, which scrolls on its own. Only the
  // rail moves, and only when the link is outside it.
  const currentLink = navRail?.querySelector('.nav-link[aria-current="page"]');
  if (currentLink) {
    const rail = navRail.getBoundingClientRect();
    const link = currentLink.getBoundingClientRect();
    if (link.top < rail.top || link.bottom > rail.bottom) {
      navRail.scrollTop += link.top - rail.top - (navRail.clientHeight - link.height) / 2;
    }
  }
  const setMenuOpen = (open, restoreFocus = false) => {
    const effectiveOpen = Boolean(open && narrow.matches);
    body.classList.toggle('nav-open', effectiveOpen);
    menuButton?.setAttribute('aria-expanded', String(effectiveOpen));
    if (navRail) navRail.inert = narrow.matches && !effectiveOpen;
    if (documentInner) documentInner.inert = effectiveOpen;
    if (effectiveOpen) navRail?.querySelector('a, input, button')?.focus();
    else if (restoreFocus) menuButton?.focus();
  };
  setMenuOpen(false);
  menuButton?.addEventListener('click', () => setMenuOpen(!body.classList.contains('nav-open')));
  navRail?.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => setMenuOpen(false)));
  narrow.addEventListener?.('change', () => setMenuOpen(false));
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && body.classList.contains('nav-open')) setMenuOpen(false, true);
  });

  // ---------------------------------------------------------------------
  // Search over pages, ledger paths, and cited symbols (spec §8.1.1).
  // The combobox is built here rather than served: an input announced as a
  // combobox that no script can expand promises a control the reader does not
  // have. Without script the rail still lists every page, and every result's
  // target is reachable from it.
  // ---------------------------------------------------------------------
  const search = document.querySelector('[data-nav-search]');
  const searchStatus = document.querySelector('[data-search-status]');
  const locus = (window.__amanuensisLocusIndex && typeof window.__amanuensisLocusIndex === 'object')
    ? window.__amanuensisLocusIndex : {};
  const locusPaths = Array.isArray(locus.paths) ? locus.paths : [];
  const locusSymbols = Array.isArray(locus.symbols) ? locus.symbols : [];
  const RESULT_LIMIT = 24;
  let listbox = null;
  let options = [];
  let activeIndex = -1;
  let priorFocus = null;

  document.addEventListener('focusin', (event) => {
    const target = event.target;
    if (!target || target === search || target === document.body) return;
    if (listbox && listbox.contains(target)) return;
    priorFocus = target;
  });

  if (search && searchStatus) {
    listbox = document.createElement('ul');
    listbox.id = 'conspectus-search-results';
    listbox.className = 'search-results';
    listbox.setAttribute('role', 'listbox');
    listbox.setAttribute('aria-label', 'Search results');
    searchStatus.insertAdjacentElement('afterend', listbox);
    search.setAttribute('role', 'combobox');
    search.setAttribute('aria-expanded', 'false');
    search.setAttribute('aria-controls', listbox.id);
    search.setAttribute('aria-activedescendant', '');
    search.setAttribute('aria-autocomplete', 'list');
    search.setAttribute('aria-haspopup', 'listbox');
  }

  const rootPrefix = body.dataset.root || '';
  const entries = [];
  document.querySelectorAll('.nav-item').forEach((item) => {
    const link = item.querySelector('a');
    if (!link) return;
    const name = item.querySelector('.nav-name');
    entries.push({
      kind: 'Page',
      label: name ? name.textContent.trim() : link.textContent.trim(),
      detail: '',
      haystack: (item.dataset.search || '').toLocaleLowerCase(),
      href: link.getAttribute('href') || ''
    });
  });
  locusPaths.forEach((item) => {
    if (!item || typeof item.p !== 'string') return;
    const owners = Array.isArray(item.o) ? item.o.join(', ') : '';
    entries.push({
      kind: 'File',
      label: item.p,
      detail: [owners, item.s || ''].filter(Boolean).join(' · '),
      haystack: (item.p + ' ' + owners + ' ' + (item.s || '')).toLocaleLowerCase(),
      href: rootPrefix + (item.h || '')
    });
  });
  locusSymbols.forEach((item) => {
    if (!item || typeof item.y !== 'string') return;
    entries.push({
      kind: 'Symbol',
      label: item.y,
      detail: item.p || '',
      haystack: (item.y + ' ' + (item.p || '')).toLocaleLowerCase(),
      href: rootPrefix + (item.h || '')
    });
  });

  const closeList = (restoreFocus) => {
    if (!listbox) return;
    listbox.textContent = '';
    options = [];
    activeIndex = -1;
    search.setAttribute('aria-expanded', 'false');
    search.setAttribute('aria-activedescendant', '');
    searchStatus.textContent = '';
    if (!restoreFocus) return;
    if (priorFocus && priorFocus.isConnected && typeof priorFocus.focus === 'function') priorFocus.focus();
    else search.blur();
  };

  const setActive = (index) => {
    if (!options.length) return;
    const next = ((index % options.length) + options.length) % options.length;
    options.forEach((option, position) => {
      option.setAttribute('aria-selected', position === next ? 'true' : 'false');
    });
    activeIndex = next;
    search.setAttribute('aria-activedescendant', options[next].id);
    options[next].scrollIntoView({ block: 'nearest' });
  };

  const activate = (index) => {
    const option = options[index];
    if (!option) return;
    const href = option.dataset.href || '';
    closeList(false);
    if (!href) return;
    const parts = href.split('#');
    const fragment = parts.length > 1 ? parts[1] : '';
    const here = location.pathname.split('/').pop();
    const target = parts[0] ? parts[0].split('/').pop() : here;
    if (fragment && target === here) {
      const node = document.getElementById(fragment);
      if (node) {
        if (!node.hasAttribute('tabindex')) node.setAttribute('tabindex', '-1');
        location.hash = '#' + fragment;
        node.focus();
        return;
      }
    }
    location.href = href;
  };

  const renderResults = () => {
    if (!listbox) return;
    listbox.textContent = '';
    options = [];
    activeIndex = -1;
    search.setAttribute('aria-activedescendant', '');
    const needle = search.value.trim().toLocaleLowerCase();
    if (!needle) {
      search.setAttribute('aria-expanded', 'false');
      searchStatus.textContent = '';
      return;
    }
    const matches = entries.filter((entry) => entry.haystack.indexOf(needle) !== -1);
    matches.slice(0, RESULT_LIMIT).forEach((entry, position) => {
      const option = document.createElement('li');
      option.id = 'conspectus-search-option-' + position;
      option.className = 'search-option';
      option.setAttribute('role', 'option');
      option.setAttribute('aria-selected', 'false');
      option.dataset.href = entry.href;
      const kind = document.createElement('span');
      kind.className = 'search-option-kind';
      kind.textContent = entry.kind;
      const label = document.createElement('span');
      label.className = 'search-option-label';
      label.textContent = entry.label;
      option.append(kind, label);
      if (entry.detail) {
        const detail = document.createElement('span');
        detail.className = 'search-option-detail';
        detail.textContent = entry.detail;
        option.append(detail);
      }
      option.addEventListener('click', () => activate(position));
      listbox.append(option);
      options.push(option);
    });
    search.setAttribute('aria-expanded', options.length ? 'true' : 'false');
    if (!matches.length) searchStatus.textContent = 'No match in this projection.';
    else if (matches.length > options.length) {
      searchStatus.textContent = matches.length + ' matches, first ' + options.length + ' listed';
    } else searchStatus.textContent = matches.length + (matches.length === 1 ? ' match' : ' matches');
  };

  search?.addEventListener('input', renderResults);
  search?.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      if (!options.length) renderResults();
      setActive(activeIndex + 1);
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      if (!options.length) renderResults();
      setActive(activeIndex < 0 ? options.length - 1 : activeIndex - 1);
    } else if (event.key === 'Enter') {
      if (!options.length) return;
      event.preventDefault();
      activate(activeIndex < 0 ? 0 : activeIndex);
    } else if (event.key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      closeList(true);
    }
  });
  document.addEventListener('keydown', (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault(); search?.focus(); search?.select();
    }
  });

  // ---------------------------------------------------------------------
  // In-page filters (spec §8.1.2). Native controls in a labelled fieldset,
  // built from the facets the projection stamped on the page; filtering is
  // toggling `hidden` on the rows and on the containers and headings a fully
  // hidden run leaves behind. Nothing is persisted: the state lives in the DOM
  // for the life of the page.
  // ---------------------------------------------------------------------
  const filterScope = document.querySelector('[data-filter-scope]');
  const filterRows = filterScope ? Array.from(filterScope.querySelectorAll('[data-filter-row]')) : [];
  const splitFacet = (value) => (value || '').split('|').map((part) => part.trim()).filter(Boolean);
  if (filterScope && filterRows.length) {
    const scopeName = filterScope.dataset.filterScope || 'page';
    const facets = [
      { key: 'subsystem', prop: 'filterSubsystem', label: 'Subsystem', control: 'select', values: splitFacet(filterScope.dataset.facetSubsystem) },
      { key: 'severity', prop: 'filterSeverity', label: 'Severity', control: 'checkbox', values: splitFacet(filterScope.dataset.facetSeverity) }
    ].filter((facet) => facet.values.length > 1);
    if (facets.length) {
      const fieldset = document.createElement('fieldset');
      fieldset.className = 'filter-controls';
      fieldset.setAttribute('data-filter-controls', '');
      const legend = document.createElement('legend');
      legend.textContent = 'Narrow this page';
      fieldset.append(legend);
      const status = document.createElement('p');
      status.className = 'filter-status';
      status.setAttribute('data-filter-status', '');
      status.setAttribute('role', 'status');
      status.setAttribute('aria-live', 'polite');
      const controls = [];

      const rowValues = (row, prop) => splitFacet(row.dataset[prop]);
      const keeps = (row) => controls.every((control) => {
        const values = rowValues(row, control.prop);
        if (control.select) {
          const wanted = control.select.value;
          return !wanted || values.indexOf(wanted) !== -1;
        }
        // A row that records no value on this facet cannot be excluded by it.
        if (!values.length) return true;
        const wanted = control.boxes.filter((box) => box.checked).map((box) => box.value);
        return values.some((value) => wanted.indexOf(value) !== -1);
      });
      const prune = () => {
        filterScope.querySelectorAll('.record-list, .table-wrap').forEach((group) => {
          if (!group.querySelector('[data-filter-row]')) return;
          group.hidden = !group.querySelector('[data-filter-row]:not([hidden])');
        });
        filterScope.querySelectorAll('h2, h3, h4, h5, h6').forEach((heading) => {
          const level = Number(heading.tagName.slice(1));
          let node = heading.nextElementSibling;
          let total = 0;
          let visible = 0;
          while (node) {
            const tag = node.tagName;
            if (/^H[1-6]$/.test(tag) && Number(tag.slice(1)) <= level) break;
            const rows = node.matches('[data-filter-row]')
              ? [node]
              : Array.from(node.querySelectorAll('[data-filter-row]'));
            total += rows.length;
            visible += rows.filter((row) => !row.hidden).length;
            node = node.nextElementSibling;
          }
          if (total) heading.hidden = visible === 0;
        });
      };
      const apply = () => {
        let shown = 0;
        filterRows.forEach((row) => {
          const keep = keeps(row);
          row.hidden = !keep;
          if (keep) shown += 1;
        });
        prune();
        status.textContent = shown + ' of ' + filterRows.length + ' rows shown';
      };

      facets.forEach((facet) => {
        const wrap = document.createElement('div');
        wrap.className = 'filter-facet';
        if (facet.control === 'select') {
          const id = 'filter-' + scopeName + '-' + facet.key;
          const label = document.createElement('label');
          label.className = 'filter-label';
          label.setAttribute('for', id);
          label.textContent = facet.label;
          const select = document.createElement('select');
          select.id = id;
          select.className = 'filter-select';
          const every = document.createElement('option');
          every.value = '';
          every.textContent = 'Every ' + facet.label.toLocaleLowerCase();
          select.append(every);
          facet.values.forEach((value) => {
            const option = document.createElement('option');
            option.value = value;
            option.textContent = value;
            select.append(option);
          });
          select.addEventListener('change', apply);
          wrap.append(label, select);
          controls.push({ prop: facet.prop, select: select });
        } else {
          const captionId = 'filter-' + scopeName + '-' + facet.key + '-label';
          const caption = document.createElement('span');
          caption.className = 'filter-label';
          caption.id = captionId;
          caption.textContent = facet.label;
          const group = document.createElement('div');
          group.className = 'filter-options';
          group.setAttribute('role', 'group');
          group.setAttribute('aria-labelledby', captionId);
          const boxes = [];
          facet.values.forEach((value, position) => {
            const id = 'filter-' + scopeName + '-' + facet.key + '-' + position;
            const box = document.createElement('input');
            box.type = 'checkbox';
            box.id = id;
            box.value = value;
            box.checked = true;
            box.addEventListener('change', apply);
            const label = document.createElement('label');
            label.setAttribute('for', id);
            label.textContent = value;
            const pair = document.createElement('span');
            pair.className = 'filter-option';
            pair.append(box, label);
            group.append(pair);
            boxes.push(box);
          });
          wrap.append(caption, group);
          controls.push({ prop: facet.prop, boxes: boxes });
        }
        fieldset.append(wrap);
      });
      fieldset.append(status);
      filterScope.prepend(fieldset);
      apply();
    }
  }

  // ---------------------------------------------------------------------
  // Contextual help (the Popover API). The page's own help opens from its
  // button without this script; here it is only placed beside the button.
  // Definitions and hints, which the HTML carries as `title` for a reader
  // without script, move to one shared popover that shows on hover, on focus
  // and on a tap, where the browser's title tooltip shows only on a slow hover
  // and never on touch or to the keyboard.
  // ---------------------------------------------------------------------
  const gap = 6;
  const edge = 8;
  const placeBeside = (pop, anchor, align) => {
    const a = anchor.getBoundingClientRect();
    const w = pop.offsetWidth;
    const h = pop.offsetHeight;
    let left = align === 'end' ? a.right - w : a.left;
    left = Math.max(edge, Math.min(left, innerWidth - w - edge));
    let top = a.bottom + gap;
    if (top + h > innerHeight - edge && a.top - gap - h >= edge) top = a.top - gap - h;
    pop.style.right = 'auto';
    pop.style.left = left + 'px';
    pop.style.top = Math.max(edge, top) + 'px';
  };

  document.querySelectorAll('[popovertarget]').forEach((button) => {
    const pop = document.getElementById(button.getAttribute('popovertarget'));
    if (!pop) return;
    // `toggle` fires after the popover is painted, so placing it there alone
    // shows it in the corner for a frame. Before it opens its size is unknown,
    // but its right edge can go to the button's without it; `toggle` then
    // corrects for an edge of the viewport.
    pop.addEventListener('beforetoggle', (event) => {
      if (event.newState !== 'open') return;
      const a = button.getBoundingClientRect();
      pop.style.left = 'auto';
      pop.style.right = Math.max(edge, innerWidth - a.right) + 'px';
      pop.style.top = a.bottom + gap + 'px';
    });
    pop.addEventListener('toggle', (event) => {
      button.setAttribute('aria-expanded', String(event.newState === 'open'));
      if (event.newState === 'open') placeBeside(pop, button, 'end');
    });
  });

  const tip = document.createElement('div');
  if (typeof tip.showPopover === 'function') {
    tip.className = 'help-tip';
    tip.id = 'help-tip';
    tip.setAttribute('role', 'tooltip');
    tip.popover = 'manual';
    body.append(tip);
    document
      .querySelectorAll('abbr.identifier-definition[title], .status[title], .severity[title], .evidence-label[title]')
      .forEach((el) => {
        el.dataset.help = el.title;
        // An abbreviation already names its definition in aria-label; a chip's
        // hint was its only description, and stays one.
        if (!el.hasAttribute('aria-label')) el.setAttribute('aria-description', el.title);
        el.removeAttribute('title');
      });

    let current = null;
    let timer = 0;
    const show = (el) => {
      clearTimeout(timer);
      if (current && current !== el) current.removeAttribute('aria-describedby');
      current = el;
      tip.textContent = el.dataset.help;
      if (!tip.matches(':popover-open')) tip.showPopover();
      placeBeside(tip, el, 'start');
      el.setAttribute('aria-describedby', tip.id);
    };
    const hide = () => {
      clearTimeout(timer);
      if (current) current.removeAttribute('aria-describedby');
      current = null;
      if (tip.matches(':popover-open')) tip.hidePopover();
    };
    const helpOf = (target) => (target instanceof Element ? target.closest('[data-help]') : null);

    document.addEventListener('pointerover', (event) => {
      const el = helpOf(event.target);
      if (!el || event.pointerType === 'touch') return;
      clearTimeout(timer);
      // The first hint waits a moment, so a pointer crossing the page does not
      // flicker one up; once one is showing, the next follows at once.
      timer = setTimeout(() => show(el), current ? 0 : 350);
    });
    document.addEventListener('pointerout', (event) => {
      const el = helpOf(event.target);
      if (!el || el.contains(event.relatedTarget)) return;
      clearTimeout(timer);
      timer = setTimeout(hide, 120);
    });
    document.addEventListener('focusin', (event) => {
      const target = event.target;
      const el = target instanceof Element && (target.matches('[data-help]') ? target : target.querySelector('[data-help]'));
      if (el) show(el); else hide();
    });
    document.addEventListener('focusout', hide);
    document.addEventListener('click', (event) => {
      const el = helpOf(event.target);
      // Inside a link or button a tap is that control's; elsewhere it toggles the hint.
      if (el && !el.closest('a, button')) {
        if (current === el) hide(); else show(el);
      } else {
        hide();
      }
    });
    document.addEventListener('keydown', (event) => { if (event.key === 'Escape') hide(); });
    addEventListener('scroll', hide, { passive: true, capture: true });
    addEventListener('resize', hide);
  }

  // A disclosure the reader closed stays closed on their next visit, in this browser only.
  document.querySelectorAll('details[data-remember]').forEach((details) => {
    const key = `amanuensis.disclosure.${details.getAttribute('data-remember')}`;
    try { if (localStorage.getItem(key) === 'closed') details.open = false; } catch (_) {}
    details.addEventListener('toggle', () => {
      try {
        if (details.open) localStorage.removeItem(key); else localStorage.setItem(key, 'closed');
      } catch (_) {}
    });
  });

  // The overview's ledger: rows are printed in layer order; the buttons reorder them.
  document.querySelectorAll('[data-ledger]').forEach((ledger) => {
    const control = document.createElement('p');
    control.className = 'ledger-sort';
    control.append('Order by');
    [['layer', 'Layer'], ['open', 'Open findings'], ['boundaries', 'Boundaries']].forEach(([by, words], i) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.setAttribute('data-sort', by);
      button.setAttribute('aria-pressed', String(i === 0));
      button.textContent = words;
      control.append(' ', button);
    });
    ledger.prepend(control);
    const rows = [...ledger.querySelectorAll('.ledger-row')];
    const layers = [...ledger.querySelectorAll('.ledger-layer')];
    const number = (row, name) => Number(row.getAttribute(`data-${name}`)) || 0;
    const order = {
      layer: (a, b) => number(a, 'position') - number(b, 'position'),
      open: (a, b) => number(b, 'open') - number(a, 'open') || number(b, 'repaired') - number(a, 'repaired') || number(a, 'position') - number(b, 'position'),
      boundaries: (a, b) => number(b, 'boundaries') - number(a, 'boundaries') || number(a, 'position') - number(b, 'position'),
    };
    control.addEventListener('click', (event) => {
      const button = event.target.closest('button[data-sort]');
      if (!button) return;
      const by = button.getAttribute('data-sort');
      control.querySelectorAll('button[data-sort]').forEach((b) => b.setAttribute('aria-pressed', String(b === button)));
      if (by === 'layer') {
        // Back to the printed order: each layer's label, then its rows.
        rows.slice().sort(order.layer).forEach((row) => {
          const label = layers.find((l) => l.getAttribute('data-layer') === row.getAttribute('data-layer'));
          if (label && label.hidden) { label.hidden = false; ledger.appendChild(label); }
          ledger.appendChild(row);
        });
        return;
      }
      layers.forEach((label) => { label.hidden = true; });
      rows.slice().sort(order[by]).forEach((row) => ledger.appendChild(row));
    });
  });

  // Two drawings of one thing: every view is printed; this shows one, puts a
  // switch above them, and keeps the reader's choice in this browser only.
  document.querySelectorAll('[data-views]').forEach((group) => {
    const views = [...group.querySelectorAll(':scope > .figure-view')];
    if (views.length < 2) return;
    const key = `amanuensis.views.${group.getAttribute('data-views')}`;
    let chosen = views[0].getAttribute('data-view');
    try {
      const kept = localStorage.getItem(key);
      if (views.some((v) => v.getAttribute('data-view') === kept)) chosen = kept;
    } catch (_) {}
    const control = document.createElement('p');
    control.className = 'figure-switch';
    control.append('Show as');
    views.forEach((view) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = view.getAttribute('data-view');
      control.append(' ', button);
    });
    const show = (name) => {
      views.forEach((view) => { view.hidden = view.getAttribute('data-view') !== name; });
      control.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.textContent === name)));
    };
    control.addEventListener('click', (event) => {
      const button = event.target.closest('button');
      if (!button) return;
      show(button.textContent);
      try { localStorage.setItem(key, button.textContent); } catch (_) {}
    });
    group.prepend(control);
    show(chosen);
  });

  // Survey maps: selecting a tile draws its boundaries and dims what it has none
  // with; selecting it again follows its link. The drawing is built with the site;
  // this only toggles classes over the data-sub and data-with attributes it carries.
  // On the dependency graph, pointing at a box marks its arrows until the pointer leaves.
  document.querySelectorAll('figure[data-diagram="layer-map"] svg, figure[data-diagram="hubs-and-bundles"] svg, figure[data-diagram="dependency-graph"] svg').forEach((svg) => {
    let current = '';
    const select = (sid) => { current = sid; show(sid); };
    const show = (sid) => {
      svg.classList.toggle('is-selecting', Boolean(sid));
      const partners = new Set(sid ? [sid] : []);
      svg.querySelectorAll('[data-with]').forEach((el) => {
        const on = Boolean(sid) && (el.getAttribute('data-sub') === sid || el.getAttribute('data-with') === sid);
        el.classList.toggle('is-on', on);
        if (on) { partners.add(el.getAttribute('data-sub')); partners.add(el.getAttribute('data-with')); }
      });
      svg.querySelectorAll('[data-sub]:not([data-with])').forEach((el) => {
        el.classList.toggle('is-on', partners.has(el.getAttribute('data-sub')));
        el.classList.toggle('is-selected', Boolean(sid) && el.getAttribute('data-sub') === sid);
      });
      svg.querySelectorAll('[data-subs]').forEach((el) => {
        el.classList.toggle('is-on', Boolean(sid) && el.getAttribute('data-subs').split(' ').includes(sid));
      });
    };
    svg.addEventListener('click', (event) => {
      const tile = event.target.closest('[data-node][data-sub]:not([data-with])');
      if (!tile) { if (current) select(''); return; }
      const sid = tile.getAttribute('data-sub');
      if (sid === current) return;
      event.preventDefault();
      select(sid);
    });
    svg.addEventListener('keydown', (event) => { if (event.key === 'Escape' && current) select(''); });
    if (svg.closest('figure').getAttribute('data-diagram') === 'dependency-graph') {
      svg.addEventListener('pointerover', (event) => {
        const tile = event.target.closest('[data-node][data-sub]:not([data-with])');
        if (tile) show(tile.getAttribute('data-sub'));
      });
      svg.addEventListener('pointerout', (event) => {
        const tile = event.target.closest('[data-node][data-sub]:not([data-with])');
        if (tile && !tile.contains(event.relatedTarget)) show(current);
      });
    }
  });
})();
