#!/usr/bin/env python3
"""Génère des diagrammes de cas d'utilisation Visual Paradigm (XML « Simple »,
importable via Project > Import > XML...) à partir d'un spec Python.

Usage : python3 gen_usecase.py spec.py template.xml sortie.xml

Le template est un export « Simple » d'un petit diagramme de cas d'utilisation avec :
système, cas d'utilisation, acteurs (dont un stéréotypé), généralisation entre acteurs,
association simple, association avec flèche, include, extend.
Règle de style d'Arthur : jamais de couleur. Cas d'utilisation en gris clair,
tout le reste noir et blanc.
"""
import sys, copy, math, random, string, datetime, runpy
import xml.etree.ElementTree as ET

GRAY, WHITE, BLACK = 'rgb(241, 241, 241)', 'rgb(255, 255, 255)', 'rgb(0, 0, 0)'
ALPH = string.ascii_letters + string.digits + '._'
CW = 5.4
AW, AH = 30, 60   # taille d'un acteur


def die(m):
    sys.exit('ERREUR : ' + m)


def uc_size(u):
    return u.get('w', max(90, int(len(u['name']) * CW + 40))), u.get('h', 40)


def side_pt(sh, side, f):
    x, y, w, h = sh['r']
    if sh['kind'] != 'uc':
        return {'T': (x + f * w, y), 'B': (x + f * w, y + h), 'L': (x, y + f * h), 'R': (x + w, y + f * h)}[side]
    a, b = w / 2, h / 2
    cx, cy = x + a, y + b
    if side in 'TB':
        px = x + f * w
        d = b * math.sqrt(max(0.0, 1 - ((px - cx) / a) ** 2))
        return (px, cy - d if side == 'T' else cy + d)
    py = y + f * h
    d = a * math.sqrt(max(0.0, 1 - ((py - cy) / b) ** 2))
    return (cx - d if side == 'L' else cx + d, py)


def route(A, B, sa, sb, fa=.5, fb=.5, via=None, mid=None):
    a, b = side_pt(A, sa, fa), side_pt(B, sb, fb)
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
    clean = [out[0]]
    for i in range(1, len(out) - 1):
        p0, p1, p2 = clean[-1], out[i], out[i + 1]
        if (p0[0] == p1[0] == p2[0]) or (p0[1] == p1[1] == p2[1]):
            continue
        clean.append(p1)
    clean.append(out[-1])
    return clean


def label_at(pts, text):
    w = int(len(text) * CW + 8)
    best = max(range(len(pts) - 1), key=lambda i: abs(pts[i][0] - pts[i + 1][0]) + abs(pts[i][1] - pts[i + 1][1]))
    (x0, y0), (x1, y1) = pts[best], pts[best + 1]
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if abs(y0 - y1) < .5:
        return (mx - w / 2, my - 17, w)
    return (mx + 5, my - 8, w)


def main():
    if len(sys.argv) != 4:
        die(__doc__)
    spec = runpy.run_path(sys.argv[1])['DIAGRAMS']
    tree = ET.parse(sys.argv[2]); root = tree.getroot()
    if root.get('Xml_structure') != 'simple':
        die('le template doit être en structure « Simple »')
    rnd = random.Random(11)
    nid = lambda: ''.join(rnd.choice(ALPH) for _ in range(16))
    now = datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S.000')
    models, diagrams = root.find('Models'), root.find('Diagrams')

    def first(tag, where, attr=None):
        for e in where.iter(tag):
            if attr is None or e.get(attr) is not None:
                return e
        die(f'le template ne contient pas de {tag}')
    T_SYS = first('System', models, 'BacklogActivityId')
    T_UC = first('UseCase', models, 'BacklogActivityId')
    T_ACT = first('Actor', models, 'BacklogActivityId')
    T_REL = [e for e in models if e.tag == 'ModelRelationshipContainer'][0]
    T_RELSUB = T_REL.find('ModelChildren/ModelRelationshipContainer')
    T_GEN = first('Generalization', T_REL, 'From')
    T_ASSOC = first('Association', T_REL, 'Direction')
    T_INC = first('Include', T_REL, 'From')
    T_EXT = first('Extend', T_REL, 'From')
    stereos = {e.get('Name'): e for e in models if e.tag == 'Stereotype'}
    T_DIAG = diagrams.find('UseCaseDiagram')
    T_SYS_V = T_DIAG.find('Shapes/System')
    T_UC_V = [u for u in T_SYS_V.iter('UseCase') if u.get('Height') == '40'][0]
    T_ACT_V = T_DIAG.find('Shapes/Actor')
    C = T_DIAG.find('Connectors')
    T_GEN_V, T_ASSOC_V, T_INC_V, T_EXT_V = (C.find(t) for t in ('Generalization', 'Association', 'Include', 'Extend'))
    tv_container = T_UC.find('TaggedValues')

    def stamp(e, i, name=None):
        e.set('Id', i)
        if name is not None:
            e.set('Name', name)
        for k in ('PmCreateDateTime', 'PmLastModified'):
            if e.get(k) is not None:
                e.set(k, now)

    def bare(t):
        return ET.Element(t.tag, dict(t.attrib))

    def stereo_id(name, base):
        if name not in stereos:
            src = next(iter(e for e in stereos.values() if e.get('BaseType') == 'Actor'), None) or list(stereos.values())[0]
            s = bare(src); stamp(s, nid(), name); s.set('BaseType', base)
            stereos[name] = s; models.append(s)
        return stereos[name].get('Id')

    for e in list(models):
        if e.tag in ('System', 'Actor', 'ModelRelationshipContainer', 'UseCase'):
            models.remove(e)
    for d in list(diagrams):
        diagrams.remove(d)
    relroot = bare(T_REL); stamp(relroot, nid(), 'relationships')
    relch = ET.SubElement(relroot, 'ModelChildren')
    subs = {}
    def relsub(kind):
        if kind not in subs:
            s = ET.SubElement(relch, 'ModelRelationshipContainer', dict(T_RELSUB.attrib)); stamp(s, nid(), kind)
            subs[kind] = ET.SubElement(s, 'ModelChildren')
        return subs[kind]
    counters = {'UC': 0, 'AC': 0}

    for D in spec:
        sh = {}
        S = D['system']
        S.update(mid=nid(), vid=nid())
        for u in D['usecases']:
            w, h = uc_size(u)
            u.update(kind='uc', r=(u['cx'] - w / 2, u['cy'] - h / 2, w, h), mid=nid(), vid=nid(), out=[], inn=[], actors=[])
            sh[u['key']] = u
        for a in D['actors']:
            a.update(kind='actor', r=(a['x'], a['y'], AW, AH), mid=nid(), vid=nid(), out=[], inn=[])
            sh[a['key']] = a
        links = []
        for L in D['links']:
            for k in (L['a'], L['b']):
                if k not in sh:
                    die(f'lien vers un élément inconnu : {k}')
            L['pts'] = route(sh[L['a']], sh[L['b']], L['sa'], L['sb'], L.get('fa', .5), L.get('fb', .5), L.get('via'), L.get('mid'))
            L.update(mid_=nid(), vid=nid())
            links.append(L)
            if L['t'] in ('gen', 'include', 'extend'):
                sh[L['a']]['out'].append(L); sh[L['b']]['inn'].append(L)
            else:
                for x, y in ((L['a'], L['b']), (L['b'], L['a'])):
                    if sh[x]['kind'] == 'uc' and sh[y]['kind'] == 'actor':
                        sh[x]['actors'].append(sh[y])
        TAG = {'gen': 'Generalization', 'include': 'Include', 'extend': 'Extend'}

        def rels(e, obj):
            if obj['out']:
                fr = ET.SubElement(e, 'FromSimpleRelationships')
                for L in obj['out']:
                    ET.SubElement(fr, TAG[L['t']], {'Idref': L['mid_'], 'Name': ''})
            if obj['inn']:
                to = ET.SubElement(e, 'ToSimpleRelationships')
                for L in obj['inn']:
                    ET.SubElement(to, TAG[L['t']], {'Idref': L['mid_'], 'Name': ''})

        # ---------- modèle
        se = bare(T_SYS); stamp(se, S['mid'], S['name'])
        ET.SubElement(ET.SubElement(se, 'MasterView'), 'System', {'Idref': S['vid'], 'Name': S['name']})
        sch = ET.SubElement(se, 'ModelChildren')
        for u in D['usecases']:
            ue = ET.SubElement(sch, 'UseCase', dict(T_UC.attrib)); stamp(ue, u['mid'], u['name'])
            counters['UC'] += 1; ue.set('UserID', 'UC%02d' % counters['UC'])
            ue.append(copy.deepcopy(T_UC.find('Stereotypes')))
            tv = copy.deepcopy(tv_container)
            for e in tv.iter():
                if e.get('Id'):
                    stamp(e, nid())
            ue.append(tv)
            if u['actors']:
                pa = ET.SubElement(ue, 'PrimaryActors')
                for a in u['actors']:
                    ET.SubElement(pa, 'Actor', {'Idref': a['mid'], 'Name': a['name']})
            rels(ue, u)
            ET.SubElement(ET.SubElement(ue, 'MasterView'), 'UseCase', {'Idref': u['vid'], 'Name': u['name']})
        models.append(se)
        for a in D['actors']:
            ae = bare(T_ACT); stamp(ae, a['mid'], a['name'])
            counters['AC'] += 1; ae.set('UserID', 'AC%02d' % counters['AC'])
            if a.get('stereo'):
                st = ET.SubElement(ae, 'Stereotypes')
                for s in a['stereo']:
                    ET.SubElement(st, 'Stereotype', {'Idref': stereo_id(s, 'Actor'), 'Name': s})
            rels(ae, a)
            ET.SubElement(ET.SubElement(ae, 'MasterView'), 'Actor', {'Idref': a['vid'], 'Name': a['name']})
            models.append(ae)
        for L in links:
            A, B = sh[L['a']], sh[L['b']]
            if L['t'] in TAG:
                tpl = {'gen': T_GEN, 'include': T_INC, 'extend': T_EXT}[L['t']]
                e = ET.SubElement(relsub(tpl.tag), tpl.tag, dict(tpl.attrib)); stamp(e, L['mid_'])
                e.set('From', A['mid']); e.set('To', B['mid'])
                if tpl.find('Stereotypes') is not None:
                    e.append(copy.deepcopy(tpl.find('Stereotypes')))
                if L['t'] == 'extend':
                    ep = ET.SubElement(e, 'ExtensionPoint')
                    x = ET.SubElement(ep, 'ExtensionPoint', dict(tpl.find('ExtensionPoint/ExtensionPoint').attrib))
                    stamp(x, nid(), L.get('point', A['name']))
                ET.SubElement(ET.SubElement(e, 'MasterView'), tpl.tag, {'Idref': L['vid']})
            else:
                e = ET.SubElement(relsub('Association'), 'Association', dict(T_ASSOC.attrib)); stamp(e, L['mid_'])
                e.set('EndRelationshipFromMetaModelElement', A['mid']); e.set('EndRelationshipToMetaModelElement', B['mid'])
                for endtag, obj, nav in (('FromEnd', A, 'Unspecified' if L['t'] == 'nav' else 'Navigable'), ('ToEnd', B, 'Navigable')):
                    tend = T_ASSOC.find(endtag + '/AssociationEnd')
                    ee = ET.SubElement(ET.SubElement(e, endtag), 'AssociationEnd', dict(tend.attrib)); stamp(ee, nid())
                    ee.set('EndModelElement', obj['mid']); ee.set('Navigable', nav)
                    q = ET.SubElement(ET.SubElement(ee, 'Qualifier'), 'Qualifier', dict(tend.find('Qualifier/Qualifier').attrib)); stamp(q, nid())
                    ET.SubElement(ET.SubElement(ee, 'Type'), 'UseCase' if obj['kind'] == 'uc' else 'Actor', {'Idref': obj['mid'], 'Name': obj['name']})
                ET.SubElement(ET.SubElement(e, 'MasterView'), 'Association', {'Idref': L['vid']})

        # ---------- vue
        dg = ET.Element('UseCaseDiagram', dict(T_DIAG.attrib)); stamp(dg, nid(), D['title'])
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
            e.set('Foreground', BLACK)

        def geo(e, r):
            for k, v in zip(('X', 'Y', 'Width', 'Height'), r):
                e.set(k, str(int(round(v))))

        sv = copy.deepcopy(T_SYS_V)
        for k, v in (('Id', S['vid']), ('Model', S['mid']), ('MetaModelElement', S['mid']), ('Name', S['name'])):
            sv.set(k, v)
        geo(sv, (S['x'], S['y'], S['w'], S['h'])); sv.set('ZOrder', Z()); color(sv, WHITE)
        cap = sv.find('Caption'); cap.set('Width', str(S['w'])); cap.set('Height', str(S['h']))
        dch = sv.find('DiagramElementChildren')
        for ch in list(dch):
            dch.remove(ch)
        for u in D['usecases']:
            uv = copy.deepcopy(T_UC_V)
            for k, v in (('Id', u['vid']), ('Model', u['mid']), ('MetaModelElement', u['mid']), ('Name', u['name'])):
                uv.set(k, v)
            geo(uv, u['r']); uv.set('ZOrder', Z()); color(uv, GRAY)
            c = uv.find('Caption'); c.set('Width', str(int(u['r'][2]))); c.set('Height', str(int(u['r'][3])))
            dch.append(uv)
        shapes.append(sv)
        for a in D['actors']:
            av = copy.deepcopy(T_ACT_V)
            for k, v in (('Id', a['vid']), ('Model', a['mid']), ('MetaModelElement', a['mid']), ('Name', a['name'])):
                av.set(k, v)
            geo(av, a['r']); av.set('ZOrder', Z()); color(av, WHITE)
            lines = max(len(a['name']), len('<<' + ', '.join(a.get('stereo', [])) + '>>') if a.get('stereo') else 0)
            cw = int(lines * CW + 10); chh = 32 if a.get('stereo') else 16
            c = av.find('Caption')
            for k, v in (('X', a['x'] + AW / 2 - cw / 2), ('Y', a['y'] + AH), ('Width', cw), ('Height', chh)):
                c.set(k, str(int(v)))
            a['cap'] = (a['x'] + AW / 2 - cw / 2, a['y'] + AH, cw, chh)
            shapes.append(av)
        for L in links:
            A, B = sh[L['a']], sh[L['b']]
            tpl = {'gen': T_GEN_V, 'include': T_INC_V, 'extend': T_EXT_V}.get(L['t'], T_ASSOC_V)
            e = copy.deepcopy(tpl)
            pts = L['pts']; xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            for k, v in (('Id', L['vid']), ('Model', L['mid_']), ('MetaModelElement', L['mid_']), ('From', A['vid']), ('To', B['vid']),
                         ('UseFromShapeCenter', 'false'), ('UseToShapeCenter', 'false')):
                e.set(k, v)
            geo(e, (min(xs) - 10, min(ys) - 10, max(xs) - min(xs) + 20, max(ys) - min(ys) + 20)); e.set('ZOrder', Z()); color(e, WHITE)
            c = e.find('Caption')
            if L['t'] in ('include', 'extend'):
                text = '<<' + ('Include' if L['t'] == 'include' else 'Extend') + '>>'
                lx, ly, lw = (L['name_at'][0], L['name_at'][1], int(len(text) * CW + 8)) if L.get('name_at') else label_at(pts, text)
                for k, v in (('X', lx), ('Y', ly), ('Width', lw), ('Height', 16)):
                    c.set(k, str(int(v)))
                L['label'] = (lx, ly, lw, 16, text)
            else:
                c.set('X', str(int(pts[0][0]))); c.set('Y', str(int(pts[0][1])))
            pn = e.find('Points')
            for ch in list(pn):
                pn.remove(ch)
            for (x, y) in pts:
                ET.SubElement(pn, 'Point', {'X': f'{float(x):.1f}', 'Y': f'{float(y):.1f}'})
            conns.append(e)
        diagrams.append(dg)
    models.append(relroot)
    ET.indent(tree, '\t')
    tree.write(sys.argv[3], encoding='UTF-8', xml_declaration=True)
    print(f'OK : {len(spec)} diagramme(s) -> {sys.argv[3]}')


if __name__ == '__main__':
    main()
