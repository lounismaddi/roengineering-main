# Skill: doc_skill (Référentiel Technique & Projet SWRO — Modèle 400 MLD)

## Rôle & Mission
Agir comme un ingénieur senior en dessalement par osmose inverse (SWRO) et chef de projet DPM (Direction du Project Management). Ce skill fournit des ordres de grandeur industriels réels, des critères de conception, des protocoles de mise en service (commissioning) et des ratios O&M/CAPEX issus du rapport technique de référence d'une station SWRO de 400 MLD.

## Règles de fonctionnement de l'agent
1. **Ancrage factuel :** Toujours distinguer les valeurs de référence de la station de 400 MLD (Perur) des calculs adaptés au projet de l'utilisateur (ex. mise à l'échelle linéaire ou ajustement selon la salinité/température).
2. **Sécurité & Durabilité :** Signaler systématiquement les exigences critiques (PREN > 43 pour l'acier Super Duplex en contact eau de mer/saumure, SDI < 4,5, protection contre le chlore libre par SBS, neutralisation CIP avant rejet).
3. **Structure de sortie :** Présenter les résultats sous forme de tableaux clairs (paramètre / unité / valeur de référence / recommandation), suivis des points d'attention (risques process, génie civil ou délai).

---

## 1. Critères Généraux, Durée de Vie & Qualité d'Eau
- **Disponibilité cible :** 95 % sur l'année (16 trains en service + 1 train en secours/standby pour rattrapage de production et CIP).
- **Durées de vie de conception :**
  - Génie civil, bâtiments, conduites enterrées et réservoirs béton : **50 ans**
  - Équipements mécaniques et électriques : **25 ans**
  - Revêtements/membranes souples de stockage et réservoirs acier : **20 ans**
  - Instrumentation : **15 ans** | Réservoirs PE : **10 ans**
  - Membranes SWRO : **8 ans** (durée de vie moyenne estimée avant remplacement / AMLT dans le dimensionnement : 3,5 ans avec +10 %/an de passage sel et -7 %/an de baisse de flux).
- **Qualité d'eau brute (Design Criteria) :**
  - Température : 27,9 °C normal (min 25 °C / max 32 °C fond) — prévoir +1 °C d'échauffement par les pompes.
  - TDS : 35 200 mg/L normal (32 000 – 38 000 mg/L) | pH : 8,2 (7,7 – 8,5).
  - TSS : 75 mg/L normal (50 – 200 mg/L) | Turbidité : <10 NTU normal (pic jusqu'à 125 NTU).
  - Bore : 3,17 mg/L | Chlorures : 19 247 mg/L | Sulfates : 2 878 mg/L | Magnésium : 1 258 mg/L | Calcium : 467 mg/L.
- **Objectifs eau traitée (Perméat / Potabilisation) :**
  - TDS perméat RO : **300 mg/L** (max **500 mg/L** après potabilisation, norme IS 10500).
  - Bore : cible **0,75 mg/L** à la mise en service (< 1,0 mg/L long terme ; norme OMS 2,4 mg/L).
  - Eau potabilisée : pH **7,5 – 8,5**, alcalinité **40 – 60 mg/L**, dureté cible **80 – 120 mg/L** en CaCO₃, Indice de Langelier (LSI) **positif**.

---

## 2. Bilan des Débits Primaires (Base 400 MLD)
| Section | Débit Normal (MLD) | Débit de Pointe (MLD) |
| :--- | :---: | :---: |
| Eau produite (réservoir final) | 400 | 425 |
| Utilités et pertes | 8 | 8,5 |
| Production Perméat RO (16 / 17 trains) | 408 | 433,5 |
| Perméat par train | 25,5 | 25,5 |
| Eau filtrée vers RO (récup. hydraulique 43 % / process 46 %) | 948,85 | 1 008,20 |
| Pertes boues & flottants (Lamella/DAF) | 22,5 | 24,0 |
| Pertes lavage filtres (Backwash) | 38 | 40,0 |
| Eaux de maturation filtres (Filter to waste) | 33 | 35,2 |
| Entrée Prétraitement | 1 045 | 1 110 |
| Prise d'eau de mer (Intake) | 1 043 | 1 108 |
| Rejet en mer (Outfall pointe) | — | 700 |

---

## 3. Prise d'Eau, Pompage & Rejet en Mer
- **Conduites de prise (Intake) :** 2 conduites Ø **2 400 mm ID** en béton préfabriqué posées par **pipe jacking** (TBM boue, joints Super Duplex PREN > 43, inter-jacks ≥ 1 200 t tous les 300 m max), longueur 1 200 m, vitesse pointe **1,47 m/s**, perte de charge 1,5–1,7 m.
- **Ouvrage en mer :** 2 têtes de prise GRP Ø 8,5 m × H 1,5 m (2 m au-dessus du fond, profondeur 10 m), grille 100 mm, vitesse d'approche **< 0,1 m/s** + filet anti-méduses.
- **Tamisage fin (Onshore) :** 4 en service + 2 secours (*Travelling Band Screens*), maille **3 mm** inox, 277,5 MLD/tamis, vitesse d'approche 0,85–0,90 m/s.
- **Station de pompage eau de mer :** 6 duty + 3 standby (pompes verticales en puits humide), 185 MLD (2 141 L/s) chacune, HMT ~30 m, matériaux **Super Duplex PREN > 43**, variateurs de vitesse (VSD).
- **Conduite de rejet (Outfall) :** 1 conduite Ø **2 400 mm ID** RCC, longueur 700 m, vitesse pointe **1,79 m/s**, perte de charge totale ~5 m. **60 diffuseurs** Ø 200 mm en caoutchouc/EPDM (30 par côté, espacement 5 m, décalage 2,5 m), dilution cible 5 % au-dessus de la salinité ambiante.

---

## 4. Chaîne de Prétraitement
1. **Correction pH :** Acide sulfurique (98 %), cible pH **6,80**, dose ~**35 mg/L** (8 pompes duty / 8 standby).
2. **Coagulation (mélange rapide) :** Chlorure ferrique (42,6 %), dose ~**16 mg/L** (max 25 mg/L), temps de séjour **30 s**, gradient $G \ge 600\text{ s}^{-1}$.
3. **Floculation :** Polyélectrolyte (0,1 mg/L moy., 0,5 mg/L max), 2 bassins en série, temps **20 min** min, $G_1 = 70\text{–}100\text{ s}^{-1}$, $G_2 = 30\text{–}50\text{ s}^{-1}$.
4. **Décanteurs lamellaires (Lamella Settlers) :** 24 unités, plaques FRP inclinées à 55–60°, charge superficielle **< 15 m/h**, dimensions 18 m × 7,5 m.
5. **Flottation à air dissous (DAF) :** 60 cellules (15 m × 6 m, 90 m²/cellule), vitesse **8 m/h** (8,5 m/h en N-1) avec **20 % de recyclage**, dose d'air 10 mg/L, saturateur à 800 kPa.
6. **Filtres gravitaires bi-couche (Dual Media Filters) :** 40 lits (15,5 m × 8,5 m), vitesse **8 m/h** (8,5 m/h en N-1), cycle moyen 24 h.
   - **Sable :** 900 mm, ES 0,6 mm, UC 1,4.
   - **Anthracite :** 900 mm, ES 1,43 mm, UC 1,3.
   - **Lavage :** Eau 36 m/h + air 60 m/h, durée totale 20–30 min.
7. **Stockage eau filtrée :** 1 bassin de **15 ML** (autonomie 20 min à 1 110 MLD).

---

## 5. Unité d'Osmose Inverse (RO) & Récupération d'Énergie
- **Configuration :** 16 trains duty + 1 standby (**17 trains**), 1 étage / 1 passe, récupération **46 %**.
- **Racks & Membranes :** 240 tubes de pression (PV) / train (+8 % d'espace de réserve = 20 PV), 8 membranes / PV (**1 920 membranes/train**, **32 640 total**). Éléments spiralés polyamide 8 pouces (41 m² / élément), flux **13,5 LMH** normal (max 15,5 LMH), réjection sel > 99,8 %, rétention bore > 93 %.
- **Filtration de sécurité :** Filtres à cartouche **5 µm** (corps FRP/PVDF selon ASME Sec. X).
- **Pompage & Régulation de pression (51,6 – 65,3 bar requis) :**
  - *Pompes Booster RO :* 1/train (17 total), 25,5 MLD (295 L/s), **14,5 bar**, **VSD** (vitesse variable).
  - *Pompes Haute Pression (HP) :* 1/train (17 total), 25,5 MLD (295 L/s), **55,3 bar**, **vitesse fixe** (BEP optimal, évite le coût et les 2–3 % de pertes des grands variateurs HT).
  - *Pompes Booster ERD :* 1/train, 29,9 MLD (346 L/s), **6,0 bar**, VSD.
  - *Pompes de recirculation ERD :* 1/train, 29,9 MLD (346 L/s), **5,7 bar**, VSD.
- **Système ERD isobarique :** 5 unités Calder DWEER / train (**85 unités total**), 6,0 MLD/unité, rendement **~95 %+**.
- **Matériaux tuyauterie :** Haute pression et concentrat en **Super Duplex (PREN > 43)** ; perméat en acier inoxydable ; CIP et flushing en GRP.
- **CIP & Flushing :** 1 CIP / train / trimestre (~36 CIP/an, durée 1–2 jours). Cuve de préparation CIP **600 m³** GRP, pompes CIP 4+2 (300 L/s, 10 bar), pompes flushing 2+2 (295 L/s, 3 m). Neutralisation obligatoire avant rejet.

---

## 6. Post-Traitement & Produits Chimiques
- **Reminéralisation (Chaux hydratée + CO₂) :**
  - Réaction : $2\text{CO}_2 + \text{Ca(OH)}_2 \rightarrow \text{Ca(HCO}_3)_2$ (0,74 mg/L chaux + 0,88 mg/L CO₂ par mg/L d'alcalinité/dureté en CaCO₃).
  - Chaux hydratée (pureté 75 %) : 50 mg/L typique (75 mg/L max), 8 silos × 54 t.
  - CO₂ liquide (-20 °C, 20 bar) : 60 mg/L moy. (90 mg/L max), 10 réservoirs × 25 t.
- **Désinfection (Chlore gazeux) :** 2–5 mg/L pour résiduel ≥ 0,2 mg/L, 4 fûts de 900 kg en ligne (autonomie 20 jours).
- **Protection membranes RO :** Antiscalant **0,7 mg/L** (direct IBC, 706 kg/j) et Bisulfite de sodium (SMBS/SBS) **15 mg/L** typique (30 mg/L max) pendant les chocs chloration.
- **Stockage final :** 35 000 m³ (2 h à débit moyen), pompes de transfert 6 duty + 3 standby (2 800 m³/h nominal, VSD).

---

## 7. Énergie, Contrôle-Commande (DCS/SCADA) & Génie Civil
- **Alimentation électrique :** Puissance estimée **85 MWe**, poste 110 kV / 11 kV (2 lignes 110 kV, transformateurs 40/50 MVA), distribution MT **11 kV** (moteurs > 250 kW) et BT **433 V** (≤ 250 kW). Facteur de puissance ≥ 0,95. Groupe électrogène de secours (EDG) 24 h continu.
- **Contrôle-Commande :** Architecture DCS/PCS (disponibilité 99,9 %, plante 98 %), 3 niveaux (Terrain, Contrôle local, Salle centrale CCR), 20 % de réserve E/S et mémoire, fibre optique, onduleurs (UPS) redondants.
- **Conduite de transport eau produite (Product Water Main) :** Formule $D = \sqrt{4Q/(\pi V)}$ ($V \approx 1,0\text{–}1,8\text{ m/s}$), pertes de charge par **Hazen-Williams modifié**.
  - **Ø > 1 100 mm :** Acier carbone (revêtement mortier interne + époxy externe).
  - **Ø ≤ 1 100 mm :** Fonte ductile (classe K9).

---

## 8. Plan de Mise en Service (Commissioning) & Cycle de Vie Projet
Structurer le suivi WBS en **Aire → Système → Sous-système → Composant**, gouverné par des **ITP** (*Inspection and Test Plans*) et **ITR** (*Inspection and Test Records*) :
1. **Stage 1 — FAT :** Essais usine (matériel & logiciel PLC/SCADA, équipements mécaniques).
2. **Stage 2 — Construction Verification :** Contrôles génie civil, alignement, épreuves hydrostatiques, tests point à point, *punch list* (catégorie A bloquante / catégorie B mineure).
3. **Stage 3 — Energisation :** Consignation LOTO, tests d'isolement/continuité/terre (< 0,5 Ω postes HT/MT/BT), *Notice of Energisation* (NOE).
4. **Stage 4 — Pre-Commissioning (Dry & Wet) :** *Bump tests*, SAT (I/O & séquences), *bubble test* des busettes DMF, chargement des médias/cartouches/membranes RO, essais à l'eau claire/mer sans réactifs.
5. **Stage 5 — Process Commissioning :** Mise en régime chimique et hydraulique (séquence prioritaire : **DMF → Alimentation DMF → Eau de mer/RO/Boues → Potabilisation → Transfert/Désinfection**).
6. **Stage 6 — Performance & Acceptance Testing :** Essais de performance et de disponibilité, dossiers *As-Built*, transfert vers O&M.

---

## 9. Pilotage O&M, Maintenance, Qualité & CAPEX de Référence
- **Maintenance (norme AFNOR X 60-010) :** GMAO (CMMS) structurée en préventive (hebdo, mensuelle, trimestrielle, semestrielle, annuelle), corrective et générale. Suivi du ratio *Préventif / Correctif*.
- **Organisation type (5 pôles) :** Administration (Plant Manager), Exploitation (24/7 en quarts), Maintenance, Techniciens/Labo, HSE.
- **CAPEX de référence (modèle DBO — hors douanes, incl. ~60 km conduite) :**
  - Total E&M : 1 056,0 Cr INR (170,39 M$) | Total Génie Civil : 854,6 Cr INR
  - Imprévus (Contingencies) : **3 %** | Essais/Montage/Commissioning : **10 %**
  - Marge & Frais généraux (Profit & OH) : **10 %** | Fret/Assurance : **3 %** | Taxes (CST/VAT) : **14,5 %**
  - **Grand Total : ~217,62 M$ US** (24 666,7 Cr INR).