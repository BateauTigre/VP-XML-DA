#!/usr/bin/env python3
"""Génère un diagramme d'activité Visual Paradigm (XML « Simple », importable via
Project > Import > XML...) à partir d'un spec JSON.

Usage :
  python3 gen_activity.py spec.json template.xml sortie.xml [--seed N]

Le template est un export XML « Simple » fait par VP (Project > Export > XML,
structure Simple) d'un petit diagramme d'activité avec couloirs. On y recopie
tout (options du projet, types...) et on remplace seulement le couloir, les
flèches et le diagramme. Chaque type d'élément utilisé dans le spec doit
exister au moins une fois dans le template (sinon : refaire un export d'exemple
qui le contient).
"""
import sys, copy, json, math, random, string, datetime
import xml.etree.ElementTree as ET

TYPE_TAG = {
    'initial': 'InitialNode', 'action': 'ActivityAction', 'decision': 'DecisionNode',
    'merge': 'MergeNode', 'final': 'ActivityFinalNode', 'flowfinal': 'FlowFinalNode',
    'fork': 'ForkNode', 'join': 'JoinNode',
}
SIZE = {  # (w, h) par défaut hors actions
    'initial': (20, 20), 'final': (22, 22), 'flowfinal': (22, 22),
    'decision': (30, 30), 'merge': (30, 30), 'fork': (120, 6), 'join': (120, 6),
}
ROW_GAP, HDR, TOP, LEFT, GUTTER0, GUTTER_STEP = 32, 28, 40, 40, 18, 12
ALPH = string.ascii_letters + string.digits + '._'
# Règle de style d'Arthur : jamais de couleur. Actions en gris clair, tout le
# reste en noir et blanc (les noeuds début/fin restent noirs).
ACTION_FILL = 'rgb(241, 241, 241)'
WHITE, BLACK = 'rgb(255, 255, 255)', 'rgb(0, 0, 0)'


def _is_gray(c):
    import re
    v = [int(float(x)) for x in re.findall(r'[\d.]+', c)[:3]]
    return len(v) == 3 and v[0] == v[1] == v[2]


def monochrome(diag):
    """Force le noir et blanc sur tout le diagramme (seul gris autorisé : les actions)."""
    for e in diag.iter():
        bg = e.get('Background')
        if bg and not _is_gray(bg):
            e.set('Background', ACTION_FILL if e.tag == 'ActivityAction' else WHITE)
        f = e.find('FillColor')
        if f is not None and f.get('Color'):
            c = f.get('Color')
            if e.tag == 'ActivityAction':
                f.set('Color', ACTION_FILL)
            elif c.startswith('rgba') and f.get('Transparency') == '100':
                pass  # fond transparent (couloirs)
            elif not _is_gray(c):
                f.set('Color', WHITE)
            elif c not in (WHITE, BLACK) and e.tag not in ('InitialNode', 'ActivityFinalNode', 'FlowFinalNode',
                                                            'ForkNode', 'JoinNode'):
                f.set('Color', WHITE)
        for tag in ('ElementFont', 'Line'):
            x = e.find(tag)
            if x is not None and x.get('Color') and not _is_gray(x.get('Color')):
                x.set('Color', BLACK)


def die(msg):
    sys.exit('ERREUR : ' + msg)


def text_w(s):
    return len(s) * 6.6 + 26


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 3:
        die(__doc__)
    seed = 0
    if '--seed' in sys.argv:
        seed = int(sys.argv[sys.argv.index('--seed') + 1])
    spec = json.load(open(args[0], encoding='utf-8'))
    tree = ET.parse(args[1]); root = tree.getroot()
    if root.get('Xml_structure') != 'simple':
        die("le template doit être un export XML en structure « Simple »")
    rnd = random.Random(seed or hash(json.dumps(spec, sort_keys=True)))
    nid = lambda: ''.join(rnd.choice(ALPH) for _ in range(16))
    now = datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S.000')

    models = root.find('Models'); diagrams = root.find('Diagrams')
    tpl_lane = models.find('ActivitySwimlane2')
    tpl_rel = models.find('ModelRelationshipContainer')
    tpl_diag = diagrams.find('ActivityDiagram') if diagrams is not None else None
    if tpl_lane is None or tpl_rel is None or tpl_diag is None:
        die("le template doit contenir un diagramme d'activité avec un Vertical Swimlane et au moins une flèche")

    # ----- gabarits modèle / vue par balise -----
    MT, VT = {}, {}
    for e in tpl_lane.find('ModelChildren'):
        MT.setdefault(e.tag, e)
    vlane = tpl_diag.find('Shapes/ActivitySwimlane2')
    vheader = vlane.find('DiagramElementChildren/ActivityPartitionHeader')
    vcomp = vlane.find('DiagramElementChildren/ActivitySwimlane2Compartment')
    for c in vlane.find('DiagramElementChildren').findall('ActivitySwimlane2Compartment'):
        for e in c.find('DiagramElementChildren'):
            VT.setdefault(e.tag, e)
    tpl_cf_model = tpl_rel.find('.//ControlFlow[@From]')
    tpl_cf_view = tpl_diag.find('Connectors/ControlFlow')
    inner_t = tpl_rel.find('ModelChildren/ModelRelationshipContainer')

    # ----- noeuds -----
    lanes = spec['lanes']
    lane_idx = {n: i for i, n in enumerate(lanes)}
    nodes, order = {}, []
    for n in spec['nodes']:
        t = n['type']
        if t not in TYPE_TAG:
            die(f"type inconnu « {t} » (types : {', '.join(TYPE_TAG)})")
        tag = TYPE_TAG[t]
        if tag not in MT or tag not in VT:
            die(f"le template ne contient aucun {tag} : refais un export d'exemple qui en contient un")
        if n['lane'] not in lane_idx:
            die(f"couloir inconnu « {n['lane']} » pour {n['id']}")
        name = n.get('name', '')
        if t == 'action':
            w = n.get('w') or int(min(max(90, text_w(name)), 250))
            lines = max(1, math.ceil(text_w(name) / max(w - 10, 1)))
            h = n.get('h') or 40 + 14 * (lines - 1)
        else:
            w, h = SIZE[t]
            w, h = n.get('w', w), n.get('h', h)
        nodes[n['id']] = dict(t=t, tag=tag, lane=lane_idx[n['lane']], name=name, row=n['row'],
                              slot=n.get('slot', 0), w=w, h=h, mid=nid(), vid=nid(), out=[], inn=[])
        order.append(n['id'])

    # ----- largeur des couloirs -----
    LX = [LEFT]
    gutters_needed = sum(1 for f in spec['flows'] if f.get('route') == 'gutter') + 2
    for i, _ in enumerate(lanes):
        ns = [n for n in nodes.values() if n['lane'] == i]
        maxw = max([n['w'] for n in ns] + [100])
        slotted = any(n['slot'] for n in ns)
        width = (2 * maxw + 90) if slotted else (maxw + 140)
        if i == 0:
            width += GUTTER0 + GUTTER_STEP * gutters_needed
        width = max(width, spec.get('min_lane_width', 260))
        LX.append(LX[-1] + int(width))
    for i, n in enumerate(spec.get('lane_widths', [])):
        if n:
            LX[i + 1] = LX[i] + n  # forçage manuel (approx)
    for i in range(1, len(LX)):
        LX[i] = max(LX[i], LX[i - 1] + 120)

    def lane_center(i):
        if i == 0:
            g = GUTTER0 + GUTTER_STEP * gutters_needed
            return (LX[0] + g + LX[1]) / 2
        return (LX[i] + LX[i + 1]) / 2

    # ----- y par rangée -----
    rows = sorted({n['row'] for n in nodes.values()})
    rh = {r: max(n['h'] for n in nodes.values() if n['row'] == r) for r in rows}
    ry, y = {}, TOP + HDR + 30
    for r in rows:
        ry[r] = y + rh[r] / 2
        y += rh[r] + ROW_GAP
    bottom = y + 10
    for k, n in nodes.items():
        i = n['lane']
        quarter = (LX[i + 1] - LX[i]) / 4
        n['cx'] = lane_center(i) + n['slot'] * quarter + n.get('dx', 0)
        n['cy'] = ry[n['row']]

    L = lambda k: nodes[k]['cx'] - nodes[k]['w'] / 2
    R = lambda k: nodes[k]['cx'] + nodes[k]['w'] / 2
    T = lambda k: nodes[k]['cy'] - nodes[k]['h'] / 2
    B = lambda k: nodes[k]['cy'] + nodes[k]['h'] / 2
    X = lambda k: nodes[k]['cx']
    Y = lambda k: nodes[k]['cy']

    # ----- routage -----

    def blocked(a, b):
        """un autre noeud est-il sur la verticale entre a et b ?"""
        lo, hi = sorted((Y(a), Y(b)))
        for k, n in nodes.items():
            if k in (a, b):
                continue
            if lo < n['cy'] < hi and abs(n['cx'] - X(a)) < n['w'] / 2 + 4:
                return True
        return False

    flows = []
    for f in spec['flows']:
        a, b, g = f['from'], f['to'], f.get('guard', '')
        for k in (a, b):
            if k not in nodes:
                die(f"flèche vers un noeud inconnu : {k}")
        na, nb = nodes[a], nodes[b]
        route = f.get('route', 'auto')
        lab = None
        same_x = abs(X(a) - X(b)) < 2
        if route == 'gutter' or Y(b) <= Y(a) or (same_x and blocked(a, b)):
            gx = None  # attribué après coup : les plus longs à l'extérieur
            sx = L(a)
            tx = L(b)
            pts = [(sx, Y(a)), (gx, Y(a)), (gx, Y(b)), (tx, Y(b))]
            if g:
                lab = (sx - len(g) * 7 - 22, Y(a) - 18)
        elif na['t'] in ('decision', 'fork') and not same_x and Y(b) > Y(a):
            left = X(b) < X(a)
            sx = L(a) if left else R(a)
            sy = Y(a) if na['t'] == 'decision' else B(a)
            if na['t'] == 'fork':
                sx = X(b) if L(a) <= X(b) <= R(a) else sx
            pts = [(sx, sy), (X(b), sy), (X(b), T(b))]
            if pts[0] == pts[1]:
                pts = pts[1:]
            if g:
                lab = ((sx - len(g) * 7 - 22) if left else sx + 6, sy + 3)
        elif same_x:
            pts = [(X(a), B(a)), (X(b), T(b))]
            if g:
                lab = (X(a) + 6, B(a) + 2)
        elif nb['t'] in ('decision', 'merge') and nb['lane'] != na['lane'] and not nb['inn']:
            yy = T(b) - 18
            pts = [(X(a), B(a)), (X(a), yy), (X(b), yy), (X(b), T(b))]
            if g:
                lab = (X(a) + 6, B(a) + 2)
        else:
            side = L(b) if X(b) > X(a) else R(b)
            pts = [(X(a), B(a)), (X(a), Y(b)), (side, Y(b))]
            if g:
                lab = (X(a) + 6, B(a) + 2)
        fl = dict(a=a, b=b, g=g, pts=pts, lab=lab, mid=nid(), vid=nid())
        flows.append(fl); na['out'].append(fl); nb['inn'].append(fl)

    # couloirs de contournement : plus la flèche est longue, plus elle passe à l'extérieur
    gut = [f for f in flows if f['pts'][1][0] is None]
    by_lane = {}
    for f in gut:
        by_lane.setdefault(nodes[f['a']]['lane'], []).append(f)
    for li, fs in by_lane.items():
        fs.sort(key=lambda f: -abs(f['pts'][2][1] - f['pts'][1][1]))
        for k, f in enumerate(fs):
            gx = LX[li] + GUTTER0 + GUTTER_STEP * k
            f['pts'][1] = (gx, f['pts'][1][1]); f['pts'][2] = (gx, f['pts'][2][1])

    # ----- côté modèle -----
    def stamp(e, mid, name=None):
        e.set('Id', mid)
        if name is not None:
            e.set('Name', name)
        e.set('PmCreateDateTime', now); e.set('PmLastModified', now)

    lane_mid, lane_vid = nid(), nid()
    parts = [dict(name=n, mid=nid(), hid=nid(), cid=nid()) for n in lanes]
    lane = ET.Element('ActivitySwimlane2', dict(tpl_lane.attrib)); stamp(lane, lane_mid, 'Swimlane')
    vp = ET.SubElement(lane, 'VerticalPartitions')
    for p in parts:
        ET.SubElement(vp, 'ActivityPartition', {'Idref': p['mid'], 'Name': p['name']})
    mch = ET.SubElement(lane, 'ModelChildren')
    for i, p in enumerate(parts):
        pe = ET.SubElement(mch, 'ActivityPartition', dict(MT['ActivityPartition'].attrib)); stamp(pe, p['mid'], p['name'])
        ce = ET.SubElement(pe, 'ContainedElements')
        for k in order:
            n = nodes[k]
            if n['lane'] == i:
                ET.SubElement(ce, n['tag'], {'Idref': n['mid'], 'Name': n['name']})
        mv = ET.SubElement(pe, 'MasterView'); ET.SubElement(mv, 'ActivityPartitionHeader', {'Idref': p['hid'], 'Name': p['name']})
    for k in order:
        n = nodes[k]
        e = ET.SubElement(mch, n['tag'], dict(MT[n['tag']].attrib)); stamp(e, n['mid'], n['name'])
        if n['out']:
            fr = ET.SubElement(e, 'FromSimpleRelationships')
            for f in n['out']:
                ET.SubElement(fr, 'ControlFlow', {'Idref': f['mid'], 'Name': ''})
        if n['inn']:
            to = ET.SubElement(e, 'ToSimpleRelationships')
            for f in n['inn']:
                ET.SubElement(to, 'ControlFlow', {'Idref': f['mid'], 'Name': ''})
        mv = ET.SubElement(e, 'MasterView'); ET.SubElement(mv, n['tag'], {'Idref': n['vid'], 'Name': n['name']})
    mv = ET.SubElement(lane, 'MasterView'); ET.SubElement(mv, 'ActivitySwimlane2', {'Idref': lane_vid, 'Name': 'Swimlane'})

    rel = ET.Element('ModelRelationshipContainer', dict(tpl_rel.attrib)); stamp(rel, nid(), 'relationships')
    inner = ET.SubElement(ET.SubElement(rel, 'ModelChildren'), 'ModelRelationshipContainer', dict(inner_t.attrib))
    stamp(inner, nid(), 'ControlFlow')
    ich = ET.SubElement(inner, 'ModelChildren')
    for f in flows:
        at = dict(tpl_cf_model.attrib); at.pop('Name', None)
        e = ET.SubElement(ich, 'ControlFlow', at); stamp(e, f['mid'])
        e.set('From', nodes[f['a']]['mid']); e.set('To', nodes[f['b']]['mid']); e.set('Guard', f['g'])
        ET.SubElement(ET.SubElement(e, 'MasterView'), 'ControlFlow', {'Idref': f['vid']})

    for old, new in ((tpl_lane, lane), (tpl_rel, rel)):
        i = list(models).index(old); models.remove(old); models.insert(i, new)

    # ----- côté vue -----
    z = [0]
    def Z():
        z[0] += 2
        return str(z[0])

    def cap(e, **kw):
        c = e.find('Caption')
        for k, v in kw.items():
            c.set(k, str(int(v)))

    def clear(e):
        for c in list(e):
            e.remove(c)
        return e

    diag = copy.deepcopy(tpl_diag)
    stamp(diag, nid(), spec['name'])
    diag.set('Width', str(int(max(1893, LX[-1] + 80)))); diag.set('Height', str(int(bottom + 80)))
    shapes = clear(diag.find('Shapes')); conns = clear(diag.find('Connectors'))
    H = bottom - TOP
    vl = copy.deepcopy(vlane)
    for k, v in (('Id', lane_vid), ('Model', lane_mid), ('MetaModelElement', lane_mid), ('X', LX[0]), ('Y', TOP),
                 ('Width', LX[-1] - LX[0]), ('Height', H)):
        vl.set(k, str(int(v)) if isinstance(v, (int, float)) else v)
    cap(vl, X=LX[0] + 8, Y=TOP + 100, Width=LX[-1] - LX[0], Height=H - 100)
    for tag in ('VerticalPartitionIds', 'CompartmentIds'):
        s = clear(vl.find(tag))
        for p in parts:
            ET.SubElement(s, 'Value', {'Value': p['hid'] if tag[0] == 'V' else p['cid']})
    dch = clear(vl.find('DiagramElementChildren'))
    for i, p in enumerate(parts):
        x, w = LX[i], LX[i + 1] - LX[i]
        h = copy.deepcopy(vheader)
        for k, v in (('Id', p['hid']), ('Model', p['mid']), ('MetaModelElement', p['mid']), ('Name', p['name'])):
            h.set(k, v)
        for k, v in (('X', x), ('Y', TOP), ('Width', w), ('Height', HDR)):
            h.set(k, str(int(v)))
        cap(h, Width=w, Height=HDR); dch.append(h)
        c = copy.deepcopy(vcomp); c.set('Id', p['cid']); c.set('VerticalPartitionId', p['hid'])
        for k, v in (('X', x), ('Y', TOP + HDR), ('Width', w), ('Height', H - HDR)):
            c.set(k, str(int(v)))
        cap(c, Width=w, Height=H - HDR)
        ch = clear(c.find('DiagramElementChildren'))
        for k in order:
            n = nodes[k]
            if n['lane'] != i:
                continue
            e = copy.deepcopy(VT[n['tag']])
            for kk, v in (('Id', n['vid']), ('Model', n['mid']), ('MetaModelElement', n['mid']), ('Name', n['name'])):
                e.set(kk, v)
            x0, y0 = n['cx'] - n['w'] / 2, n['cy'] - n['h'] / 2
            for kk, v in (('X', x0), ('Y', y0), ('Width', n['w']), ('Height', n['h'])):
                e.set(kk, str(int(v)))
            if n['t'] == 'action':
                cap(e, X=0, Y=0, Width=n['w'], Height=n['h'])
            elif n['t'] in ('decision',) and n['name']:
                cap(e, X=n['cx'] + 14, Y=y0 - 12, Width=text_w(n['name']), Height=16)
            else:
                cap(e, X=n['cx'] - 10, Y=y0 + n['h'], Width=20, Height=0)
            ch.append(e)
        dch.append(c)
    for el in vl.iter():
        if el.get('ZOrder') is not None:
            el.set('ZOrder', Z())
    shapes.append(vl)

    for f in flows:
        e = copy.deepcopy(tpl_cf_view)
        e.attrib.pop('Name', None)
        for k, v in (('Id', f['vid']), ('Model', f['mid']), ('MetaModelElement', f['mid']),
                     ('From', nodes[f['a']]['vid']), ('To', nodes[f['b']]['vid']),
                     ('UseFromShapeCenter', 'false'), ('UseToShapeCenter', 'false')):
            e.set(k, v)
        xs = [p[0] for p in f['pts']]; ys = [p[1] for p in f['pts']]
        for k, v in (('X', min(xs) - 10), ('Y', min(ys) - 10), ('Width', max(xs) - min(xs) + 20),
                     ('Height', max(ys) - min(ys) + 20)):
            e.set(k, str(int(v)))
        e.set('ZOrder', Z())
        if f['g']:
            lx, ly = f['lab']
            cap(e, X=lx, Y=ly, Width=len(f['g']) * 7 + 16, Height=16)
        else:
            cap(e, X=xs[0], Y=ys[0], Width=20, Height=0)
        pts = clear(e.find('Points'))
        for (x, y) in f['pts']:
            ET.SubElement(pts, 'Point', {'X': f'{float(x):.1f}', 'Y': f'{float(y):.1f}'})
        conns.append(e)

    monochrome(diag)
    i = list(diagrams).index(tpl_diag); diagrams.remove(tpl_diag); diagrams.insert(i, diag)
    # ne garder que le diagramme généré
    for d in list(diagrams):
        if d is not diag:
            diagrams.remove(d)
    ET.indent(tree, '\t')
    tree.write(args[2], encoding='UTF-8', xml_declaration=True)
    print(f"OK : {len(nodes)} éléments, {len(flows)} flèches, {len(lanes)} couloirs -> {args[2]}")


if __name__ == '__main__':
    main()
