#!/usr/bin/env python3
"""Aperçu + contrôle d'un XML de diagrammes de classes VP.
Usage : python3 preview_class.py sortie.xml dossier_apercus/
Pour chaque diagramme : un PNG, et la liste des problèmes de mise en page :
 - deux lignes qui se croisent
 - une ligne qui traverse une classe (autre que ses deux extrémités)
 - une étiquette posée sur une classe ou sur une autre étiquette
Sortie code 1 s'il reste des problèmes."""
import sys, os, math, xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

VSYM = {'public': '+', 'private': '-', 'protected': '#', 'package': '~'}
r = ET.parse(sys.argv[1]).getroot()
out = sys.argv[2]; os.makedirs(out, exist_ok=True)
byid = {e.get('Id'): e for e in r.find('Models').iter() if e.get('Id')}
try:
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 10)
    FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 10)
except Exception:
    F = FB = ImageFont.load_default()


def members(m):
    st = [s.get('Name') for s in m.findall('Stereotypes/Stereotype')]
    lits, attrs, ops = [], [], []
    for c in m.findall('ModelChildren/*'):
        if c.tag == 'EnumerationLiteral':
            lits.append((c.get('Name'), False))
        elif c.tag == 'Attribute':
            t = f"{VSYM.get(c.get('Visibility'), '')}{c.get('Name')} : {c.get('Type')}"
            if c.get('InitialValue'):
                t += ' = ' + c.get('InitialValue')
            attrs.append((t, c.get('Scope') == 'classifier'))
        elif c.tag == 'Operation':
            ps = ', '.join(f"{p.get('Name')} : {p.get('Type')}" for p in c.findall('ModelChildren/Parameter'))
            rt = c.get('ReturnType') or (c.find('ReturnType/*').get('Name') if c.find('ReturnType/*') is not None else None)
            ops.append((f"{VSYM.get(c.get('Visibility'), '')}{c.get('Name')}({ps})" + (f" : {rt}" if rt else ''), c.get('Scope') == 'classifier'))
    return st, lits, attrs, ops


def seg_cross(p1, p2, q1, q2):
    """intersection stricte de deux segments orthogonaux/quelconques (hors extrémités partagées)"""
    def o(a, b, c):
        v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        return 0 if abs(v) < 1e-6 else (1 if v > 0 else -1)
    if {p1, p2} & {q1, q2}:
        return False
    a, b, c, d = o(p1, p2, q1), o(p1, p2, q2), o(q1, q2, p1), o(q1, q2, p2)
    if a != b and c != d and 0 not in (a, b, c, d):
        return True
    # recouvrement colinéaire
    if a == b == 0:
        if abs(p1[0] - p2[0]) < .5 and abs(q1[0] - q2[0]) < .5:
            lo, hi = sorted((p1[1], p2[1])); lo2, hi2 = sorted((q1[1], q2[1]))
            return min(hi, hi2) - max(lo, lo2) > 2
        if abs(p1[1] - p2[1]) < .5 and abs(q1[1] - q2[1]) < .5:
            lo, hi = sorted((p1[0], p2[0])); lo2, hi2 = sorted((q1[0], q2[0]))
            return min(hi, hi2) - max(lo, lo2) > 2
    return False


def seg_rect(p, q, rc, m=2):
    x, y, w, h = rc
    x0, y0, x1, y1 = x + m, y + m, x + w - m, y + h - m
    if abs(p[0] - q[0]) < .5:
        lo, hi = sorted((p[1], q[1]))
        return x0 < p[0] < x1 and hi > y0 and lo < y1
    if abs(p[1] - q[1]) < .5:
        lo, hi = sorted((p[0], q[0]))
        return y0 < p[1] < y1 and hi > x0 and lo < x1
    for t in [i / 40 for i in range(41)]:
        X, Y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        if x0 < X < x1 and y0 < Y < y1:
            return True
    return False


def rect_over(a, b, m=1):
    return a[0] + m < b[0] + b[2] and b[0] + m < a[0] + a[2] and a[1] + m < b[1] + b[3] and b[1] + m < a[1] + a[3]


total = 0
for d in r.find('Diagrams'):
    name = d.get('Name')
    W, H = int(float(d.get('Width'))), int(float(d.get('Height')))
    img = Image.new('RGB', (W, H), 'white'); g = ImageDraw.Draw(img)
    rects = {}
    labels = []
    def draw_shape(e):
        x, y, w, h = (float(e.get(k)) for k in ('X', 'Y', 'Width', 'Height'))
        if e.tag == 'Package':
            g.rectangle([x, y + 20, x + w, y + h], outline='black')
            tw_ = g.textlength(e.get('Name'), font=FB) + 12
            g.rectangle([x, y, x + tw_, y + 20], outline='black')
            g.text((x + 6, y + 4), e.get('Name'), fill='black', font=FB)
            for c in e.findall('DiagramElementChildren/*'):
                draw_shape(c)
        elif e.tag == 'Class':
            m = byid[e.get('Model')]
            rects[e.get('Id')] = (x, y, w, h, e.get('Name'))
            fill = tuple(int(v) for v in e.find('FillColor').get('Color')[4:-1].split(','))
            g.rectangle([x, y, x + w, y + h], outline='black', fill=fill)
            st, lits, attrs, ops = members(m)
            cy = y + 2
            if st:
                t = '«' + ', '.join(st) + '»'
                g.text((x + w / 2, cy + 7), t, fill='black', font=F, anchor='mm'); cy += 16
            fnt = FB
            g.text((x + w / 2, cy + 7), e.get('Name'), fill='black', font=fnt, anchor='mm'); cy += 16
            for lst in (lits, attrs, ops):
                if lst:
                    g.line([x, cy, x + w, cy], fill='black'); cy += 2
                    for t, under in lst:
                        g.text((x + 3, cy + 1), t, fill='black', font=F)
                        if under:
                            g.line([x + 3, cy + 13, x + 3 + g.textlength(t, font=F), cy + 13], fill='black')
                        cy += 16
                    cy += 2
            if cy > y + h + 2:
                print(f'  [{name}] classe trop petite : {e.get("Name")} ({cy - y:.0f} > {h:.0f})')
    for s in d.find('Shapes'):
        draw_shape(s)
    segs = []
    for c in d.find('Connectors'):
        pts = [(float(p.get('X')), float(p.get('Y'))) for p in c.find('Points')]
        m = byid[c.get('Model')]
        dashed = c.tag in ('Realization', 'Dependency')
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            if dashed:
                L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / 6))
                for k in range(0, n, 2):
                    g.line([x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, x0 + (x1 - x0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n], fill='black')
            else:
                g.line([x0, y0, x1, y1], fill='black')
        def head(p, q, kind):
            a = math.atan2(p[1] - q[1], p[0] - q[0])
            if kind == 'tri':
                pts_ = [p, (p[0] - 12 * math.cos(a - .45), p[1] - 12 * math.sin(a - .45)), (p[0] - 12 * math.cos(a + .45), p[1] - 12 * math.sin(a + .45))]
                g.polygon(pts_, outline='black', fill='white')
            elif kind == 'open':
                for s in (-.45, .45):
                    g.line([p, (p[0] - 10 * math.cos(a + s), p[1] - 10 * math.sin(a + s))], fill='black')
            else:
                b = (p[0] - 9 * math.cos(a - .5), p[1] - 9 * math.sin(a - .5)); c_ = (p[0] - 9 * math.cos(a + .5), p[1] - 9 * math.sin(a + .5))
                e_ = (p[0] - 16 * math.cos(a), p[1] - 16 * math.sin(a))
                g.polygon([p, b, e_, c_], outline='black', fill='black' if kind == 'dfull' else 'white')
        if c.tag in ('Generalization', 'Realization'):
            head(pts[0], pts[1], 'tri')
        elif c.tag == 'Dependency':
            head(pts[-1], pts[-2], 'open')
        else:
            fe, te = m.find('FromEnd/AssociationEnd'), m.find('ToEnd/AssociationEnd')
            if fe.get('AggregationKind') == 'Composited':
                head(pts[0], pts[1], 'dfull')
            elif fe.get('AggregationKind') == 'Shared':
                head(pts[0], pts[1], 'dhollow')
            if fe.get('Navigable') == 'Unspecified' and te.get('Navigable') == 'Navigable':
                head(pts[-1], pts[-2], 'open')
        # étiquettes
        cap = c.find('Caption')
        txt = None
        if c.tag == 'Dependency':
            st = m.findall('Stereotypes/Stereotype')
            if st:
                txt = '«' + st[0].get('Name') + '»'
        elif c.tag == 'Association' and m.get('Name'):
            txt = m.get('Name') + ' ▸'
        if txt:
            lx, ly = float(cap.get('X')), float(cap.get('Y'))
            g.text((lx, ly + 2), txt, fill='black', font=F)
            labels.append(((lx, ly, g.textlength(txt, font=F), 13), txt, c.get('Id')))
        if c.tag == 'Association':
            for role, endtag in (('RoleA', 'FromEnd'), ('RoleB', 'ToEnd')):
                ae = m.find(endtag + '/AssociationEnd')
                for cp, t in ((c.find(role + '/NameCaption'), '-' + (ae.get('Name') or '')),
                              (c.find(role + '/MultiplicityCaption'), ae.get('Multiplicity'))):
                    if cp is not None:
                        lx, ly = float(cp.get('X')), float(cp.get('Y'))
                        g.text((lx, ly + 2), t, fill='black', font=F)
                        labels.append(((lx, ly, g.textlength(t, font=F), 13), t, c.get('Id')))
        segs.append((c.get('Id'), c.get('From'), c.get('To'), pts, c.tag))
    # ---- contrôles
    pb = []
    for i, (id1, f1, t1, p1, k1) in enumerate(segs):
        for (id2, f2, t2, p2, k2) in segs[i + 1:]:
            hit = False
            for a in range(len(p1) - 1):
                for b in range(len(p2) - 1):
                    if seg_cross(p1[a], p1[a + 1], p2[b], p2[b + 1]):
                        hit = True
            if hit:
                pb.append(f'croisement : {k1} {rects[f1][4]}→{rects[t1][4]}  ×  {k2} {rects[f2][4]}→{rects[t2][4]}')
        for cid, rc in rects.items():
            if cid in (f1, t1):
                continue
            if any(seg_rect(p1[a], p1[a + 1], rc[:4]) for a in range(len(p1) - 1)):
                pb.append(f'traverse la classe {rc[4]} : {k1} {rects[f1][4]}→{rects[t1][4]}')
    for i, (lr, t, cid) in enumerate(labels):
        for cid2, rc in rects.items():
            if rect_over(lr, rc[:4]):
                pb.append(f'étiquette « {t} » sur la classe {rc[4]}')
        for (lr2, t2, c2) in labels[i + 1:]:
            if rect_over(lr, lr2):
                pb.append(f'étiquettes superposées « {t} » / « {t2} »')
        for (sid, f1, t1, p1, k1) in segs:
            if sid == cid:
                continue
            if any(seg_rect(p1[a], p1[a + 1], lr, m=0) for a in range(len(p1) - 1)):
                pb.append(f'étiquette « {t} » coupée par {k1} {rects[f1][4]}→{rects[t1][4]}')
    # recadrage
    bbox = img.getbbox() or (0, 0, W, H)
    img = img.crop((max(0, bbox[0] - 20), max(0, bbox[1] - 20), min(W, bbox[2] + 20), min(H, bbox[3] + 20)))
    fn = os.path.join(out, ''.join(ch if ch.isalnum() else '_' for ch in name)[:60] + '.png')
    img.save(fn)
    print(f'{name} : {len(pb)} problème(s) -> {fn}')
    for p in pb:
        print('   - ' + p)
    total += len(pb)
sys.exit(1 if total else 0)
