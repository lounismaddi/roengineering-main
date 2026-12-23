---
name: ro-faisabilite
description: "Étude de faisabilité d'un projet d'osmose inverse : besoin en eau, source, site, variantes, CAPEX, OPEX, coût du m3. À utiliser avant la conception ou pour comparer des options."
---

# Faisabilite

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
