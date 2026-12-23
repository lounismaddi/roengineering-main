# Base de présélection pour les projets d’osmose inverse

Cette note sert de référence de présélection à l’analyse Gemini de
l’application. Elle ne constitue ni une norme, ni une garantie de performance,
ni une spécification de fabricant. Les plages ci-dessous sont indicatives et
doivent être vérifiées sur les données du projet et les documents actuels du
fabricant.

## Données d’entrée à confirmer

Avant une conception, réunir le débit et la qualité de perméat visés, une
analyse ionique complète, le TDS, le pH, la plage de température, la source
d’eau, le prétraitement, SDI15, turbidité, fer, manganèse, silice, COT et
chlore libre. Confirmer aussi les limites de rejet, l’altitude, les contraintes
électriques et matériaux, les coûts énergétiques et les données de membrane et
de pompe. Pour l’eau de mer, examiner le bore et la qualité de perméat requise.

Si une de ces données manque, la signaler; ne pas en inventer la valeur.

## Bilans et présélection

- Récupération : `Y = Qp / Qf`.
- Débit de concentrat : `Qc = Qf - Qp`.
- Bilan TDS simplifié : `Cc = (Qf × Cf - Qp × Cp) / Qc`.
- Nombre indicatif d’éléments : `Ne = ceil(Qp × 1 000 / (J × Aélément))`.
- Nombre arithmétique de tubes : `Nt = ceil(Ne / éléments_par_tube)`.
- Puissance d’arbre de la pompe : `P = Q × ΔP / (36 × ηpompe)`.
- Puissance électrique : `Pel = P / (ηmoteur × ηvariateur)`.
- Énergie spécifique : `SEC = Pel / Qp`.

Les débits sont en m³/h, les concentrations en mg/L, le flux en LMH, la
surface active en m², la pression différentielle en bar, la puissance en kW et
la SEC en kWh/m³. Un bilan de sel exige des TDS d’alimentation et de perméat.
Un résultat de pression osmotique idéale n’est pas une NDP. La pression de
pompe saisie n’est pas une pression de service qualifiée.

## Plages de flux indicatives pour éléments spiralés de 8 pouces

| Source / prétraitement | Flux moyen indicatif |
|---|---:|
| Perméat RO (second passage) | 34–43 LMH |
| Eau souterraine, SDI < 3 | 27–34 LMH |
| Eau de surface, SDI < 3 | 22–29 LMH |
| Eau de surface, SDI < 5 | 20–25 LMH |
| Effluent tertiaire après MF/UF | 17–24 LMH |
| Eau de mer, prise protégée ou UF | 13–20 LMH |
| Eau de mer, prise ouverte et prétraitement conventionnel | 12–17 LMH |

Ces plages sont des repères de dépistage, pas des critères automatiques de
choix. La source, l’encrassement, la température, la membrane et les limites
du fabricant gouvernent le flux final.

## Récupération et configuration

Des configurations mono- ou multi-étages ne peuvent pas être déterminées à
partir du seul débit ou du nombre total d’éléments. Le choix dépend notamment
de la composition de l’eau, des limites de concentration, des pertes de
charge, des débits par élément, de la membrane et du rejet. Toute configuration
proposée sans ces contrôles doit être marquée comme une option à étudier, pas
comme un dimensionnement final.

## Pompe, énergie et vérifications à faire

La puissance issue du calculateur est une estimation de présélection. Elle ne
vérifie pas la courbe de pompe, le NPSH, les transitoires, les pertes du réseau,
un dispositif de récupération d’énergie (ERD), le prétraitement ni les
auxiliaires. La SEC du calculateur couvre uniquement la pompe haute pression
estimée.

Confirmer les bilans d’eau et de sel, la NDP et la projection élément par
élément, les flux de tête et débits de concentrat, les pertes de charge, les
risques d’entartrage, les conditions de nettoyage, les matériaux, les
interverrouillages et les limites fabricant. Pour le dimensionnement final,
utiliser des données constructeur à jour et un logiciel de projection
approprié, puis faire valider les résultats par un ingénieur.

## Provenance

Note de synthèse interne basée sur les principes et repères du dépôt dans
`.github/skills/roenginskill/SKILL.md`, les équations de
`ro_calculator/calculations.py` et les limites affichées sur la page du
calculateur. Vérifier les références de fabricant applicables au projet avant
toute décision de conception.
