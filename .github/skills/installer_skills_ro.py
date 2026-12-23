"""Crée les 9 skills ro-* restantes dans .github/skills/ (à lancer à la racine du projet)."""
from pathlib import Path

SKILLS = {}

SKILLS["ro-faisabilite"] = ("Étude de faisabilité d'un projet d'osmose inverse : besoin en eau, source, site, variantes, CAPEX, OPEX, coût du m3. À utiliser avant la conception ou pour comparer des options.", """
## Démarche
1. Établir le besoin : population ou usage, débit moyen et de pointe, horizon, qualité visée.
2. Comparer les sources et les solutions sans osmose inverse.
3. Évaluer les sites : accès, foncier, énergie, rejet du concentrat, risques naturels.
4. Étudier au moins deux variantes techniques.
5. Estimer CAPEX et OPEX avec source, date, devise et marge d'incertitude.
6. Coût de l'eau : `(CAPEX*CRF + OPEX annuel) / volume annuel`, `CRF = i(1+i)^n / ((1+i)^n - 1)`.
7. Tester la sensibilité : prix de l'énergie, taux d'utilisation, taux d'actualisation.

## Livrable
Rapport dans `projet/02_etudes/` avec recommandation : lancer, approfondir ou abandonner.
""")

SKILLS["ro-ouvrages-genie-civil"] = ("Ouvrages et génie civil d'une station d'osmose inverse : prise d'eau, forages, bâches, bâtiment, fondations, réseaux, rejet du concentrat. À utiliser pour l'implantation, les plans et les métrés.", """
## Démarche
1. Réunir topographie, géotechnique, niveaux d'eau, séismicité, crues, agressivité du sol et de l'eau.
2. Définir prise d'eau ou forages, bâches, bâtiment, aires de réactifs et rejet.
3. Dimensionner les volumes (autonomie, temps de contact, CIP, rinçage).
4. Implanter : accès, levage, remplacement des membranes, rétention des réactifs, extensions.
5. Choisir des matériaux et bétons résistant à la corrosion.

## Limites
Les calculs de structure sont un prédimensionnement ; un ingénieur habilité doit les vérifier et les signer. Demander les codes de calcul applicables.

## Livrables (`projet/03_conception/`)
Plan d'implantation, notes de calcul, liste des ouvrages, métrés.
""")

SKILLS["ro-electricite-automatisme"] = ("Électricité, instrumentation et automatisme d'une station d'osmose inverse : bilan de puissance, variateurs, PID, liste d'entrées/sorties, analyse fonctionnelle, interlocks, SCADA et cybersécurité.", """
## Démarche
1. Bilan de puissance : installée, appelée, secours, facteur de puissance, harmoniques.
2. Définir alimentation, transformateur, tableaux, variateurs, mise à la terre.
3. Instruments : débit, pression, ΔP, conductivité, pH, ORP, température, niveau.
4. Rédiger l'analyse fonctionnelle : démarrage, arrêt, rinçage, CIP, modes dégradés.
5. Établir la matrice causes-effets et la liste des entrées/sorties.
6. Définir SCADA, alarmes, historisation, droits d'accès et sauvegardes.

## Règles
Sécurités critiques indépendantes du SCADA. Aucune modification d'automate en service sans accord écrit. Plans électriques à valider par un ingénieur habilité.
""")

SKILLS["ro-environnement-conformite"] = ("Environnement et conformité d'un projet d'osmose inverse : étude d'impact, rejet du concentrat, réactifs, qualité de l'eau produite, autorisations, santé et sécurité.", """
## Démarche
1. Demander le pays, la région et l'usage de l'eau.
2. Recenser les textes à partir de sources officielles, avec référence et date de consultation.
3. Évaluer les impacts : prélèvement, concentrat, boues, produits de nettoyage, bruit, énergie.
4. Comparer les options de rejet et leur dilution.
5. Définir la reminéralisation, la désinfection et le plan de contrôle de l'eau.
6. Établir le registre des autorisations : autorité, pièces, délai, statut.

## Règles
Ne jamais citer une norme ou un seuil de mémoire comme certain. Faire confirmer par l'autorité ou un juriste.
""")

SKILLS["ro-appels-offres"] = ("Achats et appels d'offres d'un projet d'osmose inverse : allotissement, cahier des charges, métrés, critères, comparaison technique et financière des offres.", """
## Démarche
1. Proposer le mode de passation et l'allotissement selon les règles du maître d'ouvrage.
2. Rédiger CCTP, bordereau des prix, limites de fourniture et garanties (débit, qualité, SEC, conversion).
3. Fixer les critères et leur pondération avant l'ouverture des offres.
4. Comparer conformité, écarts, coût sur le cycle de vie et délais.
5. Préparer les questions de clarification.

## Règles
Traiter les soumissionnaires équitablement, protéger la confidentialité, ne pas orienter vers une marque. La décision d'attribution reste humaine.
""")

SKILLS["ro-supervision-travaux"] = ("Supervision de chantier d'une station d'osmose inverse : avancement, contrôle qualité, réunions, non-conformités, modifications et sécurité. À utiliser pendant la réalisation.", """
## Démarche
1. Vérifier les plans et soumissions approuvés avant exécution.
2. Établir le plan de contrôle avec points d'arrêt : ferraillage, béton, soudures, épreuves de pression, câblage.
3. Comparer l'avancement réel au planning.
4. Tenir journal, comptes rendus et registre des non-conformités (cause, action, responsable, clôture).
5. Analyser chaque modification : technique, coût, délai.

## Règles
Se baser sur des preuves (photos datées, PV, certificats). Ne pas déclarer un contrôle réussi sans preuve. Danger immédiat : alerter et demander l'arrêt de la tâche au responsable.
""")

SKILLS["ro-mise-en-service"] = ("Mise en service et réception d'une station d'osmose inverse : précommissioning, essais à sec et en eau, chargement des membranes, performances garanties, réserves.", """
## Démarche
1. Vérifier achèvement mécanique, électrique et automatisme.
2. Rincer les conduites, éprouver, tester les boucles, les alarmes et les interlocks.
3. Valider le prétraitement (SDI, chlore) AVANT de charger les membranes.
4. Démarrer progressivement et relever les valeurs de référence.
5. Normaliser les performances et les comparer aux garanties.
6. Établir PV d'essais, liste des réserves, DOE, manuels et formation.

## Règles
Aucune mise en eau des membranes sans critères remplis. Procédures de consignation obligatoires.
""")

SKILLS["ro-exploitation-maintenance"] = ("Exploitation et maintenance d'une station d'osmose inverse : suivi normalisé, diagnostic de pannes, nettoyage CIP, maintenance préventive, pièces et coûts.", """
## Démarche
1. Suivre débits, pressions, ΔP, conductivités, SDI, chlore, énergie et réactifs.
2. Normaliser (ASTM D4516) et comparer à la référence de mise en service.
3. Nettoyer vers 10 % de perte de débit, 5-10 % de hausse du passage de sel ou 10-15 % de ΔP.
4. Diagnostiquer par étage : encrassement en tête, tartre en queue, oxydation ou fuite.
5. Planifier la maintenance préventive et le stock critique.

## Règles
Procédure CIP et produits conformes au fabricant de membranes. Ne jamais contourner une sécurité.
""")

SKILLS["ro-gestion-projet"] = ("Gestion d'un projet d'osmose inverse : planning, budget, risques, décisions, comptes rendus et rapports d'avancement.", """
## Démarche
1. Découper le projet en lots et tâches avec responsables et dépendances.
2. Tenir le planning et le chemin critique.
3. Suivre budget : prévu, engagé, payé, reste à faire.
4. Coter les risques (probabilité x impact) et fixer une action.
5. Produire un rapport périodique : faits, écarts, décisions attendues.

## Règles
Mettre à jour `projet/00_pilotage/`. N'envoyer aucun message et n'engager aucune dépense sans accord.
""")

for nom, (description, corps) in SKILLS.items():
    fichier = Path(".github/skills") / nom / "SKILL.md"
    if fichier.exists():
        print(f"Ignoré (existe déjà) : {fichier}")
        continue
    fichier.parent.mkdir(parents=True, exist_ok=True)
    titre = nom.removeprefix("ro-").replace("-", " ").capitalize()
    texte = f'---\nname: {nom}\ndescription: "{description}"\n---\n\n# {titre}\n{corps}'
    fichier.write_text(texte, encoding="utf-8")
    print(f"Créé : {fichier}")