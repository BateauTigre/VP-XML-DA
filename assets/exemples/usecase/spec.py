# Cas d'utilisation — Système E-Commerce de Jeux de Société (Serveur 2)
# usecases : centre (cx, cy) ; actors : coin haut-gauche (x, y), taille 30 x 60.
# liens : 'assoc' (trait simple), 'nav' (flèche vers b), 'gen' (a = parent), 'include' / 'extend' (a → b)


def lk(t, a, b, sa, sb, fa=.5, fb=.5, **kw):
    return dict(t=t, a=a, b=b, sa=sa, sb=sb, fa=fa, fb=fb, **kw)


DIAGRAMS = [dict(
    title="Cas d'utilisation - Système E-Commerce de Jeux de Société",
    system=dict(name='Système E-Commerce de Jeux de Société (Serveur 2)', x=360, y=60, w=1000, h=620),
    actors=[
        dict(key='vis', name='Visiteur', x=60, y=360),
        dict(key='cli', name='Client Authentifié', x=220, y=175),
        dict(key='adm', name='Administrateur', x=220, y=520),
        dict(key='s1', name='Serveur 1 (Catalogue & Stocks BD 1)', x=1420, y=180, stereo=['System']),
    ],
    usecases=[
        dict(key='cat', name='Consultation du catalogue de jeux (avec recherche et filtres)', cx=640, cy=110),
        dict(key='cmd', name='Passage de commande (vers page de paiement)', cx=600, cy=200),
        dict(key='auth', name='Authentification', cx=600, cy=330),
        dict(key='gest', name='Gestion du catalogue et des stocks (alertes et réapprovisionnement)', cx=1100, cy=330),
        dict(key='don', name="Dépôt d'une fiche de don", cx=470, cy=430),
        dict(key='val', name='Validation des dons de jeux (contrôle et attribution contrepartie)', cx=830, cy=430),
        dict(key='pan', name="Gestion du panier d'achat", cx=600, cy=620),
    ],
    links=[
        lk('gen', 'vis', 'cli', 'T', 'L', .7, (200 - 175) / 60),
        lk('gen', 'vis', 'adm', 'L', 'L', (410 - 360) / 60, .5, via=[(50, 410), (50, 550)]),
        lk('nav', 'vis', 'cat', 'T', 'L', .3, .5),
        lk('nav', 'vis', 'pan', 'L', 'L', (395 - 360) / 60, .5, via=[(30, 395), (30, 620)]),
        lk('nav', 'vis', 'auth', 'R', 'B', (400 - 360) / 60, (580 - 537) / 126, via=[(120, 400), (120, 470), (580, 470)]),
        lk('nav', 'cli', 'cmd', 'R', 'L', (200 - 175) / 60, .5),
        lk('nav', 'cli', 'don', 'R', 'L', (220 - 175) / 60, .5, mid=320),
        lk('nav', 'adm', 'gest', 'R', 'B', .5, .5),
        lk('nav', 'adm', 'val', 'R', 'B', .25, .5),
        lk('nav', 'cat', 's1', 'R', 'T', .5, .5),
        lk('nav', 'cmd', 's1', 'R', 'L', .5, (200 - 180) / 60),
        lk('nav', 'gest', 's1', 'R', 'L', .5, (230 - 180) / 60, mid=1325),
        lk('include', 'cmd', 'auth', 'B', 'T'),
        lk('include', 'gest', 'auth', 'L', 'R'),
        lk('include', 'don', 'auth', 'T', 'L'),
        lk('include', 'val', 'auth', 'T', 'B', (650 - 632) / 396, (650 - 537) / 126),
    ],
)]
