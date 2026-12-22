/* 미니 DOM 스텁으로 빌드된 페이지의 인라인 스크립트를 실행하고,
 * 입력 변경 → DOM 결과가 Python 계산(calc.py)과 같은지 대조한다.
 * (브라우저 바이너리가 없어 Playwright 캡처가 불가한 환경에서의 DOM·JS 런타임 검증용)
 *
 * 사용: node tests/dom_runner.js <snapshot.json> <calculator.js> <expect.json>
 */
'use strict';

const fs = require('fs');
const path = require('path');

const [, , snapPath, calcPath, expectPath] = process.argv;
const snap = JSON.parse(fs.readFileSync(snapPath, 'utf8'));
const expectAll = JSON.parse(fs.readFileSync(expectPath, 'utf8'));
const Calculator = require(path.resolve(calcPath));

function parseSelector(sel) {
  sel = sel.trim();
  const m = sel.match(/^([a-zA-Z][\w-]*)?/);
  const tag = m[1] || null;
  let rest = sel.slice(tag ? tag.length : 0);
  const classes = [];
  const attrs = [];
  const re = /(?:\.([\w-]+))|(?:\[([\w-]+)(?:="([^"]*)")?\])/g;
  let mm;
  while ((mm = re.exec(rest))) {
    if (mm[1]) classes.push(mm[1]);
    else attrs.push([mm[2], mm[3] === undefined ? null : mm[3]]);
  }
  return { tag, classes, attrs };
}

function matches(el, s) {
  if (s.tag && el.tagName !== s.tag.toUpperCase()) return false;
  for (const c of s.classes) if (!el.classList.contains(c)) return false;
  for (const [name, val] of s.attrs) {
    if (val === null) { if (!(name in el.attrs)) return false; }
    else if (el.attrs[name] !== val) return false;
  }
  return true;
}

class El {
  constructor(node, doc) {
    this.tagName = node.tag.toUpperCase();
    this.attrs = Object.assign({}, node.attrs);
    this.children = [];
    this._text = node.text || '';
    this._listeners = {};
    this.doc = doc;
    this.value = this.attrs.value !== undefined ? this.attrs.value : '';
    this.checked = 'checked' in this.attrs;
    this.parentEl = null;
    const self = this;
    this.classList = {
      contains: (c) => (self.attrs.class || '').split(/\s+/).includes(c),
      add: (c) => { const a = (self.attrs.class || '').split(/\s+/).filter(Boolean); if (!a.includes(c)) a.push(c); self.attrs.class = a.join(' '); },
      remove: (c) => { self.attrs.class = (self.attrs.class || '').split(/\s+/).filter((x) => x && x !== c).join(' '); },
      toggle: (c, force) => {
        const has = self.classList.contains(c);
        const want = force === undefined ? !has : !!force;
        if (want) self.classList.add(c); else self.classList.remove(c);
        return want;
      },
    };
  }
  get id() { return this.attrs.id || ''; }
  get className() { return this.attrs.class || ''; }
  set className(v) { this.attrs.class = v; }
  get hidden() { return 'hidden' in this.attrs; }
  set hidden(v) { if (v) this.attrs.hidden = ''; else delete this.attrs.hidden; }
  getAttribute(n) { return n in this.attrs ? this.attrs[n] : null; }
  setAttribute(n, v) { this.attrs[n] = String(v); }
  hasAttribute(n) { return n in this.attrs; }
  get textContent() {
    if (this.children.length) return this.children.map((c) => c.textContent).join('');
    return this._text;
  }
  set textContent(v) { this.children = []; this._text = String(v); }
  set innerHTML(v) { if (v === '') { this.children = []; this._text = ''; } }
  appendChild(child) { child.parentEl = this; this.children.push(child); return child; }
  addEventListener(type, fn) { (this._listeners[type] = this._listeners[type] || []).push(fn); }
  dispatch(type) { (this._listeners[type] || []).forEach((fn) => fn({ target: this, currentTarget: this })); }
  descendants(out = []) { for (const c of this.children) { out.push(c); c.descendants(out); } return out; }
  querySelectorAll(sel) { const s = parseSelector(sel); return this.descendants().filter((el) => matches(el, s)); }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
}

function buildDom(nodes) {
  const all = [];
  const doc = {
    _root: null,
    body: null,
    createElement(tag) { return new El({ tag, attrs: {}, text: '' }, doc); },
    getElementById(id) { return all.find((el) => el.id === id) || null; },
    querySelectorAll(sel) { const s = parseSelector(sel); return all.filter((el) => matches(el, s)); },
    querySelector(sel) { return doc.querySelectorAll(sel)[0] || null; },
    addEventListener() {},
  };
  const els = nodes.map((n) => { const e = new El(n, doc); all.push(e); return e; });
  nodes.forEach((n, i) => {
    if (n.parent >= 0 && els[n.parent]) els[n.parent].children.push(els[i]);
  });
  doc._root = els[0] || null;
  return { doc, all };
}

const { doc, all } = buildDom(snap.nodes);
const appDataEl = doc.getElementById('app-data');
if (!appDataEl) throw new Error('app-data 없음');

// 인라인 스크립트 실행
for (const code of snap.scripts) {
  const fn = new Function('document', 'Calculator', code);
  fn(doc, Calculator);
}

const fmt = new Intl.NumberFormat('ko-KR');
const won = (n) => fmt.format(Math.round(n)) + '원';
const signed = (n) => (n > 0 ? '+' + fmt.format(Math.round(n)) + '원' : n < 0 ? '−' + fmt.format(Math.abs(Math.round(n))) + '원' : '0원');

const failures = [];
let stepCount = 0;

function check(name, actual, expected, ctx) {
  if (String(actual) !== String(expected)) {
    failures.push(`[${ctx}] ${name}: DOM=${JSON.stringify(actual)} ≠ expected=${JSON.stringify(expected)}`);
  }
}

function applyAction(a) {
  if (!a) return;
  if (a.type === 'set') {
    const el = doc.querySelector(`[${a.attr}="${a.name}"]`);
    if (!el) throw new Error('selector 없음: ' + a.attr + '=' + a.name);
    el.value = String(a.value);
    el.dispatch('input');
  } else if (a.type === 'toggle') {
    const el = doc.getElementById(a.id);
    el.checked = !!a.value;
    el.dispatch('change');
  } else if (a.type === 'click') {
    const el = doc.querySelector(a.selector);
    if (!el) throw new Error('selector 없음: ' + a.selector);
    el.dispatch('click');
  } else if (a.type === 'select') {
    const el = doc.querySelector(`[${a.attr}]`);
    if (!el) throw new Error('selector 없음: [' + a.attr + ']');
    el.value = String(a.value);
    el.dispatch('change');
  }
}

function checkPage(expect) {
  const inpt = expect.input || {};
  if (expect.outs) {
    for (const k of Object.keys(expect.outs)) {
      const el = doc.querySelector(`[data-out="${k}"]`);
      if (!el) { failures.push(`[${expect.desc}] [data-out=${k}] 없음`); continue; }
      check(`out.${k}`, el.textContent, expect.outs[k], expect.desc);
    }
  }
  if (expect.states) {
    for (const k of Object.keys(expect.states)) {
      const el = doc.querySelector(`[data-out="${k}"]`);
      if (!el) { failures.push(`[${expect.desc}] state [data-out=${k}] 없음`); continue; }
      check(`state.${k}.hidden`, el.hidden, !expect.states[k], expect.desc);
    }
  }
  if (expect.gaps) {
    for (const slug of Object.keys(expect.gaps)) {
      const art = doc.querySelector(`.result[data-slug="${slug}"]`);
      if (!art) { failures.push(`[${expect.desc}] gap result 없음: ${slug}`); continue; }
      const g = art.querySelector('[data-gap]');
      if (!g) { failures.push(`[${expect.desc}] [data-gap] 없음: ${slug}`); continue; }
      check(`${slug}.gap`, g.textContent, expect.gaps[slug], expect.desc);
    }
  }
  if (expect.visibleGroup !== undefined) {
    let vis = [];
    doc.querySelectorAll('[data-ck-group]').forEach((el) => { if (!el.hidden) vis.push(el.getAttribute('data-ck-group')); });
    check('visibleGroup', vis.join(','), expect.visibleGroup, expect.desc);
  }
  if (expect.ckCount !== undefined) {
    const el = doc.querySelector('[data-out="ckCount"]');
    if (el) check('ckCount', el.textContent, expect.ckCount, expect.desc);
  }
  const sumCatsEl = doc.querySelector('[data-out="sumCats"]');
  if (sumCatsEl) check('sumCats', sumCatsEl.textContent, won(inpt.sumCats), expect.desc);
  const otherEl = doc.querySelector('[data-out="other"]');
  if (otherEl) check('other', otherEl.textContent, won(inpt.other), expect.desc);
  const bestNetEl = doc.querySelector('[data-out="bestNet"]');
  if (bestNetEl) check('bestNet', bestNetEl.textContent, won(expect.bestNet), expect.desc);
  const bestNameEl = doc.querySelector('[data-out="bestName"]');
  if (bestNameEl) check('bestName', bestNameEl.textContent, expect.bestName, expect.desc);
  const daysEl = doc.querySelector('[data-out="days"]');
  if (daysEl) check('days', daysEl.textContent, expect.days + '일', expect.desc);
  const warnEl = doc.querySelector('[data-out="warn"]');
  if (warnEl) {
    check('warn.hidden', warnEl.hidden, !inpt.totalAdjusted, expect.desc);
    if (inpt.totalAdjusted) check('warn.text', warnEl.textContent.includes(won(inpt.sumCats)), true, expect.desc);
  }
  for (const r of (expect.results || [])) {
    const art = doc.querySelector('.result[data-slug="' + r.slug + '"]');
    if (!art) { failures.push(`[${expect.desc}] result 없음: ${r.slug}`); continue; }
    const q = (sel) => art.querySelector(sel);
    for (const f of Object.keys(r.fields)) {
      const el = q(`[data-field="${f}"]`);
      if (!el) { failures.push(`[${expect.desc}] field 없음: ${r.slug} ${f}`); continue; }
      check(`${r.slug}.${f}`, el.textContent, r.fields[f], expect.desc);
    }
    const bestTag = q('[data-best]');
    if (bestTag) check(`${r.slug}.bestTag.hidden`, bestTag.hidden, !r.isBest, expect.desc);
    check(`${r.slug}.isBestClass`, art.classList.contains('is-best'), r.isBest, expect.desc);
    const ul = q('[data-field="lines"]');
    if (ul) {
      const lis = ul.children;
      check(`${r.slug}.lines.count`, lis.length, r.lines.length, expect.desc);
      r.lines.forEach((ln, i) => {
        if (!lis[i]) return;
        if (ln.amount === null) {
          check(`${r.slug}.lines[${i}]`, lis[i].textContent, ln.label, expect.desc);
        } else {
          const spans = lis[i].children;
          check(`${r.slug}.lines[${i}].label`, spans[0] ? spans[0].textContent : '', ln.label, expect.desc);
          check(`${r.slug}.lines[${i}].amount`, spans[1] ? spans[1].textContent : '', won(ln.amount), expect.desc);
        }
      });
    }
  }
}

for (const exp of expectAll.steps) {
  applyAction(exp.action);
  checkPage(exp);
  stepCount += 1;
}

if (failures.length) {
  console.error(`DOM JS test FAILED (${failures.length})`);
  failures.slice(0, 60).forEach((f) => console.error('  - ' + f));
  process.exit(1);
}
console.log(`[ok] DOM JS test: ${stepCount} steps passed (${snap.page})`);
