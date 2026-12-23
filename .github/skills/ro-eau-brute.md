---
name: ro-eau-brute
description: Caractérisation de l'eau d'alimentation et prétraitement pour l'osmose inverse. À utiliser pour vérifier une analyse d'eau (forage, surface, mer, eau usée traitée), établir un plan d'échantillonnage, évaluer l'entartrage, le colmatage et le biofouling, fixer le taux de conversion admissible et choisir le prétraitement et les réactifs.
---
 
# Eau brute et prétraitement
 
## Données à exiger
- Ions : Ca, Mg, Na, K, Ba, Sr, NH4, HCO3, CO3, SO4, Cl, F, NO3, PO4, SiO2, B.
- Physico-chimie : pH et température sur site, TDS, conductivité, turbidité, MES, COT, SDI15.
- Colmatants : Fe, Mn, Al, H2S, huiles, chlore, algues et bactéries.
- Métadonnées : source, point et date de prélèvement, laboratoire, méthode.
 
Signaler chaque paramètre manquant. Ne jamais compléter une analyse par des valeurs inventées.
 
## Plan d'échantillonnage
Couvrir les saisons et les conditions extrêmes (crues, pompage prolongé d'un forage, tempêtes et proliférations d'algues en mer). Une seule analyse ne suffit pas pour figer la conception.
 
## Contrôle de l'analyse
1. Balance ionique : `écart % = 100 * (Σcations - Σanions) / (Σcations + Σanions)`, en meq/L. Au-delà de 5 %, demander une vérification.
2. Comparer le TDS mesuré à la somme des ions.
3. Vérifier la cohérence avec la conductivité.
4. Ne pas équilibrer artificiellement sans le signaler.
 
## Entartrage (à calculer sur le concentrat)
- Facteur de concentration : `CF = 1 / (1 - Y)`
- LSI, eaux saumâtres : `LSI = pH - pHs`, `pHs = 9,3 + A + B - C - D`
  - `A = (log10(TDS) - 1) / 10`
  - `B = -13,12 * log10(T + 273) + 34,55`
  - `C = log10(Ca en mg/L CaCO3) - 0,4`
  - `D = log10(alcalinité en mg/L CaCO3)`
- TDS élevé (au-delà d'environ 10 000 mg/L) : utiliser le S&DSI.
- CaSO4, BaSO4, SrSO4, CaF2 : comparer le produit ionique au Ksp corrigé de la force ionique.
- Silice : repère d'environ 120 mg/L à 25 °C sans inhibiteur ; dépend de la température et du pH.
 
Donner le taux de conversion maximal et le sel limitant. Les seuils avec antiscalant viennent de son fournisseur.
 
## Choix du prétraitement
 
| Problème | Traitement à étudier |
|---|---|
| Sable, grosses particules | Dégrillage, dessableur, hydrocyclone |
| Turbidité, SDI élevé | Coagulation, filtration sur média, UF |
| Algues, matières organiques | DAF, UF, charbon actif |
| Fer, manganèse | Maintien en anoxie, ou oxydation puis filtration |
| H2S | Exclusion d'air ou dégazage, puis filtration |
| Entartrage | Antiscalant, acide, adoucissement, conversion réduite |
| Chlore | Métabisulfite de sodium ou charbon actif, contrôle ORP |
| Biofouling | Désinfection amont, déchloration, biocide compatible |
 
Toujours prévoir des filtres à cartouche (environ 5 µm) avant la pompe haute pression.
 
## Objectifs à l'entrée des membranes
SDI15 < 5 (viser < 3), turbidité < 1 NTU, Fe < 0,05 mg/L, pas de chlore libre mesurable. Vérifier les limites du fabricant de membranes.
 
## Essais pilotes
Les recommander pour une eau de surface, de mer à prise ouverte, une eau usée ou une qualité très variable.
 
## Livrables
1. Tableau d'analyse validé avec min, moyenne, max et cas de conception.
2. Note d'entartrage et de colmatage avec conversion admissible.
3. Comparaison d'au moins deux filières de prétraitement et recommandation.
4. Liste des réactifs, des rejets (lavages, boues) et des essais restants.
 
Enregistrer les données dans `projet/01_donnees/`, les notes dans `projet/02_etudes/`, et mettre à jour `hypotheses.md` et `risques.md` dans `projet/00_pilotage/`.