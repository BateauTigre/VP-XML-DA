#!/usr/bin/env python3
"""Aperçu PNG du diagramme généré : python3 preview.py sortie.xml apercu.png"""
import sys, xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont
r = ET.parse(sys.argv[1]).getroot()
d = r.find('Diagrams/ActivityDiagram')
guards = {cf.get('Id'): cf.get('Guard') for cf in r.iter('ControlFlow') if cf.get('Guard') is not None}
img = Image.new('RGB', (int(float(d.get('Width'))), int(float(d.get('Height')))), 'white'); g = ImageDraw.Draw(img)
try: fnt = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
except: fnt = ImageFont.load_default()
def col(e):
    import re
    f = e.find('FillColor'); v = [int(float(x)) for x in re.findall(r'[\d.]+', f.get('Color'))[:3]] if f is not None else [255]*3
    return tuple(v)
def I(e,k): return float(e.get(k))
def wrap(t, w):
    words, lines, cur = t.split(), [], ''
    for wd in words:
        if g.textlength((cur+' '+wd).strip(), font=fnt) > w-8: lines.append(cur); cur = wd
        else: cur = (cur+' '+wd).strip()
    lines.append(cur); return lines
for e in d.iter():
    if e.get('X') is None or e.tag in ('Caption','Point','ControlFlow'): continue
    x,y,w,h = I(e,'X'),I(e,'Y'),I(e,'Width'),I(e,'Height')
    t = e.tag
    if t in ('ActivityPartitionHeader','ActivitySwimlane2Compartment','ActivitySwimlane2'):
        g.rectangle([x,y,x+w,y+h], outline='black', width=2)
        if t=='ActivityPartitionHeader': g.text((x+w/2,y+h/2), e.get('Name'), fill='black', font=fnt, anchor='mm')
    elif t=='ActivityAction':
        g.rounded_rectangle([x,y,x+w,y+h], 8, outline='black', fill=col(e))
        ls = wrap(e.get('Name'), w)
        for i,l in enumerate(ls): g.text((x+w/2, y+h/2+(i-(len(ls)-1)/2)*13), l, fill='black', font=fnt, anchor='mm')
    elif t in ('DecisionNode','MergeNode'):
        cx,cy = x+w/2,y+h/2
        g.polygon([(cx,y),(x+w,cy),(cx,y+h),(x,cy)], outline='black', fill=col(e))
        c = e.find('Caption')
        if e.get('Name'): g.text((I(c,'X'),I(c,'Y')), e.get('Name'), fill='black', font=fnt)
    elif t in ('ForkNode','JoinNode'): g.rectangle([x,y,x+w,y+h], fill='black')
    elif t=='InitialNode': g.ellipse([x,y,x+w,y+h], fill='black')
    elif t in ('ActivityFinalNode','FlowFinalNode'):
        g.ellipse([x,y,x+w,y+h], outline='black'); g.ellipse([x+5,y+5,x+w-5,y+h-5], fill='black')
for cf in d.find('Connectors'):
    pts = [(float(p.get('X')),float(p.get('Y'))) for p in cf.find('Points')]
    g.line(pts, fill='black', width=1)
    (x1,y1),(x2,y2) = pts[-2],pts[-1]
    import math; a = math.atan2(y2-y1,x2-x1)
    g.polygon([(x2,y2),(x2-8*math.cos(a-0.4),y2-8*math.sin(a-0.4)),(x2-8*math.cos(a+0.4),y2-8*math.sin(a+0.4))], fill='black')
    gd = guards.get(cf.get('Model'))
    if gd:
        c = cf.find('Caption'); g.text((I(c,'X'),I(c,'Y')), f'[{gd}]', fill='black', font=fnt)
img.save(sys.argv[2])
