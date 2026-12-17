#!/usr/bin/env python3
"""Génère un ou plusieurs diagrammes de classes Visual Paradigm (XML « Simple »,
importable via Project > Import > XML...) à partir d'un spec Python.

Usage : python3 gen_class.py spec.py template.xml sortie.xml

Le template est un export XML « Simple » d'un petit diagramme de classes qui
contient : paquetage, classe, classe abstraite, interface (stéréotype), énumération,
attributs, opérations, héritage, réalisation, association (avec rôles, flèche,
nom), composition, agrégation, dépendance avec stéréotype. On recopie les
attributs de ces éléments et on ne change que Id / noms / coordonnées.

Règle de style d'Arthur : jamais de couleur. Classes en gris clair, tout le
reste noir et blanc.
"""
import sys, copy, re, math, random, string, datetime, runpy
import xml.etree.ElementTree as ET

GRAY, WHITE, BLACK = 'rgb(241, 241, 241)', 'rgb(255, 255, 255)', 'rgb(0, 0, 0)'
ALPH = string.ascii_letters + string.digits + '._'
VIS = {'+': 'public', '-': 'private', '#': 'protected', '~': 'package'}
CW = 5.4   # largeur moyenne d'un caractère (Dialog 11)


def die(m):
    sys.exit('ERREUR : ' + m)


# ---------------------------------------------------------------- parsing membres
def parse_attr(s):
    m = re.match(r'^([+\-#~])(\$?)\s*(\w+)\s*:\s*(.+?)(?:\s*=\s*(.+))?$', s.strip())
    if not m:
        die('attribut illisible : ' + s)
    v, st, n, t, init = m.groups()
    return dict(vis=VIS[v], static=bool(st), name=n, type=t.strip(), init=init, text=s.replace('$', ''))


def parse_op(s):
    m = re.match(r'^([+\-#~])(\$?)\s*(\w+)\((.*)\)\s*(?::\s*(.+))?$', s.strip())
    if not m:
        die('opération illisible : ' + s)
    v, st, n, ps, ret = m.groups()
    params = []
    for p in [p for p in ps.split(',') if p.strip()]:
        pn, pt = [x.strip() for x in p.split(':', 1)]
        params.append((pn, pt))
    return dict(vis=VIS[v], static=bool(st), name=n, params=params, ret=ret.strip() if ret else None, text=s.replace('$', ''))


def class_size(c):
    st = c.get('stereo', [])
    header = 32 if st else 16
    h = header
    for lst in (c.get('lits', []), c.get('attrs', []), c.get('ops', [])):
        if lst:
            h += 16 * len(lst) + 4
    h = max(40, h + 4)
    lines = [m.replace('$', '') for m in c.get('attrs', []) + c.get('ops', []) + c.get('lits', [])]
    lines.append(c['name'] + '  ')
    if st:
        lines.append('<<' + ', '.join(st) + '>>')
    w = max(80, int(max(len(l) for l in lines) * CW + 16))
    return c.get('w', w), c.get('h', h), header


# ---------------------------------------------------------------- routage
def side_pt(r, side, f):
    x, y, w, h = r
    return {'T': (x + f * w, y), 'B': (x + f * w, y + h), 'L': (x, y + f * h), 'R': (x + w, y + f * h)}[side]


def route(ra, rb, sa, sb, fa=.5, fb=.5, via=None, mid=None):
    a, b = side_pt(ra, sa, fa), side_pt(rb, sb, fb)
    if via is not None:
        pts = [a] + [tuple(p) for p in via] + [b]
    elif sa in 'TB' and sb in 'TB':
        my = mid if mid is not None else (a[1] + b[1]) / 2
        pts = [a, (a[0], my), (b[0], my), b]
    elif sa in 'LR' and sb in 'LR':
        mx = mid if mid is not None else (a[0] + b[0]) / 2
        pts = [a, (mx, a[1]), (mx, b[1]), b]
    elif sa in 'TB':
        pts = [a, (a[0], b[1]), b]
    else:
        pts = [a, (b[0], a[1]), b]
    out = []
    for p in pts:
        p = (round(p[0], 1), round(p[1], 1))
        if not out or out[-1] != p:
            out.append(p)
    # retire les points alignés
    clean = [out[0]]
    for i in range(1, len(out) - 1):
        p0, p1, p2 = clean[-1], out[i], out[i + 1]
        if (p0[0] == p1[0] == p2[0]) or (p0[1] == p1[1] == p2[1]):
            continue
        clean.append(p1)
    clean.append(out[-1])
    return clean


def end_dir(pts, first=True):
    """côté par lequel la ligne quitte la forme, déduit du 1er/dernier segment"""
    (x0, y0), (x1, y1) = (pts[0], pts[1]) if first else (pts[-1], pts[-2])
    if abs(x1 - x0) < 0.5:
        return 'T' if y1 < y0 else 'B'
    return 'L' if x1 < x0 else 'R'


def tw(s):
    return int(len(s) * CW + 8)


def end_labels(p, d, mult, role):
    """positions (x, y, w) de la multiplicité et du rôle près d'une extrémité"""
    x, y = p
    res = {}
    wm, wr = tw(mult or ''), tw(role or '')
    if d == 'T':
        res['m'] = (x + 4, y - 18, wm); res['r'] = (x - 4 - wr, y - 18, wr)
    elif d == 'B':
        res['m'] = (x + 4, y + 2, wm); res['r'] = (x - 4 - wr, y + 2, wr)
    elif d == 'L':
        res['m'] = (x - 4 - wm, y - 17, wm); res['r'] = (x - 4 - wr, y + 1, wr)
    else:
        res['m'] = (x + 4, y - 17, wm); res['r'] = (x + 4, y + 1, wr)
    return res


def name_label(pts, text, at=None):
    w = tw(text)
    if at:
        return (at[0], at[1], w)
    best = max(range(len(pts) - 1), key=lambda i: abs(pts[i][0] - pts[i + 1][0]) + abs(pts[i][1] - pts[i + 1][1]))
    (x0, y0), (x1, y1) = pts[best], pts[best + 1]
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if abs(y0 - y1) < 0.5:
        return (mx - w / 2, my - 17, w)
    return (mx + 5, my - 8, w)


# ---------------------------------------------------------------- génération
def main():
    if len(sys.argv) != 4:
        die(__doc__)
    spec = runpy.run_path(sys.argv[1])['DIAGRAMS']
    tree = ET.parse(sys.argv[2]); root = tree.getroot()
    if root.get('Xml_structure') != 'simple':
        die('le template doit être en structure « Simple »')
    rnd = random.Random(7)
    nid = lambda: ''.join(rnd.choice(ALPH) for _ in range(16))
    now = datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S.000')
    models, diagrams = root.find('Models'), root.find('Diagrams')

    # ---- gabarits côté modèle
    def find(tag, name=None, where=models):
        for e in where.iter(tag):
            if name is None or e.get('Name') == name:
                return e
        die(f'le template ne contient pas de {tag} {name or ""}')
    T_PKG = find('Package')
    T_CLS = find('Class', 'Mere')
    T_ATTR = find('Attribute', 'SEUIL')
    T_OP = find('Operation', 'op')
    T_PARAM = find('Parameter')
    T_LIT = find('EnumerationLiteral')
    T_RELROOT = [e for e in models if e.tag == 'ModelRelationshipContainer'][0]
    T_GEN = find('Generalization', where=T_RELROOT)
    T_REAL = find('Realization', where=T_RELROOT)
    T_DEP = find('Dependency', where=T_RELROOT)
    T_ASSOC = find('Association', 'est édité par', where=T_RELROOT)
    T_RELSUB = T_RELROOT.find('ModelChildren/ModelRelationshipContainer')
    stereos = {e.get('Name'): e for e in models if e.tag == 'Stereotype'}
    for need in ('Interface', 'enumeration', 'uses'):
        if need not in stereos:
            die(f'stéréotype {need} absent du template')

    # ---- gabarits côté vue
    T_DIAG = diagrams.find('ClassDiagram')
    T_PKG_V = find('Package', where=T_DIAG)
    T_CLS_V = None
    for e in T_DIAG.iter('Class'):
        if e.get('Name') == 'Mere':
            T_CLS_V = e
    T_ASSOC_V = [e for e in T_DIAG.find('Connectors') if e.tag == 'Association' and e.get('Name')][0]
    T_GEN_V = T_DIAG.find('Connectors/Generalization')
    T_REAL_V = T_DIAG.find('Connectors/Realization')
    T_DEP_V = T_DIAG.find('Connectors/Dependency')

    def stamp(e, i, name=None):
        e.set('Id', i)
        if name is not None:
            e.set('Name', name)
        if e.get('PmCreateDateTime') is not None:
            e.set('PmCreateDateTime', now)
        if e.get('PmLastModified') is not None:
            e.set('PmLastModified', now)

    def bare(t):
        e = ET.Element(t.tag, dict(t.attrib))
        return e

    def stereo_id(name, base):
        if name not in stereos:
            src = stereos['uses'] if base == 'Dependency' else stereos.get('externe', stereos['Interface'])
            s = bare(src); stamp(s, nid(), name); s.set('BaseType', base)
            stereos[name] = s
            models.append(s)
        return stereos[name].get('Id')

    # ---- on vide le contenu d'exemple du template
    for e in list(models):
        if e.tag in ('Package', 'Class', 'ModelRelationshipContainer'):
            models.remove(e)
    for d in list(diagrams):
        diagrams.remove(d)

    relroot = bare(T_RELROOT); stamp(relroot, nid(), 'relationships')
    relch = ET.SubElement(relroot, 'ModelChildren')
    subs = {}
    def relsub(kind):
        if kind not in subs:
            s = ET.SubElement(relch, 'ModelRelationshipContainer', dict(T_RELSUB.attrib)); stamp(s, nid(), kind)
            subs[kind] = ET.SubElement(s, 'ModelChildren')
        return subs[kind]

    report = []
    for D in spec:
        # ---------- préparation des formes
        cls, pk = {}, {}
        for P in D['packages']:
            for c in P['classes']:
                w, h, header = class_size(c)
                c.update(_w=w, _h=h, _header=header, _pkg=P['name'], mid=nid(), vid=nid(), out=[], inn=[])
                cls[c['key']] = c
            xs = [c['x'] for c in P['classes']]; ys = [c['y'] for c in P['classes']]
            xe = [c['x'] + c['_w'] for c in P['classes']]; ye = [c['y'] + c['_h'] for c in P['classes']]
            pad = P.get('pad', 20)
            P['_r'] = (min(xs) - pad, min(ys) - pad - 22, max(xe) - min(xs) + 2 * pad, max(ye) - min(ys) + 2 * pad + 22)
            P.update(mid=nid(), vid=nid())
        R = lambda k: (cls[k]['x'], cls[k]['y'], cls[k]['_w'], cls[k]['_h'])

        links = []
        for L in D['links']:
            for k in (L['a'], L['b']):
                if k not in cls:
                    die(f"{D['title']} : lien vers une classe inconnue {k}")
            if L['a'] == L['b'] and 'via' not in L:
                die('lien réflexif sans « via »')
            pts = route(R(L['a']), R(L['b']), L['sa'], L['sb'], L.get('fa', .5), L.get('fb', .5), L.get('via'), L.get('mid'))
            L.update(pts=pts, mid_=nid(), vid=nid())
            links.append(L)
            if L['t'] in ('gen', 'real', 'dep'):
                cls[L['a']]['out'].append(L); cls[L['b']]['inn'].append(L)

        # ---------- modèle
        wrap = bare(T_PKG); stamp(wrap, nid(), D['wrapper'])
        wch = ET.SubElement(wrap, 'ModelChildren')
        for P in D['packages']:
            pe = ET.SubElement(wch, 'Package', dict(T_PKG.attrib)); stamp(pe, P['mid'], P['name'])
            ET.SubElement(ET.SubElement(pe, 'MasterView'), 'Package', {'Idref': P['vid'], 'Name': P['name']})
            pch = ET.SubElement(pe, 'ModelChildren')
            for c in P['classes']:
                ce = ET.SubElement(pch, 'Class', dict(T_CLS.attrib)); stamp(ce, c['mid'], c['name'])
                ce.set('Abstract', 'true' if c.get('abstract') else 'false')
                if c.get('stereo'):
                    se = ET.SubElement(ce, 'Stereotypes')
                    for s in c['stereo']:
                        ET.SubElement(se, 'Stereotype', {'Idref': stereo_id(s, 'Class'), 'Name': s})
                members = [('a', parse_attr(a)) for a in c.get('attrs', [])] + \
                          [('o', parse_op(o)) for o in c.get('ops', [])] + [('l', l) for l in c.get('lits', [])]
                if members:
                    mc = ET.SubElement(ce, 'ModelChildren')
                    for kind, m in members:
                        if kind == 'a':
                            e = ET.SubElement(mc, 'Attribute', dict(T_ATTR.attrib)); stamp(e, nid(), m['name'])
                            e.set('Type', m['type']); e.set('Visibility', m['vis'])
                            e.set('Scope', 'classifier' if m['static'] else 'instance')
                            if m['init']:
                                e.set('InitialValue', m['init'])
                            else:
                                e.attrib.pop('InitialValue', None)
                        elif kind == 'o':
                            e = ET.SubElement(mc, 'Operation', dict(T_OP.attrib)); stamp(e, nid(), m['name'])
                            if m['ret']:
                                e.set('ReturnType', m['ret'])
                            else:  # pas de type de retour : rien après les parenthèses
                                e.attrib.pop('ReturnType', None)
                            e.set('Visibility', m['vis'])
                            e.set('Scope', 'classifier' if m['static'] else 'instance')
                            if c.get('abstract_ops') or 'Interface' in c.get('stereo', []):
                                pass
                            if m['params']:
                                pc = ET.SubElement(e, 'ModelChildren')
                                for pn, pt in m['params']:
                                    p = ET.SubElement(pc, 'Parameter', dict(T_PARAM.attrib)); stamp(p, nid(), pn)
                                    p.set('Type', pt)
                        else:
                            e = ET.SubElement(mc, 'EnumerationLiteral', dict(T_LIT.attrib)); stamp(e, nid(), m)
                            ET.SubElement(ET.SubElement(e, 'Classifiers'), 'Class', {'Idref': c['mid'], 'Name': c['name']})
                tagof = {'gen': 'Generalization', 'real': 'Realization', 'dep': 'Dependency'}
                if c['out']:
                    fr = ET.SubElement(ce, 'FromSimpleRelationships')
                    for L in c['out']:
                        ET.SubElement(fr, tagof[L['t']], {'Idref': L['mid_'], 'Name': ''})
                if c['inn']:
                    to = ET.SubElement(ce, 'ToSimpleRelationships')
                    for L in c['inn']:
                        ET.SubElement(to, tagof[L['t']], {'Idref': L['mid_'], 'Name': ''})
                ET.SubElement(ET.SubElement(ce, 'MasterView'), 'Class', {'Idref': c['vid'], 'Name': c['name']})
        models.append(wrap)

        for L in links:
            a, b = cls[L['a']], cls[L['b']]
            if L['t'] in ('gen', 'real', 'dep'):
                tpl = {'gen': T_GEN, 'real': T_REAL, 'dep': T_DEP}[L['t']]
                kind = tpl.tag
                e = ET.SubElement(relsub(kind), kind, dict(tpl.attrib)); stamp(e, L['mid_'])
                e.set('From', a['mid']); e.set('To', b['mid'])
                if L.get('stereo'):
                    st = ET.SubElement(e, 'Stereotypes')
                    ET.SubElement(st, 'Stereotype', {'Idref': stereo_id(L['stereo'], kind), 'Name': L['stereo']})
                ET.SubElement(ET.SubElement(e, 'MasterView'), kind, {'Idref': L['vid']})
            else:
                e = ET.SubElement(relsub('Association'), 'Association', dict(T_ASSOC.attrib)); stamp(e, L['mid_'])
                if L.get('name'):
                    e.set('Name', L['name'])
                else:
                    e.attrib.pop('Name', None)
                e.set('EndRelationshipFromMetaModelElement', a['mid']); e.set('EndRelationshipToMetaModelElement', b['mid'])
                directed = L['t'] == 'nav'
                for endtag, c, mult, role, nav, agg in (
                        ('FromEnd', a, L.get('ma'), L.get('ra'), 'Unspecified' if directed else 'Navigable',
                         {'comp': 'Composited', 'aggr': 'Shared'}.get(L['t'], 'None')),
                        ('ToEnd', b, L.get('mb'), L.get('rb'), 'Navigable', 'None')):
                    tend = T_ASSOC.find(endtag + '/AssociationEnd')
                    ee = ET.SubElement(ET.SubElement(e, endtag), 'AssociationEnd', dict(tend.attrib)); stamp(ee, nid())
                    ee.set('EndModelElement', c['mid']); ee.set('Multiplicity', mult or 'Unspecified')
                    ee.set('Navigable', nav); ee.set('AggregationKind', agg)
                    if role:
                        ee.set('Name', role)
                    else:
                        ee.attrib.pop('Name', None)
                    q = ET.SubElement(ET.SubElement(ee, 'Qualifier'), 'Qualifier', dict(tend.find('Qualifier/Qualifier').attrib))
                    stamp(q, nid())
                    ET.SubElement(ET.SubElement(ee, 'Type'), 'Class', {'Idref': c['mid'], 'Name': c['name']})
                mv = {'Idref': L['vid']}
                if L.get('name'):
                    mv['Name'] = L['name']
                ET.SubElement(ET.SubElement(e, 'MasterView'), 'Association', mv)

        # ---------- vue
        dg = ET.Element('ClassDiagram', dict(T_DIAG.attrib)); stamp(dg, nid(), D['title'])
        allx = [P['_r'][0] + P['_r'][2] for P in D['packages']]; ally = [P['_r'][1] + P['_r'][3] for P in D['packages']]
        dg.set('Width', str(int(max(1893, max(allx) + 120)))); dg.set('Height', str(int(max(867, max(ally) + 120))))
        shapes = ET.SubElement(dg, 'Shapes'); conns = ET.SubElement(dg, 'Connectors')
        z = [0]
        def Z():
            z[0] += 2
            return str(z[0])

        def color(e, fill):
            e.set('Background', fill)
            f = e.find('FillColor')
            if f is not None:
                f.set('Color', fill)
            for t in ('ElementFont', 'Line'):
                x = e.find(t)
                if x is not None:
                    x.set('Color', BLACK)
            if e.get('Foreground') is not None:
                e.set('Foreground', BLACK)

        for P in D['packages']:
            x, y, w, h = P['_r']
            pv = copy.deepcopy(T_PKG_V)
            for k, v in (('Id', P['vid']), ('Model', P['mid']), ('MetaModelElement', P['mid']), ('Name', P['name'])):
                pv.set(k, v)
            for k, v in (('X', x), ('Y', y), ('Width', w), ('Height', h)):
                pv.set(k, str(int(v)))
            pv.set('ZOrder', Z())
            cap = pv.find('Caption'); cap.set('Width', str(int(w))); cap.set('Height', str(int(h - 20)))
            color(pv, WHITE)
            dch = pv.find('DiagramElementChildren')
            for ch in list(dch):
                dch.remove(ch)
            for c in P['classes']:
                cv = copy.deepcopy(T_CLS_V)
                for k, v in (('Id', c['vid']), ('Model', c['mid']), ('MetaModelElement', c['mid']), ('Name', c['name'])):
                    cv.set(k, v)
                for k, v in (('X', c['x']), ('Y', c['y']), ('Width', c['_w']), ('Height', c['_h'])):
                    cv.set(k, str(int(v)))
                cv.set('ZOrder', Z())
                cap = cv.find('Caption'); cap.set('Width', str(int(c['_w']))); cap.set('Height', str(c['_header']))
                color(cv, GRAY)
                dch.append(cv)
            shapes.append(pv)

        for L in links:
            a, b = cls[L['a']], cls[L['b']]
            tpl = {'gen': T_GEN_V, 'real': T_REAL_V, 'dep': T_DEP_V}.get(L['t'], T_ASSOC_V)
            e = copy.deepcopy(tpl)
            e.attrib.pop('Name', None)
            pts = L['pts']
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            for k, v in (('Id', L['vid']), ('Model', L['mid_']), ('MetaModelElement', L['mid_']),
                         ('From', a['vid']), ('To', b['vid']), ('UseFromShapeCenter', 'false'), ('UseToShapeCenter', 'false')):
                e.set(k, v)
            for k, v in (('X', min(xs) - 10), ('Y', min(ys) - 10), ('Width', max(xs) - min(xs) + 20), ('Height', max(ys) - min(ys) + 20)):
                e.set(k, str(int(v)))
            e.set('ZOrder', Z())
            color(e, WHITE)
            cap = e.find('Caption')
            text = L.get('name') or (('<<' + L['stereo'] + '>>') if L.get('stereo') else '')
            L['_labels'] = []
            if text:
                lx, ly, lw = name_label(pts, text, L.get('name_at'))
                for k, v in (('X', lx), ('Y', ly), ('Width', lw), ('Height', 16)):
                    cap.set(k, str(int(v)))
                L['_labels'].append((lx, ly, lw, text))
            else:
                cap.set('X', str(int(pts[0][0]))); cap.set('Y', str(int(pts[0][1]))); cap.set('Width', '20'); cap.set('Height', '0')
            if tpl is T_ASSOC_V:
                if L.get('name'):
                    e.set('Name', L['name'])
                e.set('ShowDirection', 'true' if L.get('name') else 'false')
                for role_tag, end_pt, first, mult, role, mrect, hasm, hasr in (
                        ('RoleA', pts[0], True, L.get('ma'), L.get('ra'), 'MultiplicityARectangle', 'HasMultiplicityAShape', 'HasRoleAShape'),
                        ('RoleB', pts[-1], False, L.get('mb'), L.get('rb'), 'MultiplicityBRectangle', 'HasMultiplicityBShape', 'HasRoleBShape')):
                    lab = end_labels(end_pt, end_dir(pts, first), mult, role)
                    if role_tag == 'RoleA' and L['t'] in ('comp', 'aggr'):  # laisser la place au losange
                        d_ = end_dir(pts, True)
                        if d_ in 'TB':
                            lab = {'m': (lab['m'][0] + 8, lab['m'][1], lab['m'][2]), 'r': (lab['r'][0] - 8, lab['r'][1], lab['r'][2])}
                        else:
                            lab = {'m': (lab['m'][0], lab['m'][1] - 6, lab['m'][2]), 'r': (lab['r'][0], lab['r'][1] + 6, lab['r'][2])}
                    if L.get('flip_' + role_tag):  # multiplicité et rôle échangés de côté
                        d_ = end_dir(pts, first); x_, y_ = end_pt
                        if d_ in 'TB':
                            lab['m'] = (x_ - 4 - lab['m'][2], lab['m'][1], lab['m'][2]); lab['r'] = (x_ + 4, lab['r'][1], lab['r'][2])
                        else:
                            lab['m'], lab['r'] = (lab['m'][0], lab['r'][1], lab['m'][2]), (lab['r'][0], lab['m'][1], lab['r'][2])
                    if L.get('lab_' + role_tag):  # décalage manuel
                        dx, dy = L['lab_' + role_tag]
                        lab = {k: (v[0] + dx, v[1] + dy, v[2]) for k, v in lab.items()}
                    rnode = e.find(role_tag)
                    for ch in list(rnode):
                        rnode.remove(ch)
                    if role:
                        x, y, w = lab['r']
                        ET.SubElement(rnode, 'NameCaption', {'Height': '16', 'Width': str(w), 'X': str(int(x)), 'Y': str(int(y))})
                        L['_labels'].append((x, y, w, '-' + role))
                    rect = e.find(mrect)
                    if mult:
                        x, y, w = lab['m']
                        ET.SubElement(rnode, 'MultiplicityCaption', {'Height': '16', 'Width': str(w), 'X': str(int(x)), 'Y': str(int(y))})
                        for k, v in (('Height', 16), ('Width', w), ('X', x), ('Y', y)):
                            rect.set(k, str(int(v)))
                        L['_labels'].append((x, y, w, mult))
                    else:
                        e.remove(rect)
                    e.set(hasm, 'true' if mult else 'false'); e.set(hasr, 'true' if role else 'false')
            pn = e.find('Points')
            for ch in list(pn):
                pn.remove(ch)
            for (x, y) in pts:
                ET.SubElement(pn, 'Point', {'X': f'{float(x):.1f}', 'Y': f'{float(y):.1f}'})
            conns.append(e)
        diagrams.append(dg)
        report.append((D, cls, links))

    models.append(relroot)
    ET.indent(tree, '\t')
    tree.write(sys.argv[3], encoding='UTF-8', xml_declaration=True)
    print(f'OK : {len(spec)} diagrammes -> {sys.argv[3]}')
    return report


if __name__ == '__main__':
    main()
