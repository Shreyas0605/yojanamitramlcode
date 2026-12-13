(() => {
  const $ = (selector) => document.querySelector(selector);
  const icons = {
    home: 'M3 11l9-8 9 8M5 10v10h5v-6h4v6h5V10',
    dash: 'M4 4h7v9H4zM13 4h7v5h-7zM13 11h7v9h-7zM4 15h7v5H4z',
    list: 'M5 3h14v18H5zM9 8h6M9 12h6M9 16h3',
    vault: 'M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2z',
    user: 'M12 12a4 4 0 100-8 4 4 0 000 8zM4 21c0-4 4-6 8-6s8 2 8 6',
    moon: 'M20 14A8 8 0 0110 4a8 8 0 1010 10z',
    sun: 'M12 16a4 4 0 100-8 4 4 0 000 8zM12 2v2M12 20v2M2 12h2M20 12h2',
    globe: 'M12 21a9 9 0 100-18 9 9 0 000 18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18',
    doc: 'M6 3h9l4 4v14H6zM9 12h7M9 16h7',
    spark: 'M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z',
    check: 'M5 12l5 5 9-10',
    chev: 'M9 5l7 7-7 7',
    layers: 'M12 3 3 8l9 5 9-5-9-5zM3 12l9 5 9-5M3 16l9 5 9-5',
    search: 'M11 19a8 8 0 100-16 8 8 0 000 16zM21 21l-4.3-4.3',
    filter: 'M4 5h16l-6 7v5l-4 2v-7z',
    bolt: 'M13 2L4 14h7l-1 8 9-12h-7z',
    star: 'M12 3l2.9 5.9 6.5.9-4.7 4.6 1.1 6.5L12 17.8 6.2 20.9l1.1-6.5L2.6 9.8l6.5-.9z',
    shield: 'M12 3l8 3.5v6c0 5-3.4 8.5-8 10.5-4.6-2-8-5.5-8-10.5v-6z',
    bookmark: 'M6 4h12v17l-6-4-6 4z',
    clock: 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 7v5l3 2',
    upload: 'M16 16l-4-4-4 4M12 12v9M20.4 18.4A5 5 0 0018 9h-1.3A8 8 0 104 16.3',
    camera: 'M4 8h3l2-3h6l2 3h3a2 2 0 012 2v8a2 2 0 01-2 2H4a2 2 0 01-2-2v-8a2 2 0 012-2zM12 16a3 3 0 100-6 3 3 0 000 6z',
    arrow: 'M5 12h14M13 6l6 6-6 6',
    assistant: 'M5 10a7 7 0 0114 0v5a2 2 0 01-2 2h-3M5 10H4a2 2 0 00-2 2v2a2 2 0 002 2h2zM19 10h1a2 2 0 012 2v2a2 2 0 01-2 2h-1',
  };
  const icon = (name, size = 22) => '<svg width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + (icons[name] || '') + '"></path></svg>';
  const initialTab = ({dash:'dash',all:'all',vault:'vault',prof:'prof'})[window.location.hash.slice(1)] || 'dash';
  const state = {
    tab: initialTab, category: '', query: '', sort: 'latest', language: localStorage.getItem('ym_lang') || 'en', visibleSchemeCount: 30,
    catalog: [], matches: [], documents: [], user: null,
    catalogCount: 0, matchChecked: false, selectedScheme: null, detailToken: 0, matchFilter: 'full',
    matchSummary: null, matchQuestions: [], profileAttributes: [], profileFacts: {}, matchPollTimer: null,
  };
  const languages = [['en','English'],['kn','ಕನ್ನಡ'],['hi','हिन्दी'],['ta','தமிழ்'],['te','తెలుగు'],['ml','മലയാളം']];
  const navLabels = {
    en: ['Home','Dashboard','Schemes','Vault','Profile'],
    kn: ['ಮುಖಪುಟ','ಡ್ಯಾಶ್‌ಬೋರ್ಡ್','ಯೋಜನೆಗಳು','ವಾಲ್ಟ್','ಪ್ರೊಫೈಲ್'],
    hi: ['होम','डैशबोर्ड','योजनाएँ','वॉल्ट','प्रोफ़ाइल'],
    ta: ['முகப்பு','டாஷ்போர்டு','திட்டங்கள்','வால்ட்','சுயவிவரம்'],
    te: ['హోమ్','డాష్‌బోర్డ్','పథకాలు','వాల్ట్','ప్రొఫైల్'],
    ml: ['ഹോം','ഡാഷ്ബോർഡ്','പദ്ധതികൾ','വോൾട്ട്','പ്രൊഫൈൽ'],
  };
  const decodeEntities = (value) => {
    const node = document.createElement('textarea'); let text = String(value == null ? '' : value);
    for (let i = 0; i < 4; i++) { node.innerHTML = text; const decoded = node.value; if (decoded === text) break; text = decoded; }
    return text;
  };
  const cleanContent = (value) => decodeEntities(value)
    .replace(/<br\s*\/?\s*>/gi, '\n').replace(/<\/(?:p|div|li|tr|h[1-6])\s*>/gi, '\n')
    .replace(/<[^>]*>/g, ' ').replace(/\[(.*?)\]\((https?:\/\/[^)]+)\)/gi, '$1 ($2)')
    .replace(/&nbsp;|\u00a0/gi, ' ').replace(/&amp;/gi, '&')
    .replace(/\*{1,3}|_{1,3}|`{1,3}|^\s{0,3}#{1,6}\s*/gm, '')
    .replace(/^\s*>\s?/gm, '').replace(/[\t ]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
  const esc = (value) => decodeEntities(value).replace(/[&<>"']/g, (ch) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  const showToast = (message) => {
    const node = document.createElement('div'); node.className = 'ts'; node.textContent = message;
    $('#app').append(node); setTimeout(() => node.remove(), 2400);
  };
  const parseList = (value) => {
    if (Array.isArray(value)) return value.flatMap((item) => parseList(item)).filter(Boolean);
    if (value == null || value === '' || typeof value === 'boolean') return [];
    if (typeof value === 'object') return Object.values(value).flatMap((item) => parseList(item)).filter(Boolean);
    let text = cleanContent(value);
    if (!text) return [];
    if ((text.startsWith('[') && text.endsWith(']')) || (text.startsWith('{') && text.endsWith('}'))) {
      try { return parseList(JSON.parse(text)); } catch (_) {}
    }
    const parts = text.split(/\r?\n|\s*[•▪●]\s*/);
    const output = []; let pendingStep = '';
    for (const part of parts) {
      const clean = part.replace(/^[-*\s]+/, '').replace(/\s+/g, ' ').trim();
      if (!clean || /^\.*$/.test(clean) || /^(?:true|false|null|undefined|n\/a)$/i.test(clean)) continue;
      const blankStep = clean.match(/^step\s*(\d+)\s*:\s*$/i);
      if (blankStep) { pendingStep = blankStep[1]; continue; }
      const step = clean.match(/^step\s*(\d+)\s*:\s*(.+)$/i);
      if (step) { output.push('Step ' + step[1] + ': ' + step[2]); pendingStep = ''; continue; }
      if (pendingStep) { output.push('Step ' + pendingStep + ': ' + clean); pendingStep = ''; continue; }
      if (/^(?:true|false|null|undefined|n\/a)$/i.test(clean)) continue;
      output.push(clean);
    }
    return output.filter((item, index, list) => list.findIndex((candidate) => candidate.toLowerCase() === item.toLowerCase()) === index);
  };
  const parseSteps = (value) => {
    const text = cleanContent(value);
    if (!text) return [];
    const lines = text.split(/\r?\n/).map((line) => line.replace(/^\s*[-*•▪●]+\s*/, '').trim()).filter(Boolean);
    const result = []; let current = '', lastStep = 0;
    const flush = () => { if (current) result.push(current.replace(/\s+/g, ' ').trim()); current = ''; };
    for (const line of lines) {
      if (/^(?:true|false|null|undefined|n\/a|\.)$/i.test(line)) continue;
      const step = line.match(/^(?:\*{0,2})step\s*0*(\d+)\s*:?\s*(.*)$/i);
      if (step) { const number = Number(step[1]); if (number <= lastStep) { flush(); break; } flush(); lastStep = number; current = 'Step ' + number + (step[2] ? ': ' + step[2] : ''); continue; }
      if (/^(?:contact us|note)\s*:/i.test(line)) { flush(); current = line; continue; }
      if (current) current += ' ' + line;
      else current = line;
    }
    flush();
    return result.filter((item) => !/^(?:true|false|null|undefined|n\/a)$/i.test(item));
  };
  const listMarkup = (items, variant) => {
    if (!items.length) return '<p class="empty-detail">No details have been provided for this section.</p>';
    const isSteps = variant === 'steps';
    return '<' + (isSteps ? 'ol' : 'ul') + ' class="detail-list detail-list--' + (variant || 'plain') + '">' + items.map((item) => '<li>' + (isSteps ? '' : '<span class="detail-bullet" aria-hidden="true">' + (variant === 'benefits' ? '✓' : '•') + '</span>') + '<span>' + esc(item) + '</span></li>').join('') + '</' + (isSteps ? 'ol' : 'ul') + '>';
  };
  const categoryIconId = (category) => {
    const value = String(category || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
    const rules = [
      [/agri|farm|livestock|animal|dairy|fish|fisher/, 'agriculture'],
      [/business|loan|entrepreneur|enterprise|micro.?credit/, 'business'],
      [/child|children|nutrition|anganwadi/, 'child'],
      [/educat|school|student|scholarship|learning/, 'education'],
      [/employ|job|work|wage/, 'employment'], [/energy|solar|electric|power/, 'energy'],
      [/environment|forest|climate|wildlife/, 'environment'],
      [/financial|bank|account|inclusion|credit/, 'financial'],
      [/food|ration|nutrition|grain/, 'food'], [/health|medical|maternal|ayush/, 'healthcare'],
      [/housing|home|residen|shelter/, 'housing'], [/insurance|life cover|accident cover/, 'insurance'],
      [/pension|senior|old age|retirement/, 'pension'], [/sanitation|toilet|clean|swachh/, 'sanitation'],
      [/skill|training|vocational/, 'skill'], [/social|welfare|disabil|tribal|caste/, 'social'],
      [/sport|athlet|game/, 'sports'], [/transport|road|vehicle|travel/, 'transport'],
      [/urban|city|municipal/, 'urban'], [/water|irrigation|drinking/, 'water'],
      [/women|woman|girl|female|maternity/, 'women'],
    ];
    return (rules.find(([pattern]) => pattern.test(value)) || [null, 'other'])[1];
  };
  const categoryIcon = (category) => '<svg class="category-icon" aria-hidden="true"><use href="#' + categoryIconId(category) + '"></use></svg>';
  const schemeFrom = (row, status) => ({
    id: row.id, name: row.name || 'Scheme', category: row.category || 'Other',
    description: row.description || '', benefits: parseList(row.benefits),
    eligibility: parseList(row.eligibility), applicationLink: row.applicationLink || row.application_link || '',
    verdict: status || row.result || row.verdict || '', matchPercentage: row.matchPercentage,
    raw: row,
  });
  const isDark = () => document.documentElement.dataset.theme
    ? document.documentElement.dataset.theme === 'dark'
    : window.matchMedia('(prefers-color-scheme: dark)').matches;
  function toggleTheme() {
    document.documentElement.dataset.theme = isDark() ? 'light' : 'dark';
    localStorage.setItem('ym-mobile-theme', document.documentElement.dataset.theme); render();
  }
  const theme = localStorage.getItem('ym-mobile-theme');
  if (theme === 'dark' || theme === 'light') document.documentElement.dataset.theme = theme;
  function heading(title, subtitle) {
    return '<div class="hd"><div><div class="page-title">' + esc(title) + '</div>' + (subtitle ? '<div class="t2">' + esc(subtitle) + '</div>' : '') + '</div><button class="icon-button" onclick="mobileLanguage()" aria-label="Language">' + icon('globe') + '</button></div>';
  }
  function section(title, body, index, variant, count) {
    const countTag = count ? '<span class="section-count">' + count + '</span>' : '';
    return '<section class="detail-section detail-section--' + variant + '"><div class="detail-section-heading"><span class="section-index">' + index + '</span><h3>' + esc(title) + '</h3>' + countTag + '</div><div class="detail-section-body">' + body + '</div></section>';
  }
  function home() {
    const uploaded = state.documents;
    const featured = state.catalog.slice(0, 4);
    const rawProfileScore = state.user && state.user.profileScore;
    const profileScore = rawProfileScore !== null && rawProfileScore !== undefined && rawProfileScore !== '' && Number.isFinite(Number(rawProfileScore))
      ? Math.max(0, Math.min(100, Math.round(Number(rawProfileScore)))) + '%'
      : '—';
    return '<div class="hd home-heading"><div><span class="lg"><i>YM</i><span>Yojana<b>Mitra</b></span></span><div class="t2">Welfare schemes, matched to you</div></div><div class="ia"><button onclick="mobileTheme()" aria-label="Toggle theme">' + icon(isDark() ? 'sun' : 'moon') + '</button><button onclick="mobileLanguage()" aria-label="Language">' + icon('globe') + '</button></div></div>' +
      '<div class="hero"><div class="g"><div class="hero-count">' + state.catalogCount + '</div><div class="t2">active schemes</div><div class="t2 sm hero-caption">Find the ones made for you.</div></div><div class="hero-mark" aria-label="Profile completion ' + esc(profileScore) + '"><strong>' + esc(profileScore) + '</strong><small>profile</small></div></div>' +
      profileEditCard() +
      '<div class="btns"><button class="btn" onclick="mobileGo(\'dash\')">Find my matches</button><button class="btn b2" onclick="mobileGo(\'all\')">Browse all schemes</button><button class="btn b2" onclick="mobileGo(\'vault\')">Open my vault</button></div>' +
      '<h2>Featured schemes</h2>' + (featured.length ? featured.map((scheme) => schemeCard(scheme, 'catalog')).join('') : '<div class="c p t2">Schemes are not available right now.</div>') +
      '<h2>How it works</h2><div class="c">' + [['Add your details','Complete your profile for a better eligibility check.'],['Find your matches','Check active schemes against your profile.'],['Apply with confidence','Review requirements and documents before applying.']].map((item, i) => '<div class="row"><i class="ci">' + (i + 1) + '</i><span class="g"><b>' + item[0] + '</b><div class="t2 sm">' + item[1] + '</div></span></div>').join('') + '</div>' +
      '<h2>Browse by category</h2><div class="cg">' + categoryCounts().map((item) => '<button class="ctile" onclick="mobileCategory(\'' + esc(item.name).replace(/&#39;/g, '\\&#39;') + '\')"><span class="scheme-icon-box category-browse-icon">' + categoryIcon(item.name) + '</span><span class="category-copy"><b>' + esc(item.name) + '</b><span class="t2 sm">' + item.count + ' schemes</span></span></button>').join('') + '</div>' +
      '<h2>Your documents</h2><div class="c">' + (uploaded.length ? uploaded.slice(0, 5).map((doc) => '<div class="row"><span class="g">' + esc(doc.originalName || doc.docType || 'Document') + '</span><span class="t2 sm">Uploaded</span></div>').join('') : '<div class="row"><span class="g t2">No documents uploaded yet.</span><button class="bub" onclick="mobileGo(\'vault\')">Open vault</button></div>') + '</div>' +
      '<div class="cta"><b>Ready to see what you qualify for?</b><p>Run an eligibility check using your profile.</p><button class="btn" onclick="mobileGo(\'dash\')">Find my matches</button></div>';
  }
  function categoryCounts() {
    const counts = new Map(); state.catalog.forEach((scheme) => counts.set(scheme.category, (counts.get(scheme.category) || 0) + 1));
    return Array.from(counts, ([name, count]) => ({name, count})).sort((a,b) => a.name.localeCompare(b.name));
  }
  function schemeCard(scheme, source) {
    const raw = scheme.raw || {};
    const levelLabel = (raw.level || raw.scheme_type || '').toLowerCase().includes('state') ? 'State Scheme' : 'Central Scheme';
    return '<button class="sc-card" onclick="mobileDetail(' + Number(scheme.id || 0) + ',\'' + source + '\')">' +
      '<span class="sc-ico">' + categoryIcon(scheme.category) + '</span>' +
      '<span class="sc-body">' +
        '<span class="sc-top"><b class="sc-title">' + esc(scheme.name) + '</b><span class="sc-cat">' + esc(scheme.category) + '</span></span>' +
        '<span class="sc-desc">' + esc(cleanContent(scheme.description) || 'Explore eligibility criteria, benefits, and application details.') + '</span>' +
        '<span class="sc-tags"><span class="tag-active"><i></i>Active</span><span class="tag-type">' + esc(levelLabel) + '</span>' + (source === 'matches' ? statusBadge(scheme) : '') + '</span>' +
      '</span>' +
      '<span class="sc-chev">' + icon('chev', 15) + '</span>' +
    '</button>';
  }
  function schemeListMarkup(list, source) {
    if (!list.length) return '<div class="gcard" style="padding:18px;text-align:center;color:var(--mut)">' + (source === 'catalog' ? 'No schemes match these filters.' : 'No schemes in this list.') + '</div>';
    const visible = list.slice(0, state.visibleSchemeCount);
    return visible.map((scheme) => schemeCard(scheme, source)).join('') + (list.length > visible.length ? '<button class="btn b2 load-more" onclick="mobileLoadMore(\'' + source + '\')">Show more schemes (' + (list.length - visible.length) + ' remaining)</button>' : '');
  }
  function statusBadge(scheme) {
    const status = String(scheme.verdict || '').toUpperCase();
    if (status.includes('INELIGIBLE')) return '<span class="bd" style="background:rgba(255,80,80,.12);color:#ff9292;border:1px solid rgba(255,80,80,.28)">Not eligible</span>';
    if (status.includes('ELIGIBLE') && !status.includes('POSS')) return '<span class="bd f">Eligible</span>';
    return '<span class="bd pb">Possibly eligible</span>';
  }
  function dashboard() {
    const user = state.user || {}, matches = state.matches;
    const firstName = (user.name || 'Citizen').split(/\s+/)[0];
    const score = Number(user.profileScore);
    const pct = Number.isFinite(score) ? Math.max(0, Math.min(100, Math.round(score))) : 0;
    const totalShown = state.catalogCount ? state.catalogCount.toLocaleString('en-IN') + '+' : '4,872+';
    const dashOffset = (113.1 * (1 - pct / 100)).toFixed(1);
    return '<div class="eyebrow mut">DASHBOARD</div>' +
      '<h1 class="pg-title">Welcome back, <b>' + esc(firstName) + '</b></h1>' +
      '<p class="pg-sub">Your personalised welfare dashboard</p>' +
      '<form class="search-row" onsubmit="event.preventDefault();mobileDashSearch(this.q.value)">' +
        '<div class="search-box">' + icon('search', 17) + '<input name="q" placeholder="Ask about any scheme, benefit, or eligibility…" autocomplete="off"></div>' +
        '<button type="submit" class="search-go" aria-label="Search">' + icon('arrow', 16) + '</button>' +
      '</form>' +
      '<div class="kpi-grid">' +
        '<div class="kpi-card">' + icon('layers', 19) + '<div class="kpi-val">' + esc(totalShown) + '</div><div class="kpi-lbl">Total Schemes</div></div>' +
        '<div class="kpi-card">' + icon('doc', 19) + '<div class="kpi-val">' + state.documents.length + '</div><div class="kpi-lbl">Documents</div></div>' +
        '<div class="kpi-card kpi-ring"><svg viewBox="0 0 44 44"><circle cx="22" cy="22" r="18" fill="none" stroke="rgba(255,255,255,.12)" stroke-width="4"/><circle cx="22" cy="22" r="18" fill="none" stroke="var(--or2)" stroke-width="4" stroke-linecap="round" stroke-dasharray="113.1" stroke-dashoffset="' + dashOffset + '" transform="rotate(-90 22 22)"/><text x="22" y="23" text-anchor="middle" dominant-baseline="central" fill="#fff" font-size="11" font-weight="700">' + pct + '%</text></svg><div class="kpi-lbl" style="margin:0;line-height:1.25">Profile Complete</div></div>' +
      '</div>' +
      '<div class="elig-banner"><div class="elig-shield">' + icon('shield', 19) + '</div><div class="elig-copy"><b>Check Your Eligibility</b><small>Find schemes you can apply for based on your profile.</small></div><button type="button" class="elig-btn" onclick="mobileFindMatches()">Find My Matches →</button></div>' +
      profileEditCard() +
      '<div class="audit-launch"><div class="audit-launch-copy"><b>Run a scheme audit</b><small>Check one scheme against your saved profile and answer any missing questions.</small></div><button type="button" class="audit-launch-btn" onclick="mobileRunAudit()">Run audit ' + icon('arrow', 15) + '</button></div>' +
      (state.matchChecked ? '<div class="sec-hd"><h2>Your Matches (' + (state.matchSummary ? state.matchSummary.total : matches.length) + ')</h2></div><div class="match-summary-line">' + (state.matchSummary ? state.matchSummary.eligible + ' eligible · ' + state.matchSummary.possible + ' possible · ' + state.matchSummary.ineligible + ' not eligible' : '') + '</div><div class="seg">' + [['full','Eligible'],['poss','Possible'],['ineligible','Not eligible']].map(([key,label]) => '<button class="' + (state.matchFilter === key ? 'on' : '') + '" onclick="mobileMatchFilter(\'' + key + '\')">' + label + '</button>').join('') + '</div>' + (state.matchQuestions.length ? '<button class="mobile-questions-link" type="button" onclick="mobileMatchQuestions()">' + state.matchQuestions.length + ' quick question' + (state.matchQuestions.length === 1 ? '' : 's') + ' can refine your matches ' + icon('arrow',15) + '</button>' : '') + '<div class="search-row"><div class="search-box">' + icon('search', 17) + '<input placeholder="Search matches…" value="' + esc(state.query) + '" oninput="mobileSearchMatches(this.value)"></div></div><div id="match-list">' + matchList() + '</div>' : '') +
      '<div class="sec-hd"><h2>Your Activity</h2><button type="button" class="sec-link" onclick="mobileGo(\'all\')">View All →</button></div>' +
      '<div class="gcard act-list">' +
        '<button type="button" class="act-row" onclick="mobileGo(\'all\')">' + icon('bookmark', 18) + '<span class="g">Saved Schemes</span><span class="cnt">0</span>' + icon('chev', 16) + '</button>' +
        '<button type="button" class="act-row" onclick="mobileFindMatches()">' + icon('doc', 18) + '<span class="g">Eligibility Checks</span><span class="cnt">' + matches.length + '</span>' + icon('chev', 16) + '</button>' +
        '<button type="button" class="act-row" onclick="mobileGo(\'all\')">' + icon('clock', 18) + '<span class="g">Recent Searches</span><span class="cnt">0</span>' + icon('chev', 16) + '</button>' +
      '</div>';
  }
  function profileEditCard() {
    return '<div class="gcard mobile-profile-edit"><div class="mobile-profile-edit-main"><div class="mobile-profile-edit-icon">' + icon('user', 20) + '</div><div><b>Your profile</b><small>Keep your details up to date for accurate scheme matches.</small></div></div><button type="button" class="mobile-profile-edit-btn" onclick="mobileEditProfile()">Edit profile ' + icon('arrow', 15) + '</button></div>';
  }
  function profileFacts(profile) {
    const hidden = new Set(['aadhaar','aadhaar_number','pan','pan_number','bank_account_number','password','password_hash','dob']);
    return Object.entries(profile).filter(([key,value]) => !hidden.has(key.toLowerCase()) && value !== undefined && value !== null && ((Array.isArray(value) && value.length) || (!Array.isArray(value) && value !== ''))).map(([key,value]) => {
      const label = key.replace(/([A-Z])/g,' $1').replace(/_/g,' ').replace(/^./, (ch) => ch.toUpperCase());
      const shown = Array.isArray(value) ? value.join(', ') : (typeof value === 'object' ? JSON.stringify(value) : value);
      return '<div class="row-btn"><span style="color:var(--mut)">' + esc(label) + '</span><b>' + esc(shown) + '</b></div>';
    }).join('');
  }
  function matchList() {
    const list = state.matches.filter((scheme) => {
      const verdict = String(scheme.verdict || '').toUpperCase();
      const isIneligible = verdict.includes('INELIGIBLE');
      const isFull = !isIneligible && verdict.includes('ELIGIBLE') && !verdict.includes('POSS');
      const inFilter = state.matchFilter === 'full' ? isFull : state.matchFilter === 'ineligible' ? isIneligible : !isFull && !isIneligible;
      return inFilter && (scheme.name + scheme.category + scheme.description).toLowerCase().includes(state.query.toLowerCase());
    });
    return schemeListMarkup(list, 'matches');
  }
  function filteredCatalog() {
    const list = state.catalog.filter((scheme) => (!state.category || scheme.category === state.category) && (scheme.name + scheme.description + scheme.benefits.join(' ')).toLowerCase().includes(state.query.toLowerCase()));
    if (state.sort === 'az') list.sort((a, b) => a.name.localeCompare(b.name));
    return list;
  }
  function schemes() {
    const list = filteredCatalog();
    const totalShown = state.catalogCount ? state.catalogCount.toLocaleString('en-IN') + '+' : '4,872+';
    const activeShown = state.catalog.length ? state.catalog.length.toLocaleString('en-IN') : '3,920';
    const quickCats = ['', 'Agriculture', 'Business', 'Education'];
    return '<div class="eyebrow">SCHEMES</div>' +
      '<h1 class="pg-title">Government Schemes</h1>' +
      '<p class="pg-sub">Explore active government schemes across India.</p>' +
      '<div class="search-row">' +
        '<div class="search-box">' + icon('search', 17) + '<input placeholder="Search schemes, benefits, or keywords..." value="' + esc(state.query) + '" oninput="mobileSearchCatalog(this.value)"></div>' +
        '<button type="button" class="filter-btn" onclick="mobileCategorySheet()" aria-label="Filter categories">' + icon('filter', 18) + '</button>' +
      '</div>' +
      '<div class="cat-strip">' +
        quickCats.map((cat) => '<button type="button" class="cat-pill' + (state.category === cat ? ' on' : '') + '" onclick="mobileCategory(\'' + esc(cat).replace(/&#39;/g, '\\&#39;') + '\')">' + esc(cat || 'All Categories') + '</button>').join('') +
        '<button type="button" class="cat-pill' + (state.category && !quickCats.includes(state.category) ? ' on' : '') + '" onclick="mobileCategorySheet()">More</button>' +
      '</div>' +
      '<div class="gcard stat-strip">' +
        '<div class="stat-col"><div><b>' + esc(totalShown) + '</b><small>Total Schemes</small></div></div>' +
        '<div class="stat-col"><div><b>' + esc(activeShown) + '</b><small>Active</small></div></div>' +
        '<div class="stat-col"><div><b>28</b><small>New This Month</small></div></div>' +
      '</div>' +
      '<div class="sec-hd"><h2>' + esc(state.category || 'All Schemes') + '</h2><button type="button" class="sort-pill" onclick="mobileToggleSort()">Sort: ' + (state.sort === 'az' ? 'A–Z' : 'Latest') + ' ▾</button></div>' +
      '<div id="scheme-list">' + schemeListMarkup(list, 'catalog') + '</div>';
  }
  function vault() {
    return '<h1 class="pg-title">My Vault</h1>' +
      '<p class="pg-sub">Your documents, safe and ready</p>' +
      '<div class="gcard vault-box">' +
        '<div class="vault-drop" onclick="mobilePickFile()">' + icon('upload', 34) + '<b>Upload a document</b><small>PDF, JPG or PNG up to 10 MB</small></div>' +
        '<div class="vault-btns">' +
          '<button type="button" class="vault-btn" onclick="mobilePickFile()">' + icon('doc', 17) + '<span>Choose File</span></button>' +
          '<button type="button" class="vault-btn" onclick="mobileTakePhoto()">' + icon('camera', 17) + '<span>Take Photo</span></button>' +
        '</div>' +
      '</div>' +
      (state.documents.length
        ? state.documents.map((doc) => '<div class="gcard doc-row">' + icon('doc', 20) + '<span class="g" style="flex:1;min-width:0"><b style="display:block;font-size:14px">' + esc(doc.originalName || doc.docType || 'Document') + '</b><small style="color:var(--mut);font-size:12px">' + esc(doc.docType || 'Uploaded') + '</small></span><button type="button" class="sort-pill" onclick="mobileDeleteDocument(' + Number(doc.id) + ')">Delete</button></div>').join('')
        : '<div class="gcard vault-empty"><div class="vault-empty-ico">' + icon('doc', 22) + '</div><div><b style="display:block;font-size:14.5px;color:#fff;margin-bottom:2px">No documents uploaded yet</b><span style="font-size:12.5px;color:var(--mut)">Upload and manage your documents here.</span></div></div>');
  }
  function profile() {
    const user = state.user || {};
    const init = (user.name || 'G').trim().charAt(0).toUpperCase();
    return '<div class="eyebrow mut">ACCOUNT</div><h1 class="pg-title">Profile</h1><p class="pg-sub">' + esc(user.email || 'Sign in to sync your profile and eligibility') + '</p>' +
      '<div class="gcard prof-card"><div class="prof-av">' + esc(init) + '</div><div style="flex:1;min-width:0"><b style="display:block;font-size:16px;color:#fff">' + esc(user.name || 'Guest') + '</b><span style="font-size:12.5px;color:var(--mut)">' + esc(user.email || 'Not signed in') + '</span>' + (user.mobile ? '<div style="font-size:12px;color:var(--mut)">' + esc(user.mobile) + '</div>' : '') + '</div></div>' +
      '<div class="grp-lbl">Account</div><div class="gcard">' + rowButton('Edit profile','mobileEditProfile()') + rowButton('Questionnaire','mobileOpenDashboard()') + rowButton('Print OMR sheet','mobileOpenOMR()') + '</div>' +
      '<div class="grp-lbl">Preferences</div><div class="gcard">' + rowButton('Language · ' + (languages.find((item) => item[0] === state.language)?.[1] || 'English'),'mobileLanguage()') + '</div>' +
      '<div class="grp-lbl">Session</div><div class="gcard">' + rowButton('Admin portal','mobileOpenAdmin()') + rowButton(user.email ? 'Log out' : 'Sign in / Register', user.email ? 'mobileLogout()' : 'mobileLogin()') + '</div>';
  }
  function rowButton(label, action) { return '<button type="button" class="row-btn" onclick="' + action + '"><span>' + esc(label) + '</span>' + icon('chev',16) + '</button>'; }
  function render() {
    const page = {home,dash:dashboard,all:schemes,vault,prof:profile}[state.tab] || home;
    $('#scr').innerHTML = page(); $('#scr').scrollTop = 0; renderNav();
  }
  function renderNav() {
    const keys = ['home','dash','all','vault','assistant'], iconsByKey = ['home','dash','list','vault','assistant'];
    const labels = (navLabels[state.language] || navLabels.en).slice(0,4).concat(['AI']);
    $('#tb').innerHTML = keys.map((key,i) => '<button type="button" aria-label="' + (key === 'assistant' ? 'Open YojanaMitra AI assistant' : esc(labels[i])) + '" onclick="' + (key === 'assistant' ? 'mobileToggleChat()' : 'mobileGo(\'' + key + '\')') + '">' + icon(iconsByKey[i],26) + '<span>' + esc(labels[i]) + '</span></button>').join('');
  }
  function openSheet(body, footer) {
    const overlay = document.createElement('div'); overlay.className = 'ov on';
    overlay.innerHTML = '<div class="sh"><div class="gr"></div><div class="sb">' + body + '</div>' + (footer ? '<div class="ft">' + footer + '</div>' : '') + '</div>';
    overlay.addEventListener('click', (event) => { if (event.target === overlay) overlay.remove(); }); $('#app').append(overlay);
  }
  function closeSheet() { state.detailToken = (state.detailToken || 0) + 1; document.querySelectorAll('.ov').forEach((node) => node.remove()); }
  function criteriaFacts(criteria) {
    const facts = [];
    const usable = (value) => value != null && typeof value !== 'boolean' && !/^(?:true|false|null|undefined|n\/a)$/i.test(String(value).trim());
    if (usable(criteria.minAge) || usable(criteria.maxAge)) facts.push('Age: ' + (usable(criteria.minAge) ? criteria.minAge : 'any age') + ' to ' + (usable(criteria.maxAge) ? criteria.maxAge : 'no upper limit'));
    if (criteria.allowedGenders && criteria.allowedGenders.length) facts.push('Gender: ' + criteria.allowedGenders.join(', '));
    if (usable(criteria.minIncome) || usable(criteria.maxIncome)) facts.push('Income range: ' + (usable(criteria.minIncome) ? criteria.minIncome : 'no minimum') + ' to ' + (usable(criteria.maxIncome) ? criteria.maxIncome : 'no maximum'));
    for (const [key,label] of [['allowedCastes','Social category'],['allowedStates','State'],['allowedEducation','Education'],['allowedOccupations','Occupation'],['allowedRationCardTypes','Ration card type']]) if (Array.isArray(criteria[key]) && criteria[key].length) facts.push(label + ': ' + criteria[key].join(', '));
    if (criteria.minEducationLevel) facts.push('Minimum education: ' + criteria.minEducationLevel);
    if (criteria.disabilityRequirement) facts.push('Disability: ' + criteria.disabilityRequirement);
    if (criteria.residenceRequirement) facts.push('Residence: ' + criteria.residenceRequirement);
    return facts;
  }
  function detailFor(scheme, checking) {
    state.selectedScheme = scheme;
    const raw = scheme.raw || {}, criteria = raw.criteria || {};
    const sourceEligibility = parseList(raw.eligibility);
    const eligibility = scheme.eligibility.length ? scheme.eligibility : (sourceEligibility.length ? sourceEligibility : criteriaFacts(criteria));
    const benefits = (scheme.benefits.length ? scheme.benefits : parseList(raw.benefits)).filter((item) => !/name of component\s*standard of assistance|minimum time limit.*reclaiming benefits/i.test(item));
    const documents = parseList(criteria.documentsRequired || raw.documentsRequired || raw.documents_required);
    const summary = cleanContent(scheme.description || '');
    const verdict = scheme.verdict ? '<div class="detail-verdict">' + statusBadge(scheme) + (scheme.matchPercentage != null ? '<span>' + esc(scheme.matchPercentage) + '% match</span>' : '') + '</div>' : '';
    const readinessBody = checking
      ? '<p class="t2">Checking your profile and documents…</p>'
      : '<p class="t2">Check your profile and uploaded documents against this scheme.</p><button class="btn readiness-button" onclick="mobileReadiness(' + Number(scheme.id || 0) + ')">Analyze my readiness</button>';
    const body = '<header class="detail-hero"><div class="detail-mark">' + categoryIcon(scheme.category) + '</div><div class="detail-heading"><div class="detail-eyebrow">Government scheme</div><h2>' + esc(scheme.name) + '</h2><span class="ct">' + esc(scheme.category) + '</span></div></header>' + verdict +
      section('Summary', summary ? '<p class="summary-copy">' + esc(summary) + '</p>' : '<p class="empty-detail">No summary has been provided for this scheme.</p>', '01', 'summary') +
      section('Eligibility conditions', listMarkup(eligibility, 'criteria'), '02', 'eligibility', eligibility.length || '') +
      section('Benefits', listMarkup(benefits, 'benefits'), '03', 'benefits', benefits.length || '') +
      section('Documents required', listMarkup(documents, 'documents'), '04', 'documents', documents.length || '') +
      '<section class="readiness-panel"><div class="readiness-panel-heading"><div><div class="detail-eyebrow">Personalized check</div><h3>Readiness analysis</h3></div></div><div id="readiness-result" class="detail-section-body">' + readinessBody + '</div></section>' +
      (criteria.applicationProcess ? section('How to apply', listMarkup(parseSteps(criteria.applicationProcess), 'steps'), '05', 'steps') : '');
    const apply = scheme.applicationLink ? '<button class="btn" onclick="mobileApply(' + Number(scheme.id || 0) + ')">Open official application</button>' : '';
    openSheet(body, apply + '<button class="btn b2" onclick="mobileCloseDetail()">Close</button>');
    if (checking) mobileReadiness(Number(scheme.id || 0));
  }
  async function openDetail(id, source) {
    const token = ++state.detailToken;
    const list = source === 'matches' ? state.matches : state.catalog;
    const scheme = list.find((item) => Number(item.id) === Number(id));
    if (!scheme) return;
    detailFor(scheme, false);
    if (!scheme.id) return;
    try {
      const response = await fetch('/api/schemes/' + encodeURIComponent(scheme.id), {credentials:'include'});
      const data = await response.json();
      if (token === state.detailToken && document.querySelector('.ov') && response.ok && data.scheme) {
        const fresh = schemeFrom(data.scheme, scheme.verdict);
        fresh.matchPercentage = scheme.matchPercentage;
        const index = list.indexOf(scheme); list[index] = fresh;
        closeSheet(); detailFor(fresh, false);
      }
    } catch (_) { /* Keep the catalog details if the detail endpoint is unavailable. */ }
  }
  function categorySheet() {
    openSheet('<h2 style="margin:6px 0 12px;color:#fff">Categories</h2><div class="gcard">' +
      [''].concat(categoryCounts().map((c) => c.name)).map((cat) => '<button type="button" class="row-btn" onclick="mobileCategory(\'' + esc(cat).replace(/&#39;/g, '\\&#39;') + '\');mobileCloseDetail()"><span>' + esc(cat || 'All Categories') + '</span>' + (state.category === cat ? icon('check', 17) : '') + '</button>').join('') +
    '</div>');
  }
  function languageSheet() {
    openSheet('<h2 style="margin:6px 0 12px;color:#fff">Language</h2><div class="gcard">' + languages.map((language) => '<button type="button" class="row-btn" onclick="mobileSetLanguage(\'' + language[0] + '\')"><span>' + language[1] + '</span>' + (language[0] === state.language ? icon('check',18) : '') + '</button>').join('') + '</div>');
  }
  async function apiUser() {
    const response = await fetch('/api/user', {credentials:'include'});
    if (!response.ok) return null;
    const data = await response.json(); state.user = data.user || null; return data.user || null;
  }
  async function loadCatalog() {
    try {
      const response = await fetch('/api/schemes?limit=5000', {credentials:'include'});
      const data = await response.json(); if (!response.ok || !Array.isArray(data.schemes)) throw Error(data.error || 'Could not load schemes');
      state.catalog = data.schemes.map((item) => schemeFrom(item));
      state.catalogCount = Number(data.total || data.total_items) || state.catalog.length;
      if (state.tab === 'home' || state.tab === 'all') render();
    } catch (error) { state.catalog = []; state.catalogCount = 0; if (state.tab === 'home' || state.tab === 'all') render(); }
  }
  async function loadDocuments() {
    try {
      const response = await fetch('/api/documents', {credentials:'include'});
      if (!response.ok) { state.documents = []; if (state.tab === 'home' || state.tab === 'vault') render(); return; }
      const data = await response.json(); state.documents = data.documents || [];
    } catch (_) { state.documents = []; }
    if (state.tab === 'home' || state.tab === 'vault' || state.tab === 'dash') render();
  }
  async function loadUser() {
    try { await apiUser(); } catch (_) { state.user = null; }
    if (state.tab === 'home' || state.tab === 'dash' || state.tab === 'prof') render();
  }
  async function findMatches() {
    const startedAt = Date.now();
    let questionnaireData = null;
    const loader = window.YMReasoning && window.YMReasoning.fullscreen ? window.YMReasoning.fullscreen({
      phrases: ['Analyzing your citizen profile', 'Scanning central and state schemes', 'Cross-checking eligibility criteria', 'Ranking your best matches'],
      subtitle: 'Checking schemes against your profile.'
    }) : null;
    const action = document.querySelector('.elig-btn');
    if (action) { action.disabled = true; action.textContent = 'Checking…'; }
    try {
      const user = await apiUser();
      if (!user) { window.location.href = 'auth.html#login'; return; }
      const response = await fetch('/api/v2/matches', {method:'POST',credentials:'include',headers:{'Content-Type':'application/json'},body:JSON.stringify({exclude:[]})});
      const data = await response.json(); if (!response.ok) throw Error(data.message || data.error || 'Eligibility check failed');
      applyMatchData(data);
      state.matchChecked = true; state.matchFilter = 'full'; state.tab = 'dash'; render();
      pollMatchAnalysis();
      if (state.matchQuestions.length) questionnaireData = data;
    } catch (error) { if (action) { action.disabled = false; action.textContent = 'Find My Matches →'; } }
    finally {
      await new Promise((resolve) => setTimeout(resolve, Math.max(0, 2000 - (Date.now() - startedAt))));
      if (loader) loader.close();
      if (questionnaireData && window.YM && window.YM.q) window.YM.q.open(questionnaireData);
    }
  }
  function pollMatchAnalysis() {
    if (state.matchPollTimer) clearTimeout(state.matchPollTimer);
    if (!state.matchSummary || !state.matchSummary.analysis_in_progress) return;
    state.matchPollTimer = setTimeout(async () => {
      try {
        const progressRes = await fetch('/api/v2/matches/progress',{credentials:'include'}), progress = await progressRes.json();
        if (!progressRes.ok) throw Error('Could not read match progress');
        if ((Number(progress.queued) || 0) + (Number(progress.running) || 0) === 0) {
          const resultRes = await fetch('/api/v2/matches',{credentials:'include'}), result = await resultRes.json();
          if (resultRes.ok) { applyMatchData(result); render(); }
        } else pollMatchAnalysis();
      } catch (_) { /* Matching results remain available if background polling is interrupted. */ }
    },8000);
  }
  async function runAudit() {
    let user;
    try { user = await apiUser(); }
    catch (_) { showToast('Could not verify your sign-in. Please try again.'); return; }
    if (!user) { window.location.href = 'auth.html#login'; return; }
    if (!window.YM || !window.YM.audit) { showToast('Audit is still loading. Please try again.'); return; }
    window.YM.audit.start();
  }
  async function readiness(id) {
    const result = $('#readiness-result'); if (!result) return;
    if (!state.user) {
      try { if (!await apiUser()) { result.innerHTML = '<p class="t2">Sign in to analyze readiness using your profile and documents.</p><a class="btn" href="auth.html#login">Log in</a>'; return; } }
      catch (_) { result.innerHTML = '<p class="t2">Sign in to analyze readiness using your profile and documents.</p><a class="btn" href="auth.html#login">Log in</a>'; return; }
    }
    result.innerHTML = '<p class="t2">Checking eligibility and documents…</p>';
    try {
      const response = await fetch('/api/schemes/' + encodeURIComponent(id) + '/readiness-ai', {method:'POST',credentials:'include',headers:{'Content-Type':'application/json'},body:'{}'});
      const data = await response.json(); if (!response.ok) throw Error(data.error || 'Readiness analysis failed');
      const badge = (Number(data.score) || 0) + '% readiness';
      const useful = (value) => value != null && typeof value !== 'boolean' && !/^(?:true|false|null|undefined|n\/a)$/i.test(String(value).trim());
      const items = (data.items || []).filter((item) => item && (useful(item.title) || useful(item.text) || useful(item.question))).map((item) => '<div class="readiness-item ' + esc(item.type || 'info') + '"><b>' + esc(cleanContent(item.title || 'Check')) + '</b><p>' + esc(cleanContent(item.text || '')) + '</p>' + (useful(item.question) ? '<p class="readiness-question">' + esc(cleanContent(item.question)) + '</p>' : '') + '</div>').join('');
      result.innerHTML = '<div class="readiness-score">' + badge + '</div>' + (useful(data.readiness_summary) ? '<p>' + esc(cleanContent(data.readiness_summary)) + '</p>' : '') + (items || '<p class="t2">No additional checks were returned.</p>');
    } catch (error) { result.innerHTML = '<p class="readiness-error">' + esc(error.message || 'Readiness analysis failed') + '</p><button class="btn b2" onclick="mobileReadiness(' + Number(id) + ')">Try again</button>'; }
  }
  async function uploadDocument(input) {
    const file = input.files && input.files[0]; if (!file) return;
    if (file.size > 10 * 1024 * 1024) { showToast('Choose a file smaller than 10 MB.'); input.value = ''; return; }
    const data = new FormData(); data.append('file', file);
    try {
      const response = await fetch('/api/documents/upload', {method:'POST',credentials:'include',body:data});
      const result = await response.json(); if (!response.ok) throw Error(result.error || 'Upload failed');
      showToast('Document uploaded.'); await loadDocuments();
    } catch (error) { showToast(error.message || 'Document upload failed.'); }
    finally { input.value = ''; }
  }
  async function deleteDocument(id) {
    if (!window.confirm('Delete this document?')) return;
    try { const response = await fetch('/api/documents/' + encodeURIComponent(id), {method:'POST',credentials:'include'}); const data = await response.json(); if (!response.ok) throw Error(data.error || 'Could not delete document'); showToast('Document deleted.'); await loadDocuments(); }
    catch (error) { showToast(error.message || 'Could not delete document.'); }
  }
  const EDITABLE_PROFILE_FIELDS = ['date_of_birth','gender','state','district','block_taluk','residence_area','marital_status','is_citizen','annual_income','annual_family_income','income_slab','has_ration_card','ration_card_type','has_bank_account','has_aadhaar','has_income_certificate','social_category','religion','is_single_woman','is_tribal','has_domicile_certificate','is_orphan','is_minority','family_type','total_family_members','num_children','num_sons','num_daughters','occupation','employment_status','govt_employee_in_family','is_farmer','owns_agricultural_land','land_size_acres','father_occupation','mother_occupation','education_level','education_status','current_course','institution_type','is_disabled','disability_type','disability_percentage','documents_available','has_pucca_house','house_type','is_bocw_registered','is_pensioner','is_school_dropout','is_first_gen_student','is_landless','achievement_certificates'];
  const PROFILE_SECTIONS = [['Personal details',['date_of_birth','gender','marital_status','is_citizen']],['Location',['state','district','block_taluk','residence_area']],['Income and household',['annual_income','annual_family_income','income_slab','family_type','total_family_members','num_children','num_sons','num_daughters']],['Work and farming',['occupation','employment_status','govt_employee_in_family','is_farmer','owns_agricultural_land','land_size_acres','is_bocw_registered']],['Education',['education_level','education_status','current_course','institution_type','is_school_dropout','is_first_gen_student']],['Other eligibility details',['social_category','religion','is_single_woman','is_tribal','is_orphan','is_minority','is_disabled','disability_type','disability_percentage','has_pucca_house','house_type','is_landless','is_pensioner']],['Documents and accounts',['has_ration_card','ration_card_type','has_bank_account','has_aadhaar','has_income_certificate','has_domicile_certificate','documents_available','achievement_certificates']]];
  const profileFieldKey = (id) => 'mpf-' + id.replace(/[^a-zA-Z0-9_-]/g,'-');
  function profileControl(attr, value) {
    const id = attr.id, key = profileFieldKey(id), type = attr.type, common = ' id="' + key + '" data-profile-field="' + esc(id) + '"';
    if (type === 'bool') return '<select class="mobile-profile-input"' + common + '><option value="">Not provided</option><option value="true"' + (value === true ? ' selected' : '') + '>Yes</option><option value="false"' + (value === false ? ' selected' : '') + '>No</option></select>';
    if (type === 'enum') return '<select class="mobile-profile-input"' + common + '><option value="">Not provided</option>' + (attr.options || []).map((o) => '<option value="' + esc(o.value) + '"' + (String(o.value) === String(value == null ? '' : value) ? ' selected' : '') + '>' + esc(o.label) + '</option>').join('') + '</select>';
    if (type === 'multi_enum') { const values = Array.isArray(value) ? value.map(String) : []; return '<select class="mobile-profile-input" multiple' + common + '>' + (attr.options || []).map((o) => '<option value="' + esc(o.value) + '"' + (values.includes(String(o.value)) ? ' selected' : '') + '>' + esc(o.label) + '</option>').join('') + '</select><small class="mobile-profile-help">Select one or more options.</small>'; }
    const inputType = type === 'date' ? 'date' : (type === 'int' || type === 'float' ? 'number' : 'text');
    const val = value == null ? '' : (Array.isArray(value) ? value.join(', ') : String(value));
    return '<input class="mobile-profile-input" type="' + inputType + '"' + common + ' value="' + esc(val) + '"' + ((inputType === 'number' && attr.min != null) ? ' min="' + Number(attr.min) + '"' : '') + ((inputType === 'number' && attr.max != null) ? ' max="' + Number(attr.max) + '"' : '') + '>';
  }
  async function editProfile() {
    const user = await apiUser(); if (!user) { window.location.href = 'auth.html#login'; return; }
    try {
      const [pRes, aRes] = await Promise.all([fetch('/api/v2/profile',{credentials:'include'}),fetch('/api/v2/attributes',{credentials:'include'})]);
      const profile = await pRes.json(), catalogue = await aRes.json();
      if (!pRes.ok || !aRes.ok) throw Error(profile.error || catalogue.error || 'Could not load your profile');
      state.profileFacts = profile.attributes || {}; state.profileAttributes = catalogue.attributes || [];
      const attrs = new Map(state.profileAttributes.map((a) => [a.id,a]));
      const account = profile.account || user;
      const sections = PROFILE_SECTIONS.map(([title,ids]) => {
        const fields = ids.filter((id) => EDITABLE_PROFILE_FIELDS.includes(id) && attrs.has(id)).map((id) => {
          const attr = attrs.get(id), fact = state.profileFacts[id], value = fact && fact.value;
          return '<label class="mobile-profile-field" data-profile-wrap="' + esc(id) + '"><span>' + esc(attr.label) + '</span>' + profileControl(attr,value) + (attr.help ? '<small class="mobile-profile-help">' + esc(attr.help) + '</small>' : '') + '</label>';
        }).join('');
        return fields ? '<div class="mobile-profile-section"><h3>' + esc(title) + '</h3>' + fields + '</div>' : '';
      }).join('');
      const body = '<div class="mobile-profile-form"><div class="detail-eyebrow">Your information</div><h2>Edit profile</h2><p class="t2">These saved details are used by the same eligibility matcher as desktop.</p><div class="mobile-profile-section"><h3>Account</h3><label class="mobile-profile-field"><span>Name</span><input class="mobile-profile-input" name="account-name" value="' + esc(account.name || '') + '"></label><label class="mobile-profile-field"><span>Email</span><input class="mobile-profile-input" value="' + esc(account.email || '') + '" disabled><small class="mobile-profile-help">Email is managed by your sign-in provider.</small></label><label class="mobile-profile-field"><span>Mobile number</span><input class="mobile-profile-input" name="account-mobile" type="tel" inputmode="tel" value="' + esc(account.mobile || '') + '"></label></div>' + sections + '</div>';
      openSheet(body,'<button type="button" class="btn" onclick="mobileSaveProfile()">Save profile</button><button type="button" class="btn b2" onclick="mobileCloseDetail()">Cancel</button>');
      document.querySelectorAll('[data-profile-field]').forEach((el) => el.addEventListener('change',applyMobileProfileRules));
      applyMobileProfileRules();
    } catch (error) { showToast(error.message || 'Could not load your profile.'); }
  }
  function applyMobileProfileRules() {
    const value = (id) => document.querySelector('[data-profile-field="' + id + '"]')?.value || '';
    const hidden = {
      num_children: value('marital_status') === 'never_married', num_sons: value('marital_status') === 'never_married', num_daughters: value('marital_status') === 'never_married',
      ration_card_type: value('has_ration_card') === 'false', land_size_acres: value('owns_agricultural_land') === 'false',
      current_course: !!value('education_status') && value('education_status') !== 'pursuing',
      institution_type: !!value('education_status') && value('education_status') !== 'pursuing',
      is_single_woman: !!value('gender') && value('gender') !== 'female',
      disability_type: value('is_disabled') !== 'true', disability_percentage: value('is_disabled') !== 'true',
    };
    Object.entries(hidden).forEach(([id,isHidden]) => { const node = document.querySelector('[data-profile-wrap="' + id + '"]'); if (node) node.hidden = isHidden; });
  }
  async function saveProfile() {
    const values = {};
    document.querySelectorAll('[data-profile-field]').forEach((el) => {
      const id = el.dataset.profileField, type = (state.profileAttributes.find((a) => a.id === id) || {}).type;
      if (el.closest('[data-profile-wrap]')?.hidden) { values[id] = null; return; }
      if (type === 'bool') values[id] = el.value === '' ? null : el.value === 'true';
      else if (type === 'multi_enum') values[id] = Array.from(el.selectedOptions).map((o) => o.value);
      else if (el.value === '') values[id] = null;
      else if (type === 'int' || type === 'float') values[id] = Number(el.value);
      else values[id] = el.value.trim();
    });
    const name = document.querySelector('[name="account-name"]')?.value.trim() || '';
    const mobile = document.querySelector('[name="account-mobile"]')?.value.trim() || '';
    const body = document.querySelector('.sb'); if (body) body.style.opacity = '.55';
    try {
      const response = await fetch('/api/v2/profile',{method:'PUT',credentials:'include',headers:{'Content-Type':'application/json'},body:JSON.stringify({account:{name,mobile},attributes:values})});
      const data = await response.json(); if (!response.ok) throw Error(Object.values(data.errors || {})[0] || data.message || data.error || 'Could not save your profile');
      state.user = Object.assign({},state.user || {},data.profile && data.profile.account || {},{profileScore:state.user && state.user.profileScore});
      closeSheet(); try { await apiUser(); } catch (_) {} render(); showToast('Profile saved. Matches now use your updated details.');
    } catch (error) { if (body) body.style.opacity = ''; showToast(error.message || 'Could not save your profile.'); }
  }
  function matchQuestions() {
    const q = state.matchQuestions[0]; if (!q) return;
    const options = q.options || [];
    let control = '';
    if (options.length) control = '<select id="mobile-match-answer" class="mobile-profile-input"' + (q.input === 'multi' ? ' multiple' : '') + (q.input === 'multi' ? '' : '><option value="">Choose an answer</option') + '>' + options.map((o,i) => '<option value="' + i + '">' + esc(o.label) + '</option>').join('') + '</select>';
    else control = '<input id="mobile-match-answer" class="mobile-profile-input" type="' + (q.input === 'number' ? 'number' : q.input === 'date' ? 'date' : 'text') + '" placeholder="Your answer">';
    openSheet('<div class="detail-eyebrow">Quick question · ' + state.matchQuestions.length + ' remaining</div><h2>' + esc(q.text || 'Please provide a detail') + '</h2>' + (q.help ? '<p class="t2">' + esc(q.help) + '</p>' : '') + control,'<button type="button" class="btn" onclick="mobileSubmitMatchAnswer()">Save and continue</button><button type="button" class="btn b2" onclick="mobileSkipMatchQuestion()">Skip</button>');
    if (options.length) document.querySelector('#mobile-match-answer')._ymOptions = options;
  }
  async function submitMatchAnswer(skip) {
    const q = state.matchQuestions[0]; if (!q) { closeSheet(); return; }
    const control = document.querySelector('#mobile-match-answer'); let value;
    if (!skip && control) {
      if (q.options && q.options.length) { const indices = q.input === 'multi' ? Array.from(control.selectedOptions).map((o) => Number(o.value)) : (control.value === '' ? [] : [Number(control.value)]); if (!indices.length) { showToast('Choose an answer or skip this question.'); return; } value = q.input === 'multi' ? indices.map((i) => control._ymOptions[i].value) : control._ymOptions[indices[0]].value; }
      else { value = control.value.trim(); if (!value) { showToast('Enter an answer or skip this question.'); return; } if (q.input === 'number') value = Number(value); }
    }
    try {
      if (!skip) {
        const response = await fetch('/api/v2/answers',{method:'POST',credentials:'include',headers:{'Content-Type':'application/json'},body:JSON.stringify({answers:[{attribute:q.attribute,value,question:q.text}],exclude:[],rerun:'fast'})});
        const data = await response.json(); if (!response.ok) throw Error(data.message || data.error || 'Could not save answer');
        if (data.matches) applyMatchData(data.matches);
      }
      if (skip) state.matchQuestions.shift(); closeSheet();
      if (state.matchQuestions.length) matchQuestions(); else { render(); showToast('Your match results are up to date.'); }
    } catch (error) { showToast(error.message || 'Could not save answer.'); }
  }
  function applyMatchData(data) {
    state.matches = ['eligible','possible','ineligible'].flatMap((status) => (data[status] || []).map((item) => schemeFrom(item,String(status).toUpperCase())));
    state.matchSummary = data.summary || null; state.matchQuestions = (data.questionnaire && data.questionnaire.questions) || []; state.matchChecked = true;
    pollMatchAnalysis();
  }
  function applyScheme(id) {
    const scheme = state.selectedScheme; const url = scheme && Number(scheme.id) === Number(id) ? scheme.applicationLink : '';
    if (!url) { showToast('The official application link is not available for this scheme.'); return; }
    window.open(url, '_blank', 'noopener,noreferrer');
  }
  async function logout() { try { await fetch('/api/logout',{method:'POST',credentials:'include'}); } finally { window.location.href='auth.html#login'; } }
  function go(tab) {
    if (tab === 'home') { window.location.href = 'mobile_home.html'; return; }
    state.tab = tab; state.query = ''; if (tab !== 'all') state.category = '';
    state.visibleSchemeCount = 30;
    window.location.hash = tab;
    render();
    if (tab === 'prof') loadUser(); else if (tab === 'vault') loadDocuments();
  }
  function updateSearch(value, target) {
    state.query = value; const node = $(target); if (!node) return;
    state.visibleSchemeCount = 30;
    node.innerHTML = target === '#scheme-list'
      ? schemeListMarkup(filteredCatalog(), 'catalog')
      : matchList();
  }
  function loadMore(source) {
    state.visibleSchemeCount += 30;
    const node = $(source === 'matches' ? '#match-list' : '#scheme-list'); if (!node) return;
    if (source === 'matches') node.innerHTML = matchList();
    else node.innerHTML = schemeListMarkup(state.catalog.filter((scheme) => (!state.category || scheme.category === state.category) && (scheme.name + scheme.description + scheme.benefits.join(' ')).toLowerCase().includes(state.query.toLowerCase())), 'catalog');
  }
  function handleCategory(category) { state.category = category; state.query = ''; go('all'); }
  function dashSearch(q) { state.category = ''; state.query = (q || '').trim(); state.tab = 'all'; window.location.hash = 'all'; render(); }
  function toggleSort() { state.sort = state.sort === 'latest' ? 'az' : 'latest'; render(); }
  function setMatchFilter(filter) { state.matchFilter = filter; render(); }
  function setLanguage(code) { state.language = code; closeSheet(); render(); }
  window.mobileGo = go;
  window.mobileDetail = openDetail;
  window.mobileTheme = toggleTheme;
  window.mobileLanguage = languageSheet;
  window.mobileCategorySheet = categorySheet;
  window.mobileDashSearch = dashSearch;
  window.mobileToggleSort = toggleSort;
  window.mobileSetLanguage = setLanguage;
  window.mobileCategory = handleCategory;
  window.mobileSearchCatalog = (value) => updateSearch(value,'#scheme-list');
  window.mobileSearchMatches = (value) => updateSearch(value,'#match-list');
  window.mobileLoadMore = loadMore;
  window.mobileMatchFilter = setMatchFilter;
  window.mobileFindMatches = findMatches;
  window.mobileRunAudit = runAudit;
  window.mobileCloseDetail = closeSheet;
  window.mobileReadiness = readiness;
  window.mobileApply = applyScheme;
  window.mobilePickFile = async () => { if (!state.user && !await apiUser()) { window.location.href = 'auth.html#login'; return; } $('#doc-file-picker').click(); };
  window.mobileTakePhoto = async () => { if (!state.user && !await apiUser()) { window.location.href = 'auth.html#login'; return; } $('#camera-file-picker').click(); };
  window.mobileUploadDocument = uploadDocument;
  window.mobileDeleteDocument = deleteDocument;
  window.mobileEditProfile = editProfile;
  window.mobileToggleChat = () => { if (typeof window.toggleChat === 'function') window.toggleChat(); else showToast('The assistant is still loading. Try again in a moment.'); };
  window.mobileSaveProfile = saveProfile;
  window.mobileMatchQuestions = matchQuestions;
  window.mobileSubmitMatchAnswer = () => submitMatchAnswer(false);
  window.mobileSkipMatchQuestion = () => submitMatchAnswer(true);
  window.mobileOpenDashboard = () => { window.location.href = 'dashboard.html'; };
  window.mobileOpenOMR = () => { window.location.href = 'dashboard.html?open=omr'; };
  window.mobileOpenAdmin = () => { window.location.href = 'admin.html'; };
  window.mobileLogin = () => { window.location.href = 'auth.html#login'; };
  window.mobileLogout = logout;
  render();
  Promise.all([loadCatalog(),loadUser(),loadDocuments()]);
})();
