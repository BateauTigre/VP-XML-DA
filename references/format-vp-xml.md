# Format XML « Simple » de Visual Paradigm (ce qu'on a appris)

Observé sur un export VP 16.1.1 (licence Standard, Université de Nantes),
Project > Export > XML, structure **Simple**. L'import se fait par
Project > Import > XML… et a fonctionné avec un fichier généré (déc. 2026).

## Règle d'or

VP n'importe que du XML qui ressemble à ce qu'il exporte. On ne l'écrit donc
jamais de zéro : on part d'un **export réel** (le template), on garde tout
(ProjectInfo, options, types, styles…) et on remplace seulement les blocs du
diagramme. Les attributs de chaque élément sont recopiés depuis un élément du
même type du template, puis on change Id / Name / coordonnées.

## Structure générale

```
<Project ... Xml_structure="simple">
  <ProjectInfo> options du projet (ne pas toucher) </ProjectInfo>
  <Models>
     DataType, Stereotype, StyleSetContainer...   (ne pas toucher)
     <ActivitySwimlane2>        ← modèle : couloir + tous les noeuds
     <ModelRelationshipContainer Name="relationships">
        <ModelRelationshipContainer Name="ControlFlow"> les flèches (modèle)
  </Models>
  <Diagrams>
     <ActivityDiagram Name=...>
        <Shapes>     ← vue : couloir > compartiments > formes (X, Y, Width, Height)
        <Connectors> ← vue : flèches avec <Points>
```

À côté du XML, l'export crée un dossier `data/` (options en `.embdf`). On le
livre avec le XML, au même endroit.

## Double représentation modèle / vue

Chaque chose existe deux fois, avec deux Id différents :

| Modèle (dans Models)                     | Vue (dans Diagrams)                              |
|------------------------------------------|--------------------------------------------------|
| `<ActivityAction Id="M1">`               | `<ActivityAction Id="V1" Model="M1" MetaModelElement="M1">` |
| `<MasterView><ActivityAction Idref="V1">`| —                                                |

- Noeud modèle : `FromSimpleRelationships` = flèches **sortantes**,
  `ToSimpleRelationships` = flèches **entrantes** (Idref = Id modèle de la flèche).
- Flèche modèle : `<ControlFlow From="Mnoeud" To="Mnoeud" Guard="oui">`
  (la garde s'écrit sans crochets, VP ajoute `[ ]`). `Name` = texte libre.
- Flèche vue : `From`/`To` = Id **vue** des formes, `<Points>` absolus.
- Partition modèle : `ContainedElements` liste les noeuds du couloir, et
  `MasterView > ActivityPartitionHeader Idref=` l'en-tête vue.
- Couloir vue : `VerticalPartitionIds` (en-têtes) + `CompartmentIds`
  (compartiments) ; chaque compartiment a `VerticalPartitionId` = son en-tête
  et contient ses formes dans `DiagramElementChildren`.

## Coordonnées

- Formes : X, Y, Width, Height **absolus** dans le diagramme (pas relatifs au couloir).
- `<Caption>` d'une action : relatif (X=0 Y=0, taille = la forme).
  Caption d'un losange / noeud : absolu (Side="None"), c'est l'étiquette posée à côté.
- Flèche : X/Y/Width/Height = boîte englobante, `<Points>` = tracé réel.
  On met `UseFromShapeCenter="false"` pour que VP garde nos points.

## Couleurs

Chaque forme vue porte ses couleurs en dur, dans ses enfants :
`<FillColor Color="rgb(122, 207, 245)" .../>` (fond ; le bleu est la valeur
par défaut de VP pour les actions, décisions et merges), `<Line Color=...>`
(contour), `<ElementFont Color=...>` (texte), et aussi un attribut
`Background="rgb(...)"` sur la forme elle-même (même bleu par défaut). Les couloirs ont un fond
`rgba(255, 255, 255, 0.0)` avec `Transparency="100"`. On change juste
l'attribut `Color` pour imposer le noir et blanc (règle d'Arthur : actions
`rgb(241, 241, 241)`, le reste blanc/noir).

## Id

16 caractères parmi `[A-Za-z0-9._]`. Des Id neufs et aléatoires marchent.
Le template contient ~30 `Idref` vers des éléments par défaut absents du
fichier : c'est normal, il ne faut pas en ajouter d'autres.

## Balises vues (diagramme d'activité)

InitialNode, ActivityAction, DecisionNode, MergeNode, ActivityFinalNode,
ActivitySwimlane2, ActivityPartition(Header), ActivitySwimlane2Compartment,
ControlFlow. Pas encore vus (il faut un export d'exemple) : ForkNode,
JoinNode, FlowFinalNode, ObjectNode, SendSignalAction, AcceptEventAction,
ObjectFlow, diagramme sans couloir.

## Autres types de diagrammes (classe, cas d'utilisation, séquence…)

Même principe, mais balises différentes : demander un export d'exemple du type
voulu, l'analyser avec `scripts/inspect_export.py`, puis écrire un générateur
sur le modèle de `gen_activity.py`. Noter ici les balises découvertes.
