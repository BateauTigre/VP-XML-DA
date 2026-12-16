# Placement des 7 diagrammes. Contenu des classes : classes.py.
import os, runpy, copy
C = runpy.run_path(os.path.join(os.path.dirname(__file__), 'classes.py'))['C']


def P(name, items, **kw):
    cls = []
    for key, x, y, *extra in items:
        c = copy.deepcopy(C[key]); c['x'], c['y'] = x, y
        if extra:
            c.update(extra[0])
        cls.append(c)
    return dict(name=name, classes=cls, **kw)


def lk(t, a, b, sa, sb, fa=.5, fb=.5, **kw):
    return dict(t=t, a=a, b=b, sa=sa, sb=sb, fa=fa, fb=fb, **kw)


DIAGRAMS = [
    # ------------------------------------------------------------------ 1
    dict(title='DCD - Section 1 : Cœur de Domaine & Référentiels', wrapper='DCD Section 1',
         packages=[
             P('Catalogue, Produits & Vente', [('d1_ev', 480, 100), ('d1_jeu', 60, 220), ('d1_pack', 420, 380),
                                              ('d1_soc', 60, 800), ('d1_dist', 200, 800), ('d1_cat', 380, 800)]),
             P('Utilisateurs', [('d1_vis', 780, 100), ('d1_uti', 1040, 100), ('d1_cli', 780, 330), ('d1_adm', 1330, 330)]),
             P('Énumérations', [('d1_etat', 760, 860), ('d1_fmt', 890, 860), ('d1_edon', 1020, 860), ('d1_sdon', 1150, 860)]),
         ],
         links=[
             lk('real', 'd1_ev', 'd1_jeu', 'B', 'R', .25, (270 - 220) / 476),
             lk('real', 'd1_ev', 'd1_pack', 'B', 'T', .7, (480 + .7 * 124 - 420) / 264),
             lk('aggr', 'd1_pack', 'd1_ev', 'T', 'R', .9, .5, name='contient', ma='1', mb='1..*'),
             lk('nav', 'd1_jeu', 'd1_jeu', 'R', 'T', (245 - 220) / 476, .7, via=[(340, 245), (340, 180), (229.4, 180)],
                name='complète', ma='0..*', ra='extensions', mb='0..1', rb='jeuDeBase'),
             lk('nav', 'd1_jeu', 'd1_soc', 'B', 'T', (122 - 60) / 242, .5, name='est édité par', ma='0..*', ra='jeux', mb='1', rb='editeur'),
             lk('assoc', 'd1_jeu', 'd1_dist', 'B', 'T', (270 - 60) / 242, .5, name='obtient', ma='0..*', mb='0..*', rb='distinctions'),
             lk('assoc', 'd1_jeu', 'd1_cat', 'R', 'T', (670 - 220) / 476, .5, name='relève de', ma='0..*', mb='1..*', rb='categories'),
             lk('dep', 'd1_jeu', 'd1_fmt', 'R', 'T', (600 - 220) / 476, .5, stereo='uses'),
             lk('dep', 'd1_jeu', 'd1_etat', 'R', 'T', (630 - 220) / 476, .5, stereo='uses'),
             lk('gen', 'd1_uti', 'd1_cli', 'B', 'T', (1150 - 1040) / 323, (1150 - 780) / 518),
             lk('gen', 'd1_uti', 'd1_adm', 'B', 'T', (1345 - 1040) / 323, (1345 - 1330) / 323),
         ]),
    # ------------------------------------------------------------------ 2
    dict(title='DCD - Section 2 : Ventes & Réemploi', wrapper='DCD Section 2',
         packages=[
             P('Panier et Commandes', [('d2_pan', 80, 100), ('d2_lp', 80, 360), ('d2_cmd', 560, 100), ('d2_lc', 560, 400)]),
             P('Dons', [('d2_fd', 1000, 100)]),
             P('Section 1 (Ponts de Domaine)', [('d2_ev', 120, 680), ('d2_cli', 840, 680, dict(w=140)), ('d2_adm', 1040, 680),
                                               ('d2_edon', 1180, 680), ('d2_sdon', 1350, 680), ('d2_jeu', 1520, 680)]),
         ],
         links=[
             lk('comp', 'd2_pan', 'd2_lp', 'B', 'T', (180 - 80) / 350, (180 - 80) / 205, name='contient', ma='1', ra='panier', mb='0..*', rb='lignes'),
             lk('comp', 'd2_cmd', 'd2_lc', 'B', 'T', (640 - 560) / 275, (640 - 560) / 161, name='comprend', ma='1', ra='commande', mb='1..*', rb='lignes'),
             lk('nav', 'd2_lp', 'd2_ev', 'B', 'T', (187 - 80) / 205, .5, name='porte sur', ma='0..*', mb='1', rb='element'),
             lk('nav', 'd2_lc', 'd2_ev', 'B', 'R', (640 - 560) / 161, .5, name='concerne', ma='0..*', mb='1', rb='element'),
             lk('dep', 'd2_pan', 'd2_ev', 'L', 'L', (150 - 100) / 172, .5, via=[(40, 150), (40, 700)], stereo='uses'),
             lk('assoc', 'd2_cli', 'd2_pan', 'T', 'T', (950 - 840) / 140, (380 - 80) / 350, via=[(950, 30), (380, 30)],
                name_at=(600, 13), name='possède', ma='1', ra='titulaire', mb='0..1', rb='panier', flip_RoleA=True),
             lk('assoc', 'd2_cli', 'd2_cmd', 'T', 'R', (880 - 840) / 140, (200 - 100) / 220, name='passe', ma='1', ra='acheteur', mb='0..*', rb='commandes'),
             lk('assoc', 'd2_cli', 'd2_fd', 'R', 'B', .5, (1025 - 1000) / 237, name='dépose', ma='1', ra='donateur', mb='0..*', rb='fichesDon'),
             lk('assoc', 'd2_adm', 'd2_fd', 'T', 'B', .5, (1091 - 1000) / 237, name='contrôle', ma='0..1', ra='validateur', mb='0..*', rb='fichesDonValidees', flip_RoleB=True),
             lk('dep', 'd2_fd', 'd2_edon', 'R', 'T', (300 - 100) / 252, .5, stereo='uses'),
             lk('dep', 'd2_fd', 'd2_sdon', 'R', 'T', (250 - 100) / 252, .5, stereo='uses'),
             lk('dep', 'd2_fd', 'd2_jeu', 'R', 'T', (200 - 100) / 252, .5, stereo='crée / réattribue idJeu'),
         ]),
    # ------------------------------------------------------------------ 3
    dict(title='DP Command - Actions du Panier', wrapper='DP Command',
         packages=[
             P('Pattern Command', [('d3_apc', 330, 100), ('d3_aj', 80, 260), ('d3_su', 560, 260)]),
             P('Domaine (Stubs)', [('d3_ev', 360, 460), ('d3_pan', 300, 580)]),
         ],
         links=[
             lk('real', 'd3_apc', 'd3_aj', 'B', 'T', .25, .5, mid=216),
             lk('real', 'd3_apc', 'd3_su', 'B', 'T', .75, .5, mid=216),
             lk('aggr', 'd3_pan', 'd3_apc', 'B', 'R', .5, .5, via=[(440, 690), (760, 690), (760, 136)],
                name='mémorise', ma='1', mb='0..*', rb='historiqueActions'),
             lk('nav', 'd3_aj', 'd3_ev', 'B', 'L', .7, .5, name='concerne', mb='1', rb='element'),
             lk('nav', 'd3_aj', 'd3_pan', 'B', 'L', .3, .5, name='modifie', mb='1', rb='panier'),
             lk('nav', 'd3_su', 'd3_ev', 'B', 'R', .3, .5, name='concerne', mb='1', rb='element'),
             lk('nav', 'd3_su', 'd3_pan', 'B', 'R', .7, .5, name='modifie', mb='1', rb='panier'),
         ]),
    # ------------------------------------------------------------------ 4
    dict(title='DP Composite - Filtres de Recherche', wrapper='DP Composite',
         packages=[
             P('Pattern Composite', [('d4_et', 300, 100), ('d4_prix', 60, 300), ('d4_cf', 360, 310),
                                    ('d4_fmt', 720, 200), ('d4_th', 720, 380)]),
             P('Domaine (Stubs)', [('d4_jeu', 406, 540), ('d4_cat', 766, 540), ('d4_fj', 920, 540)]),
         ],
         links=[
             lk('real', 'd4_cf', 'd4_prix', 'L', 'R', .5, (338 - 300) / 76),
             lk('real', 'd4_cf', 'd4_et', 'T', 'B', .3, (411.6 - 300) / 232),
             lk('aggr', 'd4_et', 'd4_cf', 'B', 'T', (490 - 300) / 232, (490 - 360) / 172, name='combine', ma='1', mb='0..*'),
             lk('real', 'd4_cf', 'd4_fmt', 'R', 'L', .3, .5, mid=640),
             lk('real', 'd4_cf', 'd4_th', 'R', 'L', .7, .5, mid=670),
             lk('dep', 'd4_fmt', 'd4_fj', 'R', 'T', .5, (992 - 920) / 145, stereo='uses'),
             lk('nav', 'd4_th', 'd4_cat', 'B', 'T', .5, .5, name='filtre sur', mb='1', rb='categorie'),
             lk('dep', 'd4_cf', 'd4_jeu', 'B', 'T', .5, .5, stereo='uses'),
         ]),
    # ------------------------------------------------------------------ 5
    dict(title='DP Observer - Surveillance du Stock Critique', wrapper='DP Observer',
         packages=[
             P('Pattern Observer', [('d5_al', 60, 100), ('d5_obs', 140, 300)]),
             P('Domaine (Stubs)', [('d5_jeu', 600, 290), ('d5_adm', 940, 290)]),
         ],
         links=[
             lk('real', 'd5_obs', 'd5_al', 'T', 'B', .5, (229 - 60) / 388),
             lk('nav', 'd5_jeu', 'd5_obs', 'L', 'R', (328 - 290) / 140, (328 - 300) / 56, name='notifie', ma='1', mb='0..*'),
             lk('nav', 'd5_al', 'd5_adm', 'R', 'T', .5, .5, name='avertit', ma='0..*', mb='1..*'),
         ]),
    # ------------------------------------------------------------------ 6
    dict(title='DP Strategy & Factory - Rétribution des Dons', wrapper='DP Strategy & Factory',
         packages=[
             P('Pattern Strategy & Factory', [('d6_sd', 400, 100), ('d6_fac', 420, 240), ('d6_comp', 100, 360),
                                             ('d6_inc', 480, 360), ('d6_str', 100, 500)]),
             P('Domaine (Stubs)', [('d6_fd', 1000, 170), ('d6_adm', 1000, 270), ('d6_cli', 1000, 370)]),
         ],
         links=[
             lk('dep', 'd6_sd', 'd6_fac', 'B', 'T', (560 - 400) / 410, .5, stereo='uses'),
             lk('dep', 'd6_sd', 'd6_str', 'L', 'L', .5, (540 - 500) / 56, via=[(40, 128), (40, 540)], stereo='uses', name_at=(200, 111)),
             lk('dep', 'd6_fac', 'd6_comp', 'B', 'T', .1, .5, mid=320, stereo='creates'),
             lk('dep', 'd6_fac', 'd6_inc', 'B', 'T', .8, (644 - 480) / 340, stereo='creates'),
             lk('dep', 'd6_fac', 'd6_str', 'L', 'L', .5, (520 - 500) / 56, via=[(60, 260), (60, 520)], stereo='uses'),
             lk('real', 'd6_str', 'd6_comp', 'T', 'B', .5, .5),
             lk('real', 'd6_str', 'd6_inc', 'R', 'B', .5, .5),
             lk('dep', 'd6_sd', 'd6_fd', 'R', 'T', .2, .5, stereo='uses'),
             lk('dep', 'd6_sd', 'd6_adm', 'R', 'L', .5, .5, via=[(940, 128), (940, 290)], stereo='uses'),
             lk('dep', 'd6_sd', 'd6_cli', 'R', 'L', .8, .5, via=[(920, 144.8), (920, 390)], stereo='uses', name_at=(826, 148)),
         ]),
    # ------------------------------------------------------------------ 7
    dict(title='DP Strategy - Tris du Catalogue', wrapper='DP Strategy Tris',
         packages=[
             P('Pattern Strategy', [('d7_pp', 60, 100), ('d7_pt', 300, 100), ('d7_cat', 560, 100), ('d7_ct', 300, 260)]),
             P('Domaine (Stubs)', [('d7_jeu', 640, 460), ('d7_cf', 820, 460)]),
         ],
         links=[
             lk('real', 'd7_ct', 'd7_pp', 'L', 'B', .5, .5),
             lk('real', 'd7_ct', 'd7_pt', 'T', 'B', .5, .5),
             lk('dep', 'd7_cat', 'd7_ct', 'B', 'R', (600 - 560) / 388, .5, stereo='uses'),
             lk('nav', 'd7_cat', 'd7_jeu', 'B', 'T', (680 - 560) / 388, .5, name='propose', ma='1', mb='0..*'),
             lk('dep', 'd7_cat', 'd7_cf', 'B', 'T', (887 - 560) / 388, .5, stereo='uses'),
             lk('dep', 'd7_ct', 'd7_jeu', 'B', 'L', .5, .5, stereo='uses'),
         ]),
]
