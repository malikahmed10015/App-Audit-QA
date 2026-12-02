#!/usr/bin/env python3
"""Crawl an HTML app prototype like a QA tester.

Explores every reachable screen/state by clicking every interactive element
(replaying click paths from a fresh load), then checks each state for:
  JS errors, dead clicks, dead ends (no way forward/back), WCAG contrast,
  touch targets < 44px, horizontal overflow, clipped text, tiny text,
  off-grid spacing, missing labels on icon-only buttons.
Also re-runs every state in dark mode and at 130% / 200% text zoom.

Usage: python3 crawl_prototype.py <index.html|url> <out_dir> [--max-states 80] [--width 412 --height 915]
Output: <out_dir>/findings.json, <out_dir>/states.json, <out_dir>/shots/*.png
"""
import argparse, json, hashlib, os, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

CLICKABLE_JS = r"""
() => {
  const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05 &&
      r.bottom > 0 && r.right > 0 && r.top < innerHeight * 3 && r.left < innerWidth; };
  const sel = el => { if (el.id) return '#' + CSS.escape(el.id);
    const parts = []; let e = el;
    while (e && e.nodeType === 1 && e !== document.body) { let i = 1, s = e;
      while ((s = s.previousElementSibling)) if (s.tagName === e.tagName) i++;
      parts.unshift(e.tagName.toLowerCase() + ':nth-of-type(' + i + ')'); e = e.parentElement; }
    return 'body > ' + parts.join(' > '); };
  const all = [...document.querySelectorAll('a,button,input,select,textarea,label,summary,[onclick],[role=button],[role=tab],[role=link],[role=switch],[role=checkbox],[tabindex],[data-nav],[data-screen],[data-go]')];
  for (const el of document.querySelectorAll('div,span,li,img,svg,section,article,p,i'))
    if (getComputedStyle(el).cursor === 'pointer' && !all.includes(el)) all.push(el);
  // drop elements whose clickable ancestor is already listed (avoid double clicks)
  const set = new Set(all);
  const out = [];
  for (const el of all) {
    if (!vis(el) || el.disabled) continue;
    let p = el.parentElement, nested = false;
    while (p) { if (set.has(p) && getComputedStyle(el).cursor !== 'pointer' && el.tagName !== 'BUTTON' && el.tagName !== 'A') { nested = true; break; } p = p.parentElement; }
    if (nested) continue;
    const r = el.getBoundingClientRect();
    const label = (el.getAttribute('aria-label') || el.innerText || el.value || el.title || el.getAttribute('alt') || '').trim().slice(0, 60);
    out.push({ sel: sel(el), tag: el.tagName.toLowerCase(), type: el.type || '', label, w: Math.round(r.width), h: Math.round(r.height) });
  }
  return out;
}
"""

SIGNATURE_JS = r"""
() => { const vis = [];
  const walk = n => { for (const c of n.children) { const r = c.getBoundingClientRect(); const s = getComputedStyle(c);
      if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity < 0.05) continue;
      if (r.width > 0 && r.height > 0 && r.top < innerHeight && r.bottom > 0 && r.left < innerWidth && r.right > 0) {
        if (!c.children.length && c.innerText) vis.push(c.innerText.trim().slice(0, 40)); }
      walk(c); } };
  walk(document.body); return location.hash + '|' + vis.slice(0, 60).join('|'); }
"""

AUDIT_JS = r"""
() => {
  const F = [];
  const parse = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const blend = (top, bot) => ({ r: top.r * top.a + bot.r * (1 - top.a), g: top.g * top.a + bot.g * (1 - top.a), b: top.b * top.a + bot.b * (1 - top.a), a: 1 });
  const bgOf = el => { const stack = []; let e = el, img = false;
    while (e && e.nodeType === 1) { const s = getComputedStyle(e); if (s.backgroundImage && s.backgroundImage !== 'none') img = true;
      const c = parse(s.backgroundColor); if (c && c.a > 0) { stack.push(c); if (c.a >= 1) break; } e = e.parentElement; }
    let bg = { r: 255, g: 255, b: 255, a: 1 }; for (let i = stack.length - 1; i >= 0; i--) bg = blend(stack[i], bg); return { bg, img }; };
  const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && r.top < innerHeight * 4 && r.bottom > 0; };
  const name = el => (el.innerText || el.getAttribute('aria-label') || el.tagName).trim().replace(/\s+/g, ' ').slice(0, 50);
  // text checks
  const seen = new Set();
  for (const el of document.querySelectorAll('body *')) {
    if (!vis(el)) continue;
    const s = getComputedStyle(el);
    const ownText = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length);
    if (ownText) {
      const fs = parseFloat(s.fontSize), fw = +s.fontWeight || 400;
      const fg = parse(s.color); const { bg, img } = bgOf(el);
      if (fg) { const f = blend({ ...fg, a: fg.a * (+s.opacity || 1) }, bg); const L1 = lum(f), L2 = lum(bg);
        const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
        const large = fs >= 24 || (fs >= 18.66 && fw >= 700); const need = large ? 3 : 4.5;
        if (ratio < need && !img) F.push({ rule: 'contrast', sev: ratio < 3 ? 'P1' : 'P2', text: name(el), detail: `ratio ${ratio.toFixed(2)} < ${need} (fg ${s.color} on bg rgb(${bg.r|0},${bg.g|0},${bg.b|0}), ${fs}px/${fw})` }); }
      if (fs < 11) F.push({ rule: 'tiny-text', sev: 'P2', text: name(el), detail: `${fs}px` });
      if ((s.textOverflow === 'ellipsis' || s.overflow === 'hidden' || s.overflowX === 'hidden') && el.scrollWidth > el.clientWidth + 1)
        F.push({ rule: 'clipped-text', sev: 'P2', text: name(el), detail: `scrollWidth ${el.scrollWidth} > ${el.clientWidth}` });
      if (s.overflow === 'hidden' && el.scrollHeight > el.clientHeight + 2 && s.webkitLineClamp === 'none')
        F.push({ rule: 'clipped-text-vertical', sev: 'P2', text: name(el), detail: `scrollHeight ${el.scrollHeight} > ${el.clientHeight}` });
    }
    // off-grid spacing (4px grid)
    for (const p of ['paddingTop', 'paddingLeft', 'marginTop', 'gap']) { const v = parseFloat(s[p]); if (v > 2 && v % 2 !== 0 && !seen.has(p + v)) { seen.add(p + v); F.push({ rule: 'off-grid-spacing', sev: 'P3', text: name(el), detail: `${p} ${v}px not on 4/8 grid` }); } }
  }
  // interactive checks
  for (const el of document.querySelectorAll('a,button,input,select,[role=button],[onclick],[role=tab],[role=switch]')) {
    if (!vis(el)) continue; const r = el.getBoundingClientRect();
    if ((r.width < 44 || r.height < 44) && !['checkbox', 'radio'].includes(el.type) && el.tagName !== 'INPUT') {
      // allow if padded hit area via ::before is impossible to detect; flag anyway as P2
      F.push({ rule: 'touch-target', sev: r.width < 32 || r.height < 32 ? 'P1' : 'P2', text: name(el), detail: `${Math.round(r.width)}x${Math.round(r.height)}px < 48dp` }); }
    const txt = (el.innerText || '').trim(); const lab = el.getAttribute('aria-label') || el.title || (el.querySelector('img[alt]') || {}).alt;
    if (!txt && !lab && el.tagName !== 'INPUT') F.push({ rule: 'no-accessible-name', sev: 'P2', text: el.outerHTML.slice(0, 80), detail: 'icon-only control without aria-label' });
  }
  for (const el of document.querySelectorAll('input,textarea,select')) { if (!vis(el)) continue;
    const id = el.id; const has = el.getAttribute('aria-label') || el.placeholder || (id && document.querySelector(`label[for="${id}"]`)) || el.closest('label');
    if (!has) F.push({ rule: 'input-no-label', sev: 'P2', text: el.outerHTML.slice(0, 80), detail: 'field has no label/placeholder' }); }
  const VW = window.__VW || innerWidth;
  if (document.documentElement.scrollWidth > VW + 1) {
    const wide = [...document.querySelectorAll('body *')].filter(e => vis(e) && e.getBoundingClientRect().right > VW + 1 && getComputedStyle(e).position !== 'fixed').map(name).slice(0, 3).join(' / ');
    F.push({ rule: 'horizontal-overflow', sev: 'P1', text: wide || 'page', detail: `content width ${document.documentElement.scrollWidth} > screen ${VW}` }); }
  // overlapping elements: leaf text boxes overlapping siblings
  const leaves = [...document.querySelectorAll('body *')].filter(e => vis(e) && !e.children.length && e.innerText && e.innerText.trim()).slice(0, 400);
  for (let i = 0; i < leaves.length; i++) for (let j = i + 1; j < leaves.length; j++) {
    const a = leaves[i].getBoundingClientRect(), b = leaves[j].getBoundingClientRect();
    const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (ox > 4 && oy > 4 && !leaves[i].contains(leaves[j]) && !leaves[j].contains(leaves[i])) F.push({ rule: 'overlap', sev: 'P1', text: name(leaves[i]) + ' ⟂ ' + name(leaves[j]), detail: `overlap ${ox|0}x${oy|0}px` }); }
  return F;
}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('target'); ap.add_argument('out')
    ap.add_argument('--max-states', type=int, default=80)
    ap.add_argument('--max-clicks', type=int, default=40)
    ap.add_argument('--width', type=int, default=412); ap.add_argument('--height', type=int, default=915)
    ap.add_argument('--no-variants', action='store_true', help='skip dark mode / font-scale re-runs')
    a = ap.parse_args()
    url = a.target if a.target.startswith('http') else Path(a.target).resolve().as_uri()
    out = Path(a.out); (out / 'shots').mkdir(parents=True, exist_ok=True)
    findings, states, edges = [], {}, []
    errors = []

    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(viewport={'width': a.width, 'height': a.height}, device_scale_factor=1, has_touch=True, is_mobile=True)
        ctx.add_init_script(f'window.__VW = {a.width}')
        page = ctx.new_page()
        cur_path = {'v': []}
        page.on('pageerror', lambda e: errors.append({'rule': 'js-exception', 'sev': 'P0', 'text': str(e)[:200], 'path': list(cur_path['v'])}))
        page.on('console', lambda m: m.type == 'error' and errors.append({'rule': 'console-error', 'sev': 'P1', 'text': m.text[:200], 'path': list(cur_path['v'])}))
        page.on('dialog', lambda d: d.dismiss())

        def load(path):
            cur_path['v'] = []
            page.goto(url, wait_until='load'); page.wait_for_timeout(500)
            for s in path:
                cur_path['v'].append(s)
                try: page.click(s, timeout=1500, force=True); page.wait_for_timeout(250)
                except Exception: return False
            return True

        def sig():
            return hashlib.md5(page.evaluate(SIGNATURE_JS).encode()).hexdigest()[:10]

        t0 = time.time()
        load([]); root = sig()
        states[root] = {'path': [], 'title': page.title()}
        queue = [root]
        while queue and len(states) < a.max_states and time.time() - t0 < 900:
            sid = queue.pop(0); path = states[sid]['path']
            if not load(path): continue
            page.screenshot(path=str(out / 'shots' / f'{sid}.png'))
            for f in page.evaluate(AUDIT_JS): f['state'] = sid; findings.append(f)
            clickables = page.evaluate(CLICKABLE_JS)[: a.max_clicks]
            states[sid]['clickables'] = len(clickables)
            outgoing = 0
            for c in clickables:
                if not load(path): break
                before = sig(); html_before = page.evaluate('document.body.innerHTML.length')
                try:
                    if c['tag'] in ('input', 'textarea') and c['type'] not in ('checkbox', 'radio', 'button', 'submit', 'range'):
                        page.fill(c['sel'], 'Test 123 😀 ' + 'x' * 120, timeout=1500)  # long + emoji input
                    else:
                        page.click(c['sel'], timeout=1500, force=True)
                    page.wait_for_timeout(300)
                except Exception as e:
                    findings.append({'rule': 'unclickable', 'sev': 'P2', 'state': sid, 'text': c['label'], 'detail': str(e)[:120]}); continue
                after = sig(); changed = after != before or page.evaluate('document.body.innerHTML.length') != html_before
                if not changed and c['tag'] not in ('input', 'textarea', 'select', 'label'):
                    findings.append({'rule': 'dead-click', 'sev': 'P1', 'state': sid, 'text': c['label'] or c['sel'][-60:], 'detail': 'tap produced no visible change (no nav, no feedback)'})
                if after != before:
                    outgoing += 1; edges.append([sid, after, c['label']])
                    if after not in states:
                        states[after] = {'path': path + [c['sel']], 'via': c['label']}; queue.append(after)
            states[sid]['outgoing'] = outgoing
        # dead ends: states with no outgoing transitions at all
        for sid, s in states.items():
            if s.get('outgoing') == 0 and sid != root:
                findings.append({'rule': 'dead-end', 'sev': 'P0', 'state': sid, 'text': s.get('via', ''), 'detail': 'screen has no control that leads anywhere (no back/close/next)'})
        # variants: dark mode + font scale per state
        if not a.no_variants:
            for scheme, zoom in (('dark', 1.0), ('light', 1.3), ('light', 2.0)):
                v = br.new_context(viewport={'width': a.width, 'height': a.height}, color_scheme=scheme, has_touch=True, is_mobile=True)
                v.add_init_script(f'window.__VW = {a.width}')
                vp = v.new_page(); vp.on('dialog', lambda d: d.dismiss())
                tag = f'{scheme}@{zoom}'
                for sid, s in list(states.items())[:40]:
                    try:
                        vp.goto(url, wait_until='load'); vp.wait_for_timeout(300)
                        for sel in s['path']: vp.click(sel, timeout=1500, force=True); vp.wait_for_timeout(200)
                        if zoom != 1.0:  # Android font scale: measure all sizes first, then apply (no compounding)
                            vp.evaluate(f"(() => {{ const els=[...document.querySelectorAll('body *')]; const fs=els.map(e=>parseFloat(getComputedStyle(e).fontSize)); els.forEach((e,i)=>e.style.fontSize=(fs[i]*{zoom})+'px'); }})()"); vp.wait_for_timeout(150)
                        for f in vp.evaluate(AUDIT_JS):
                            if f['rule'] in ('contrast', 'horizontal-overflow', 'clipped-text', 'overlap', 'clipped-text-vertical'):
                                f['state'] = sid; f['variant'] = tag; findings.append(f)
                        if scheme == 'dark' and sid == root and vp.evaluate("(() => { const c = getComputedStyle(document.body).backgroundColor; const m = c.match(/\\d+/g); return !m || (+m[0] + +m[1] + +m[2]) > 600 || c === 'rgba(0, 0, 0, 0)'; })()"):
                            findings.append({'rule': 'no-dark-theme', 'sev': 'P2', 'state': sid, 'text': 'app', 'detail': 'prefers-color-scheme: dark has no effect — app stays light (check if a dark theme is promised/expected)'})
                        if sid == root or len(s['path']) <= 1: vp.screenshot(path=str(out / 'shots' / f'{sid}_{tag}.png'))
                    except Exception: pass
                v.close()
        br.close()

    findings += errors
    # dedupe
    uniq, keyed = [], {}
    for f in findings:
        k = (f['rule'], f.get('text', ''), f.get('state', ''))
        if k in keyed:
            v = f.get('variant')
            if v: keyed[k].setdefault('also_in', []).append(v)
            continue
        if f.get('variant'): f['only_in'] = f.pop('variant')
        keyed[k] = f; uniq.append(f)
    order = {'P0': 0, 'P1': 1, 'P2': 2, 'P3': 3}
    uniq.sort(key=lambda f: (order.get(f['sev'], 9), f['rule']))
    (out / 'findings.json').write_text(json.dumps(uniq, indent=1, ensure_ascii=False))
    (out / 'states.json').write_text(json.dumps({'states': states, 'edges': edges}, indent=1, ensure_ascii=False))
    from collections import Counter
    print(f'states explored: {len(states)}  transitions: {len(edges)}  findings: {len(uniq)}')
    for (r, s), n in sorted(Counter((f['rule'], f['sev']) for f in uniq).items(), key=lambda x: order.get(x[0][1], 9)):
        print(f'  {s} {r}: {n}')


if __name__ == '__main__':
    main()
