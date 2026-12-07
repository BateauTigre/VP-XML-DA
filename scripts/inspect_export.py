#!/usr/bin/env python3
"""Résume un export XML « Simple » de Visual Paradigm pour en comprendre le format.
Usage : python3 inspect_export.py export.xml

Affiche : les blocs de Models qui ne sont pas des options par défaut (c'est là
qu'est le contenu du diagramme), puis l'arbre de chaque diagramme (balises,
Id, Model, coordonnées) et les flèches. Sert à apprendre un nouveau type de
diagramme avant d'écrire son générateur."""
import sys, xml.etree.ElementTree as ET

DEFAULT = {'DataType', 'ApiProfile', 'WSDLContainer', 'BRKeywords', 'ChartTypeContainer', 'ProjectFormat',
           'BusinessRuleTypeContainer', 'BrainstormNoteTagContainer', 'Stereotype', 'DBLookupContainer',
           'ViewpointLookup', 'StyleSetContainer'}
r = ET.parse(sys.argv[1]).getroot()
print('Structure :', r.get('Xml_structure'), '| version export :', r.get('ExporterVersion'))
print('\n=== Models (contenu) ===')
for e in r.find('Models'):
    if e.tag in DEFAULT or e.tag.startswith(('PM', 'BMM')):
        continue
    def walk(x, d=0):
        a = {k: x.get(k) for k in ('Id', 'Idref', 'Name', 'From', 'To', 'Guard') if x.get(k) is not None}
        print('  ' * d + x.tag, a)
        for c in x:
            walk(c, d + 1)
    walk(e)
print('\n=== Diagrams (vue) ===')
for d in r.find('Diagrams'):
    print(d.tag, d.get('Name'))
    def walk(x, dep=1):
        if x.tag in ('ElementFont', 'Line', 'Stroke', 'FillColor'):
            return
        a = {k: x.get(k) for k in ('Id', 'Model', 'Name', 'X', 'Y', 'Width', 'Height', 'From', 'To') if x.get(k)}
        print('  ' * dep + x.tag, a)
        for c in x:
            walk(c, dep + 1)
    for c in d:
        walk(c)
