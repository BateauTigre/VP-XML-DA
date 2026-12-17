#!/usr/bin/env python3
"""Aperçu + contrôle d'un XML de cas d'utilisation VP.
Usage : python3 preview_usecase.py sortie.xml dossier_apercus/
Signale : lignes qui se croisent, ligne qui traverse un cas / un acteur / un nom d'acteur,
étiquette posée sur une forme ou une ligne. Code de sortie 1 s'il reste un problème."""
import sys, os, math, xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

r = ET.parse(sys.argv[1]).getroot(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
byid = {e.get('Id'): e for e in r.find('Models').iter() if e.get('Id')}
try:
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 10)
    FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 11)
except Exception:
    F = FB = ImageFont.load_default()


def geo(e):
    return tuple(float(e.get(k)) for k in ('X', 'Y', 'Width', 'Height'))


def seg_cross(p1, p2, q1, q2):
    def o(a, b, c):
        v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        return 0 if abs(v) < 1e-6 else (1 if v > 0 else -1)
    if {p1, p2} & {q1, q2}:
        return False
    a, b, c, d = o(p1, p2, q1), o(p1, p2, q2), o(q1, q2, p1), o(q1, q2, p2)
    if a != b and c != d and 0 not in (a, b, c, d):
        return True
    if a == b == 0 and c == d == 0:
        for k in (0, 1):
            if abs(p1[1 - k] - p2[1 - k]) < .5 and abs(q1[1 - k] - q2[1 - k]) < .5 and abs(p1[1 - k] - q1[1 - k]) < .5:
                lo, hi = sorted((p1[k], p2[k])); lo2, hi2 = sorted((q1[k], q2[k]))
                if min(hi, hi2) - max(lo, lo2) > 2:
                    return True
    return False


def inside(sh, X, Y, m=2):
    x, y, w, h, kind = sh
    if kind == 'uc':
        a, b = w / 2 - m, h / 2 - m
        return ((X - x - w / 2) / a) ** 2 + ((Y - y - h / 2) / b) ** 2 < 1
    return x + m < X < x + w - m and y + m < Y < y + h - m


def seg_hits(p, q, sh):
    n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 3))
    return any(inside(sh, p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(1, n))


total = 0
for d in r.find('Diagrams'):
    W, H = int(float(d.get('Width'))), int(float(d.get('Height')))
    img = Image.new('RGB', (max(W, 1900), max(H, 1000)), 'white'); g = ImageDraw.Draw(img)
    shapes, labels = {}, []
    for s in d.find('Shapes'):
        if s.tag == 'System':
            x, y, w, h = geo(s)
            g.rectangle([x, y, x + w, y + h], outline='black')
            g.text((x + w / 2, y + 10), s.get('Name'), fill='black', font=FB, anchor='mm')
            labels.append(((x + w / 2 - g.textlength(s.get('Name'), font=FB) / 2, y + 3, g.textlength(s.get('Name'), font=FB), 14), 'titre système', None))
            for u in s.findall('DiagramElementChildren/UseCase'):
                ux, uy, uw, uh = geo(u)
                fill = tuple(int(v) for v in u.find('FillColor').get('Color')[4:-1].split(','))
                g.ellipse([ux, uy, ux + uw, uy + uh], outline='black', fill=fill)
                g.text((ux + uw / 2, uy + uh / 2), u.get('Name'), fill='black', font=F, anchor='mm')
                if g.textlength(u.get('Name'), font=F) > uw - 16:
                    print('  cas trop étroit :', u.get('Name'))
                shapes[u.get('Id')] = (ux, uy, uw, uh, 'uc')
        elif s.tag == 'Actor':
            x, y, w, h = geo(s); cx = x + w / 2
            g.ellipse([cx - 7, y, cx + 7, y + 14], outline='black')
            g.line([cx, y + 14, cx, y + 38], fill='black'); g.line([x, y + 22, x + w, y + 22], fill='black')
            g.line([cx, y + 38, x, y + h], fill='black'); g.line([cx, y + 38, x + w, y + h], fill='black')
            m = byid[s.get('Model')]
            st = [t.get('Name') for t in m.findall('Stereotypes/Stereotype')]
            c = s.find('Caption'); cx_, cy_, cw_, ch_ = geo(c)
            yy = cy_ + 2
            if st:
                g.text((cx, yy + 6), '«' + ', '.join(st) + '»', fill='black', font=F, anchor='mm'); yy += 16
            g.text((cx, yy + 6), s.get('Name'), fill='black', font=F, anchor='mm')
            shapes[s.get('Id')] = (x, y, w, h, 'actor')
            shapes[s.get('Id') + '#cap'] = (cx_, cy_, cw_, ch_, 'cap')
    segs = []
    for c in d.find('Connectors'):
        pts = [(float(p.get('X')), float(p.get('Y'))) for p in c.find('Points')]
        m = byid[c.get('Model')]
        dashed = c.tag in ('Include', 'Extend')
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            if dashed:
                L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / 6))
                for k in range(0, n, 2):
                    g.line([x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, x0 + (x1 - x0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n], fill='black')
            else:
                g.line([x0, y0, x1, y1], fill='black')
        def head(p, q, tri):
            a = math.atan2(p[1] - q[1], p[0] - q[0])
            pp = [p, (p[0] - 12 * math.cos(a - .45), p[1] - 12 * math.sin(a - .45)), (p[0] - 12 * math.cos(a + .45), p[1] - 12 * math.sin(a + .45))]
            if tri:
                g.polygon(pp, outline='black', fill='white')
            else:
                g.line([pp[1], p, pp[2]], fill='black')
        if c.tag == 'Generalization':
            head(pts[0], pts[1], True)
        elif dashed:
            head(pts[-1], pts[-2], False)
        elif m.find('FromEnd/AssociationEnd').get('Navigable') == 'Unspecified':
            head(pts[-1], pts[-2], False)
        if dashed:
            cp = c.find('Caption'); lx, ly = float(cp.get('X')), float(cp.get('Y'))
            t = '«include»' if c.tag == 'Include' else '«extend»'
            g.text((lx, ly + 2), t, fill='black', font=F)
            labels.append(((lx, ly, g.textlength(t, font=F), 13), t, c.get('Id')))
        segs.append((c.get('Id'), c.get('From'), c.get('To'), pts, c.tag))
    name = lambda i: byid[[s for s in d.iter() if s.get('Id') == i][0].get('Model')].get('Name')
    pb = []
    for i, (id1, f1, t1, p1, k1) in enumerate(segs):
        for (id2, f2, t2, p2, k2) in segs[i + 1:]:
            if any(seg_cross(p1[a], p1[a + 1], p2[b], p2[b + 1]) for a in range(len(p1) - 1) for b in range(len(p2) - 1)):
                pb.append(f'croisement : {name(f1)}→{name(t1)}  ×  {name(f2)}→{name(t2)}')
        for sid, shp in shapes.items():
            base = sid.split('#')[0]
            if base in (f1, t1) and not sid.endswith('#cap'):
                continue
            if any(seg_hits(p1[a], p1[a + 1], shp) for a in range(len(p1) - 1)):
                pb.append(f'{name(f1)}→{name(t1)} traverse {"le nom de " if sid.endswith("#cap") else ""}{name(base)}')
    for i, (lr, t, cid) in enumerate(labels):
        for sid, shp in shapes.items():
            x, y, w, h, _ = shp
            if lr[0] < x + w and x < lr[0] + lr[2] and lr[1] < y + h and y < lr[1] + lr[3]:
                pb.append(f'étiquette {t} sur {name(sid.split("#")[0])}')
        for (sid, f1, t1, p1, k1) in segs:
            if sid == cid:
                continue
            box = (lr[0], lr[1], lr[2], lr[3], 'box')
            if any(seg_hits(p1[a], p1[a + 1], box) for a in range(len(p1) - 1)):
                pb.append(f'étiquette {t} coupée par {name(f1)}→{name(t1)}')
    bbox = img.getbbox()
    img = img.crop((max(0, bbox[0] - 20), max(0, bbox[1] - 20), bbox[2] + 20, bbox[3] + 20))
    fn = os.path.join(out, ''.join(ch if ch.isalnum() else '_' for ch in d.get('Name'))[:60] + '.png')
    img.save(fn)
    print(f'{d.get("Name")} : {len(pb)} problème(s) -> {fn}')
    for p in pb:
        print('   - ' + p)
    total += len(pb)
sys.exit(1 if total else 0)
