#!/usr/bin/env python3
"""Vérifie un XML généré : python3 validate.py sortie.xml template.xml
- XML bien formé, pas d'Id en double
- aucune référence cassée de plus que dans le template (le template en contient
  déjà quelques-unes vers des éléments par défaut de VP : c'est normal)"""
import sys, collections, xml.etree.ElementTree as ET
KEYS = ('Idref', 'Model', 'MetaModelElement', 'From', 'To', 'VerticalPartitionId')
def check(path):
    r = ET.parse(path).getroot()
    ids = collections.Counter(e.get('Id') for e in r.iter() if e.get('Id'))
    dup = [i for i, c in ids.items() if c > 1 and i not in ('true', 'default')]
    miss = {e.get(k) for e in r.iter() for k in KEYS if e.get(k) and e.get(k) not in ids}
    return dup, miss
dup, miss = check(sys.argv[1]); _, miss_t = check(sys.argv[2])
new = miss - miss_t
print('Id en double :', dup or 'aucun')
print('Références cassées nouvelles :', sorted(new) or 'aucune')
sys.exit(1 if dup or new else 0)
