# Contenu des 7 diagrammes (transcrit des images d'Arthur). Les positions sont dans spec.py.
# attrs / ops : '-' privé, '+' public ; '$' juste après la visibilité = statique (souligné).
I, E, X = 'Interface', 'enumeration', 'externe'

C = {}
def cl(key, name, stereo=(), attrs=(), ops=(), lits=(), abstract=False):
    C[key] = dict(key=key, name=name, stereo=list(stereo), attrs=list(attrs), ops=list(ops), lits=list(lits), abstract=abstract)

# ---------- 1. Section 1
cl('d1_ev', 'ElementVente', [I], ops=['+getPrix() : Double', '+getTitre() : String'])
cl('d1_jeu', 'Jeu', attrs=['-$SEUIL_ALERTE : Int = 5', '-idJeu : String', '-titre : String', '-description : String',
   '-prix : Double', '-etat : EtatJeu', '-format : FormatJeu', '-ageMinimum : Int', '-nbJoueursMin : Int',
   '-nbJoueursMax : Int', '-nomImage : String', '-quantiteStock : Int', '-dateParution : Date'],
   ops=['+reserver(quantite : Int) : Boolean', '+reapprovisionner(quantite : Int) : Unit',
        '+modifierPrix(nouveauPrix : Double) : Unit', '+estEnRupture() : Boolean', '+getIdJeu() : String',
        '+getTitre() : String', '+getPrix() : Double', '+getEtat() : EtatJeu', '+getFormat() : FormatJeu',
        '+getAgeMinimum() : Int', '+getNbJoueursMin() : Int', '+getNbJoueursMax() : Int',
        '+getQuantiteStock() : Int', '+getDateParution() : Date', '+getCategories() : List<Categorie>'])
cl('d1_pack', 'PackJeux', attrs=['-referencePack : String', '-titrePack : String', '-tauxReduction : Double'],
   ops=['+getPrix() : Double', '+getTitre() : String', '+ajouterElement(element : ElementVente) : Unit',
        '+retirerElement(element : ElementVente) : Unit', '+getElements() : List<ElementVente>'])
cl('d1_soc', 'SocieteJeu', attrs=['-siret : String', '-nom : String'], ops=['+getSiret() : String', '+getNom() : String'])
cl('d1_dist', 'Distinction', attrs=['-idDistinction : String', '-nomPrix : String', '-annee : Int'],
   ops=['+getNomPrix() : String', '+getAnnee() : Int', '+toString() : String'])
cl('d1_cat', 'Categorie', attrs=['-idCategorie : String', '-libelle : String'], ops=['+getLibelle() : String'])
cl('d1_vis', 'Visiteur', attrs=['-consentementCookies : Boolean'],
   ops=['+accepterCookies() : Unit', '+refuserCookies() : Unit', '+getConsentementCookies() : Boolean'])
cl('d1_uti', 'Utilisateur', abstract=True, attrs=['-id : String', '-login : String', '-password : String',
   '-dateInscription : Date', '-consentementRgpd : Boolean'],
   ops=['+seConnecter(login : String, password : String) : Boolean', '+seDeconnecter() : Unit',
        '+getId() : String', '+getLogin() : String'])
cl('d1_cli', 'Client', attrs=['-nom : String', '-prenom : String', '-telephone : String', '-adresseLivraison : String',
   '-pointsFidelite : Int'],
   ops=['+validerPanier() : Commande', '+consulterHistorique() : List<Commande>',
        '+deposerFicheDon(titre : String, etat : EtatDon, complet : Boolean, info : String) : FicheDon',
        '+ajouterPoints(points : Int) : Unit', '+utiliserPoints(points : Int) : Boolean', '+anonymiser() : Unit',
        '+getPointsFidelite() : Int'])
cl('d1_adm', 'Administrateur', ops=['+reapprovisionner(jeu : Jeu, quantite : Int) : Unit',
   '+modifierPrix(jeu : Jeu, prix : Double) : Unit', '+modifierSeuilAlerte(seuil : Int) : Unit',
   '+validerDon(fiche : FicheDon, prixValide : Double) : Unit', '+refuserDon(fiche : FicheDon) : Unit'])
cl('d1_etat', 'EtatJeu', [E], lits=['NEUF', 'OCCASION'])
cl('d1_fmt', 'FormatJeu', [E], lits=['PLATEAU', 'CARTES', 'DES', 'TUILES', 'FIGURINES', 'PIONS_JETONS', 'BOIS'])
cl('d1_edon', 'EtatDon', [E], lits=['EXCELLENT', 'BON', 'MAUVAIS'])
cl('d1_sdon', 'StatutDon', [E], lits=['DEPOSE', 'EN_CONTROLE', 'VALIDE', 'REFUSE'])

# ---------- 2. Section 2
cl('d2_pan', 'Panier', attrs=['-dateCreation : Date', '-montantTotal : Double'],
   ops=['+ajouterElement(element : ElementVente, quantite : Int) : Unit',
        '+modifierQuantite(ligne : LignePanier, quantite : Int) : Unit', '+retirerLigne(ligne : LignePanier) : Unit',
        '+calculerTotal() : Double', '+vider() : Unit', '+getLignes() : List<LignePanier>', '+getMontantTotal() : Double'])
cl('d2_lp', 'LignePanier', attrs=['-quantite : Int', '-prixTotal : Double'],
   ops=['+getSousTotal() : Double', '+getQuantite() : Int', '+getPrixTotal() : Double', '+setQuantite(quantite : Int) : Unit'])
cl('d2_cmd', 'Commande', attrs=['-numero : String', '-dateCommande : Date', '-adresseLivraison : String', '-montantTotal : Double'],
   ops=['+validerPaiement() : Unit', '+expedier() : Unit', '+annuler() : Unit', '+calculerMontantTotal() : Double',
        '+calculerPointsGagnes() : Int', '+appliquerReductionPoints(points : Int) : Double', '+getNumero() : String',
        '+getLignes() : List<LigneCommande>'])
cl('d2_lc', 'LigneCommande', attrs=['-quantite : Int', '-prixUnitaire : Double', '-titreElement : String'],
   ops=['+getSousTotal() : Double', '+getQuantite() : Int', '+getPrixUnitaire() : Double', '+getTitreElement() : String'])
cl('d2_fd', 'FicheDon', attrs=['-idDon : String', '-titreJeu : String', '-etatJeuDon : EtatDon', '-estComplet : Boolean',
   '-informationsComplementaires : String', '-nomImage : String', '-dateDepot : Date', '-statut : StatutDon',
   '-contrepartie : Int'],
   ops=['+changerStatut(statut : StatutDon) : Unit', '+setContrepartie(points : Int) : Unit', '+getEstComplet() : Boolean',
        '+getEtatJeuDon() : EtatDon', '+getContrepartie() : Int'])
cl('d2_ev', 'ElementVente', [I, X]); cl('d2_cli', 'Client', [X]); cl('d2_edon', 'EtatDon', [E, X])
cl('d2_sdon', 'StatutDon', [E, X]); cl('d2_adm', 'Administrateur', [X]); cl('d2_jeu', 'Jeu', [X])

# ---------- 3. Command
cl('d3_apc', 'ActionPanierCommand', [I], ops=['+executer() : Unit', '+annuler() : Unit'])
cl('d3_aj', 'AjouterLigneCommand', attrs=['-quantite : Int'], ops=['+executer() : Unit', '+annuler() : Unit'])
cl('d3_su', 'SupprimerLigneCommand', attrs=['-quantitePrecedente : Int'], ops=['+executer() : Unit', '+annuler() : Unit'])
cl('d3_ev', 'ElementVente', [I, X])
cl('d3_pan', 'Panier', [X], ops=['+executerAction(cmd : ActionPanierCommand) : Unit', '+annulerDerniereAction() : Unit'])

# ---------- 4. Composite
cl('d4_cf', 'CritereFiltre', [I], ops=['+accepte(jeu : Jeu) : Boolean'])
cl('d4_prix', 'CriterePrix', attrs=['-prixMin : Double', '-prixMax : Double'], ops=['+accepte(jeu : Jeu) : Boolean'])
cl('d4_et', 'CritereEt', ops=['+ajouter(critere : CritereFiltre) : Unit', '+retirer(critere : CritereFiltre) : Unit',
   '+accepte(jeu : Jeu) : Boolean'])
cl('d4_fmt', 'CritereFormat', attrs=['-formatRecherche : FormatJeu'], ops=['+accepte(jeu : Jeu) : Boolean'])
cl('d4_th', 'CritereThematique', ops=['+accepte(jeu : Jeu) : Boolean'])
cl('d4_jeu', 'Jeu', [X]); cl('d4_fj', 'FormatJeu', [E, X]); cl('d4_cat', 'Categorie', [X])

# ---------- 5. Observer
cl('d5_al', 'AlerteStockCritique', attrs=['-seuil : Int'], ops=['+mettreAJour(jeu : Jeu) : Unit',
   '+modifierSeuil(seuil : Int) : Unit', '+envoyerNotification(admin : Administrateur, message : String) : Unit'])
cl('d5_obs', 'ObservateurStock', [I], ops=['+mettreAJour(jeu : Jeu) : Unit'])
cl('d5_jeu', 'Jeu', [X], attrs=['-quantiteStock : Int'], ops=['+reserver(quantite : Int) : Boolean',
   '+reapprovisionner(quantite : Int) : Unit', '+ajouterObservateur(o : ObservateurStock) : Unit',
   '+retirerObservateur(o : ObservateurStock) : Unit', '+notifier() : Unit'])
cl('d5_adm', 'Administrateur', [X])

# ---------- 6. Strategy & Factory
cl('d6_sd', 'ServiceDon', ops=['+traiterDon(fiche : FicheDon, val : Administrateur, prix : Double) : Unit',
   '+refuserDon(fiche : FicheDon, val : Administrateur) : Unit'])
cl('d6_fac', 'RecompenseFactory', ops=['+$fabrique(fiche : FicheDon) : StrategieRecompense'])
cl('d6_comp', 'RecompenseDonComplet', ops=['+calculerPoints(fiche : FicheDon, prixValide : Double) : Int'])
cl('d6_inc', 'RecompenseDonIncomplet', ops=['+calculerPoints(fiche : FicheDon, prixValide : Double) : Int'])
cl('d6_str', 'StrategieRecompense', [I], ops=['+calculerPoints(fiche : FicheDon, prixValide : Double) : Int'])
cl('d6_fd', 'FicheDon', [X]); cl('d6_adm', 'Administrateur', [X]); cl('d6_cli', 'Client', [X])

# ---------- 7. Strategy tris
cl('d7_pp', 'TriParPrix', ops=['+comparer(j1 : Jeu, j2 : Jeu) : Int'])
cl('d7_pt', 'TriParTitre', ops=['+comparer(j1 : Jeu, j2 : Jeu) : Int'])
cl('d7_ct', 'CritereTri', [I], ops=['+comparer(j1 : Jeu, j2 : Jeu) : Int'])
cl('d7_cat', 'Catalogue', ops=['+filtrerEtTrier(filtre : CritereFiltre, tri : CritereTri) : List<Jeu>', '+getJeux() : List<Jeu>'])
cl('d7_jeu', 'Jeu', [X]); cl('d7_cf', 'CritereFiltre', [I, X])
