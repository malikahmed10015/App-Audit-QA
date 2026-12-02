#!/usr/bin/env python3
"""On-device UI check from a UI Automator dump (works for Views AND Compose).

Flags per screen: touch targets < 48dp, icon-only clickables with no label,
clickables overlapping each other, content under the status/nav bar (inset bugs),
text cut at the screen edge, and screen has no clickable to leave it (possible dead end).

Usage (on each screen, after navigating there):
  adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml out/<screen>.xml
  python3 ui_dump_check.py out/*.xml --density $(adb shell wm density | grep -oE '[0-9]+' | tail -1)
"""
import argparse, json, re, sys
import xml.etree.ElementTree as ET

def box(b):
    x1, y1, x2, y2 = map(int, re.findall(r'\d+', b)); return x1, y1, x2, y2

def lab(n):  # Compose merges child semantics: fall back to descendants
    return n.get('text') or n.get('content-desc') or next((c.get('text') or c.get('content-desc') for c in n.iter('node') if (c.get('text') or c.get('content-desc'))), '')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('dumps', nargs='+'); ap.add_argument('--density', type=int, default=420)
    ap.add_argument('--status-bar-dp', type=int, default=24); ap.add_argument('--nav-bar-dp', type=int, default=24)
    a = ap.parse_args(); s = a.density / 160; F = []
    for path in a.dumps:
        root = ET.parse(path).getroot(); nodes = list(root.iter('node'))
        if not nodes: continue
        W, H = box(nodes[0].get('bounds'))[2:]
        clicks = [n for n in nodes if n.get('clickable') == 'true' or n.get('long-clickable') == 'true' or n.get('checkable') == 'true']
        for n in clicks:
            x1, y1, x2, y2 = box(n.get('bounds')); w, h = (x2 - x1) / s, (y2 - y1) / s
            if w <= 0 or h <= 0: continue
            label = lab(n)
            name = label or n.get('resource-id') or n.get('class')
            if w < 48 or h < 48: F.append(dict(screen=path, rule='touch-target', sev='P1' if min(w, h) < 40 else 'P2', el=name, detail=f'{w:.0f}x{h:.0f}dp < 48dp'))
            if not label: F.append(dict(screen=path, rule='no-label', sev='P2', el=n.get('resource-id') or n.get('class'), detail='clickable with no text/contentDescription (TalkBack reads nothing)'))
            if y1 < a.status_bar_dp * s and y2 > 0 and h < 200: F.append(dict(screen=path, rule='under-status-bar', sev='P1', el=name, detail=f'top {y1/s:.0f}dp < status bar {a.status_bar_dp}dp (edge-to-edge insets)'))
            if y2 > H - a.nav_bar_dp * s and h < 200: F.append(dict(screen=path, rule='under-nav-bar', sev='P1', el=name, detail=f'bottom {y2/s:.0f}dp inside nav bar area'))
        for i, p in enumerate(clicks):
            for q in clicks[i + 1:]:
                a1, b1, c1, d1 = box(p.get('bounds')); a2, b2, c2, d2 = box(q.get('bounds'))
                inside = (a1 <= a2 and b1 <= b2 and c1 >= c2 and d1 >= d2) or (a2 <= a1 and b2 <= b1 and c2 >= c1 and d2 >= d1)
                ox, oy = min(c1, c2) - max(a1, a2), min(d1, d2) - max(b1, b2)
                if ox > 4 * s and oy > 4 * s and not inside:
                    F.append(dict(screen=path, rule='overlapping-targets', sev='P1', el=f'{lab(p)} / {lab(q)}', detail=f'{ox/s:.0f}x{oy/s:.0f}dp overlap'))
        for n in nodes:
            if n.get('text'):
                x1, y1, x2, y2 = box(n.get('bounds'))
                if x2 >= W - 1 or x1 <= 0 and x2 - x1 < W: F.append(dict(screen=path, rule='text-at-edge', sev='P2', el=n.get('text')[:40], detail='text touches screen edge (clipped or missing padding)'))
        if not clicks: F.append(dict(screen=path, rule='no-exit', sev='P1', el='screen', detail='no clickable element — only system back can leave (check dead end)'))
    order = {'P0': 0, 'P1': 1, 'P2': 2}; F.sort(key=lambda f: order[f['sev']])
    print(json.dumps(F, indent=1, ensure_ascii=False)); print(f'{len(F)} findings', file=sys.stderr)

if __name__ == '__main__':
    main()
