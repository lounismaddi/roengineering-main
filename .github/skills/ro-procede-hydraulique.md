---
name: ro-procede-hydraulique
description: Conception du procédé et de l'hydraulique d'une station d'osmose inverse. À utiliser pour dimensionner membranes, tubes de pression et étages, choisir flux et conversion, calculer pression osmotique, NDP, pompes haute pression et booster, récupération d'énergie, consommation spécifique, conduites, NPSH, coups de bélier, rinçage et CIP.
---
 
# Procédé et hydraulique
 
## Entrées
Lire la note d'eau brute et `hypotheses.md` dans `projet/`. Il faut : débit et qualité du perméat, analyse de conception, températures min/max, conversion admissible, prétraitement retenu. Si une donnée manque, la demander ou l'annoncer comme hypothèse.
 
## Démarche
1. Fixer la conversion `Y = Qp / Qf` et le bilan : `Qc = Qf - Qp`, `Cc = (Qf*Cf - Qp*Cp) / Qc`.
2. Choisir la membrane et le flux moyen J (LMH).
3. Éléments : `N = Qp*1000 / (J * S)` (Qp en m³/h, S en m²). Arrondir les tubes et recalculer J.
4. Répartir en étages (tubes de 6 éléments : 1 étage pour 40-60 %, 2 pour 70-80 %, 3 pour 85-90 %). Eau de mer : en général 1 étage, 35-50 %.
5. Calculer les pressions : `NDP = (Pf - ΔP/2 - Pp) - (β*π_fc - π_p)`, avec `β = exp(0,7*Y_élément)`.
6. Vérifier avec le logiciel de projection du fabricant, à température min et max, membranes neuves et vieillies.
 
## Flux de présélection (LMH)
| Alimentation | Flux |
|---|---|
| Forage, SDI < 3 | 27-34 |
| Surface, SDI < 5 | 20-29 |
| Eaux usées après MF/UF | 17-24 |
| Mer, prise ouverte | 12-17 |
| Mer, forage côtier ou UF | 13-20 |
| Second passage sur perméat | 34-43 |
 
Limites à contrôler (éléments de 8 pouces) : β ≤ 1,2, ΔP d'environ 1 bar par élément et 3,5 bar par tube, débit d'alimentation maximal en tête, débit de concentrat minimal en queue. Les valeurs du fabricant priment.
 
## Pompes et énergie
- Puissance à l'arbre : `P (kW) = Q (m³/h) * ΔP (bar) / (36 * η_pompe)`
- Puissance électrique : `P_el = P / (η_moteur * η_variateur)`
- Consommation spécifique : `SEC = ΣP_el / Qp` (kWh/m³), en précisant le périmètre.
- Dimensionner la pompe HP sur le cas le plus défavorable ; préférer un variateur au vannage.
- Eau de mer : comparer échangeur isobare, turbocompresseur et Pelton (CAPEX, SEC, maintenance).
 
## Conduites et protections
- Vitesses : aspiration 0,6-1,5 m/s, refoulement et concentrat 1,5-3 m/s.
- Pertes de charge : Darcy-Weisbach plus pertes singulières.
- NPSH disponible supérieur au NPSH requis, marge d'au moins 1 m ou 30 %.
- Coup de bélier : `ΔP = ρ*a*Δv` ; définir rampes et vannes lentes.
- Contre-pression perméat : environ 0,3 bar au-dessus de l'alimentation au maximum, arrêt compris.
- Matériaux : super duplex ou équivalent en haute pression eau de mer.
- Prévoir rinçage au perméat, CIP par étage et interlocks de pression, ΔP, conductivité et chlore.
 
## Règles
- Montrer formule, données, résultat et unité.
- Utiliser des scripts pour les calculs répétitifs et vérifier les bilans eau et sel.
- Ne pas présenter un prédimensionnement comme une conception validée.
 
## Livrables (dans `projet/03_conception/`)
1. Note de calcul avec hypothèses et cas étudiés.
2. Bilan de matière et schéma de procédé (PFD), base du PID.
3. Liste des équipements (pompes, membranes, tubes, ERD, réservoirs) et des conduites.
4. Consommation d'énergie et de réactifs, débit de concentrat à rejeter.
5. Données d'interface pour le génie civil, l'électricité et l'automatisme.