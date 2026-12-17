---
name: "vp-xml-diagram"
description: "À utiliser quand Arthur veut un diagramme UML (activité avec couloirs, diagramme de classes ou cas d'utilisation) prêt à importer dans Visual Paradigm, à partir d'une image, d'un PlantUML ou d'une description : génère un XML importable via Project > Import > XML."
---

# Diagramme → fichier importable dans Visual Paradigm

Visual Paradigm (licence Standard de l'IUT, VP 16.1) n'importe gratuitement que
son propre format XML. L'astuce : on part d'un **vrai export VP** (le template
dans `assets/template/`) et on y réécrit le diagramme dans exactement le même
format. VP le relit comme un de ses exports. Testé et validé en déc. 2026 sur le
diagramme « Consultation du catalogue de jeux ».

## Règle de style : jamais de couleur

Les diagrammes d'Arthur sont **toujours en noir et blanc**, jamais en couleur
(pas de bleu VP par défaut, pas de couleur nulle part) :

- **actions** (cases arrondies) : fond **gris clair** `rgb(241, 241, 241)`, la
  seule nuance de gris autorisée ;
- **losanges** (décision, merge) : fond **blanc** ;
- **début / fin** : noirs ;
- **contours, flèches, texte, couloirs** : noir, fond blanc ou transparent.

`gen_activity.py` l'applique tout seul (fonction `monochrome`, qui convertit
aussi n'importe quelle couleur venue du template). Tout nouveau générateur
(autre type de diagramme) doit appliquer la même règle : gris clair pour les
« cases » principales, noir et blanc pour tout le reste. Vérifier sur l'aperçu
qu'il ne reste aucune couleur avant de livrer.

## Diagramme d'activité avec couloirs (automatique)

1. **Transcrire** le diagramme d'Arthur (image, PlantUML, texte) en spec JSON.
   Exemple complet : `assets/exemples/catalogue.json`. Format :

   ```json
   {
     "name": "Nom du diagramme",
     "lanes": ["Visiteur", "Site", "Serveur 1"],
     "nodes": [
       {"id": "start", "type": "initial", "lane": "Visiteur", "row": 0},
       {"id": "a1", "type": "action", "lane": "Visiteur", "row": 1, "name": "Accéder au catalogue"},
       {"id": "d1", "type": "decision", "lane": "Site", "row": 2, "name": "Serveur dispo ?"},
       {"id": "ok", "type": "action", "lane": "Site", "row": 3, "slot": -1, "name": "Afficher"},
       {"id": "ko", "type": "action", "lane": "Site", "row": 3, "slot": 1, "name": "Erreur"},
       {"id": "m1", "type": "merge", "lane": "Visiteur", "row": 4},
       {"id": "fin", "type": "final", "lane": "Visiteur", "row": 5}
     ],
     "flows": [
       {"from": "start", "to": "a1"},
       {"from": "d1", "to": "ok", "guard": "oui"}
     ]
   }
   ```

   - `type` : `initial`, `action`, `decision`, `merge`, `final` (le template
     contient ces 5 types). `fork`, `join`, `flowfinal` sont prévus mais il
     faut d'abord un export d'exemple qui en contient (voir plus bas).
   - `row` : ordre vertical (une rangée = une ligne du diagramme). Chaque
     étape a sa propre rangée, sauf les branches d'une décision, qui partagent la même.
   - `slot` : -1 / 0 / 1 = à gauche / au centre / à droite dans le couloir.
     Les deux branches d'une décision vont en -1 et 1.
   - `guard` : sans crochets (`"oui"` s'affiche `[oui]`).
   - Retour en arrière (boucle) ou saut par-dessus des étapes : le script le
     détecte et fait passer la flèche par la marge gauche du couloir.
     `"route": "gutter"` force ce comportement.
   - Bonne pratique UML : mettre un `merge` là où plusieurs flèches entrent
     (fin d'un if, entrée d'une boucle) plutôt que plusieurs flèches sur une action.

2. **Générer, valider, prévisualiser** (depuis le dossier du skill) :

   ```bash
   S=<chemin du skill>
   python3 -I $S/scripts/gen_activity.py spec.json $S/assets/template/template.xml sortie/diagramme.xml
   python3 -I $S/scripts/validate.py sortie/diagramme.xml $S/assets/template/template.xml
   python3 -I $S/scripts/preview.py sortie/diagramme.xml apercu.png
   ```

   Regarder `apercu.png` avec Read. Si des flèches se croisent ou si des boîtes
   se chevauchent, ajuster `row` / `slot` (ou `w`, `h`, `dx` sur un noeud) et
   régénérer. L'aperçu sert à vérifier : il ressemble au rendu VP sans être identique.

3. **Livrer** : copier `$S/assets/template/data` à côté du XML (dossier
   `sortie/data`), zipper `sortie/` et l'envoyer avec SendUserFile, avec l'aperçu.
   Instructions pour Arthur :
   - dézipper, en gardant le `.xml` et le dossier `data` ensemble ;
   - dans VP, **créer un projet vide** (Project > New), sinon le diagramme se
     mélange avec ce qui existe déjà ;
   - Project > Import > XML…, choisir le `.xml`, puis OK ;
   - ouvrir le diagramme depuis le Diagram Navigator.
   Si VP refuse le fichier : demander une capture de l'erreur.

## Diagramme de classes (automatique)

Template : `assets/template-classes/` (export réel avec paquetages imbriqués,
classe, classe abstraite, interface, énumération, attributs dont un statique
avec valeur initiale, opération statique, héritage, réalisation, association
avec rôles / multiplicités / nom / flèche, réflexive, composition, agrégation,
dépendances «uses» / «creates»). Exemple complet : les 7 diagrammes de la SAE
dans `assets/exemples/classes/` (`classes.py` = contenu, `spec.py` = placement).

1. **Contenu** (`classes.py`) : `cl(key, nom, stereo=[...], attrs=[...], ops=[...],
   lits=[...], abstract=True)`.
   - membres en texte UML : `'-prix : Double'`, `'+reserver(quantite : Int) : Boolean'` ;
     `$` juste après la visibilité = statique (souligné) : `'-$SEUIL : Int = 5'` ;
   - opération **sans type de retour** : ne rien mettre après les parenthèses
     (`'+vider()'`). Ne jamais ajouter `: Unit` ou `: void` qui n'est pas dans la
     source d'Arthur : il ne les veut pas ;
   - interface = stéréotype `'Interface'`, énumération = `'enumeration'` + `lits` ;
     on peut cumuler (`['Interface', 'externe']`).
2. **Placement** (`spec.py`) : une liste `DIAGRAMS` ; chaque diagramme a un
   `title`, un `wrapper` (paquetage du Model Explorer qui range ce diagramme, pour
   que les copies «externe» d'une même classe ne se marchent pas dessus),
   des `packages` (`P(nom, [(key, x, y), ...])`, le cadre est calculé autour des
   classes) et des `links` :
   `lk(type, a, b, côté_a, côté_b, fraction_a, fraction_b, ...)`
   - types : `gen` (a = parent), `real` (a = interface), `dep` (a → b, `stereo=`),
     `assoc` (sans flèche), `nav` (flèche vers b), `comp` / `aggr` (a = le tout,
     losange côté a) ;
   - côtés `T B L R`, fraction = position le long du côté (0 à 1) ;
   - `name=`, `ma=`/`mb=` (multiplicités), `ra=`/`rb=` (rôles, sans le « - ») ;
   - routage à angle droit automatique ; `mid=` pour choisir où il tourne,
     `via=[(x, y), ...]` pour imposer le chemin (obligatoire pour un réflexif) ;
   - étiquettes : `name_at=(x, y)` pour déplacer le nom / stéréotype,
     `flip_RoleA=True` / `flip_RoleB=True` pour échanger multiplicité et rôle de côté.
   - Le sens de lecture du nom (« est édité par ▸ ») va de a vers b : mettre le sujet en a.
3. **Générer et contrôler** :
   ```bash
   python3 -I $S/scripts/gen_class.py spec.py $S/assets/template-classes/template.xml sortie/diagrammes.xml
   python3 -I $S/scripts/validate.py sortie/diagrammes.xml $S/assets/template-classes/template.xml
   python3 -I $S/scripts/preview_class.py sortie/diagrammes.xml apercus/
   ```
   `preview_class.py` dessine chaque diagramme et liste les **lignes qui se
   croisent**, les **lignes qui traversent une classe** et les **étiquettes qui
   se chevauchent**. Arthur ne veut aucune ligne qui en « mord » une autre :
   corriger jusqu'à 0 problème (déplacer les classes, changer côtés / fractions,
   `via`), puis regarder chaque PNG avec Read.
   Conseils de placement : poser les classes en grille avec ~60 px d'écart ;
   faire sortir les lignes d'un même côté dans le même ordre que leurs cibles ;
   les longs détours passent hors des paquetages (couloir à gauche ou au-dessus).
4. **Livrer** : un seul XML pour tous les diagrammes, avec `assets/template-classes/data`
   copié en `data/` à côté, et les aperçus ; import dans un projet vide.

## Diagramme de cas d'utilisation (automatique)

Template : `assets/template-usecase/` (export réel : système, cas d'utilisation,
acteurs dont un stéréotypé «System», généralisation entre acteurs, association
simple, association avec flèche, include, extend). Exemple complet :
`assets/exemples/usecase/spec.py` (cas d'utilisation de la SAE).

1. **Spec** (`spec.py`) : une liste `DIAGRAMS`, chaque diagramme a :
   - `system=dict(name, x, y, w, h)` : le cadre du système ;
   - `actors=[dict(key, name, x, y, stereo=['System'])]` (coin haut-gauche,
     taille fixe 30 × 60, nom affiché dessous) ;
   - `usecases=[dict(key, name, cx, cy)]` (centre de l'ellipse ; largeur calculée
     d'après le nom, sur une seule ligne) ;
   - `links=[lk(type, a, b, côté_a, côté_b, fraction_a, fraction_b, ...)]` :
     `assoc` (trait simple), `nav` (flèche vers b, ex. acteur → cas, cas →
     acteur «System»), `gen` (**a = parent**), `include` / `extend` (a → b,
     pointillés avec «include» / «extend») ; `mid=`, `via=`, `name_at=` comme
     pour les classes. Les points sont posés sur le bord de l'ellipse.
2. **Générer et contrôler** :
   ```bash
   python3 -I $S/scripts/gen_usecase.py spec.py $S/assets/template-usecase/template.xml sortie/cas.xml
   python3 -I $S/scripts/validate.py sortie/cas.xml $S/assets/template-usecase/template.xml
   python3 -I $S/scripts/preview_usecase.py sortie/cas.xml apercus/
   ```
   Corriger jusqu'à 0 problème (croisements, ligne qui traverse un cas, un acteur
   ou le nom d'un acteur, étiquette coupée), puis regarder le PNG.
   Conseils de placement : acteurs à gauche, acteurs «System» à droite ; les cas
   reliés aux mêmes acteurs proches ; un cas commun (Authentification) au centre,
   les includes y arrivent par des côtés différents ; si deux cas sont reliés à la
   fois à un acteur de droite et au cas commun, mettre le cas commun **sous** le
   premier et l'autre **à droite** du cas commun (sinon un croisement est inévitable) ;
   les détours passent hors du système (couloirs à gauche des acteurs).
3. **Livrer** comme les autres : XML + `assets/template-usecase/data` copié en
   `data/` + aperçu, import dans un projet vide.

## Un élément ou un type de diagramme pas encore géré

Le script ne sait recopier que ce qu'il a vu dans un export réel. Pour un
nouvel élément (fork/join, noeud objet, signal, note, classe d'association…) ou
un autre type de diagramme (séquence, états, composants…) :

1. Demander à Arthur un **petit diagramme d'exemple** du type voulu, qui
   contient un exemplaire de chaque élément et de chaque type de lien, avec des
   noms reconnaissables (A, B, Action 1…). Il l'exporte avec Project > Export >
   XML…, structure **Simple**, en cochant ce diagramme (le compteur « Number of
   selected Diagrams » doit être à 1), puis il envoie le `.xml` et le dossier
   `data` (zippé).
2. `python3 -I scripts/inspect_export.py export.xml` pour voir les balises,
   le lien modèle ↔ vue et les coordonnées. Lire `references/format-vp-xml.md`.
3. Activité : remplacer le template par ce nouvel export (il contient les
   nouveaux éléments) et ajouter la balise dans `TYPE_TAG` / `SIZE` de
   `gen_activity.py` si besoin. Autre type : écrire un générateur sur le même
   modèle (recopier les attributs des éléments du template, Id neufs, modèle
   dans `Models`, vue dans `Diagrams`), valider, prévisualiser.
4. Compléter `references/format-vp-xml.md` avec ce qui a été appris.

## Pièges connus

- L'XMI n'est pas inclus dans toutes les éditions et ne garde pas la mise en
  page. VPasCode et l'import « Pipeline » sont payants. Ne pas les proposer.
- Le template vient du projet d'Arthur (auteur E258573H, VP 16.1.1). Si VP
  change de version et refuse le fichier, refaire un export d'exemple et
  l'utiliser comme template.
- Ne jamais écrire le XML de zéro : toujours partir d'un export réel.
