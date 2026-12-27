# Tarification Sonelgaz HTA et moyenne pression

Cette synthèse retranscrit les tableaux du PDF tarifaire fourni avec le projet.
Le document source est disponible [ici](./tarification-sonelgaz-hta.pdf).

## Source, champ et date d’effet

Le PDF cite la décision CREG **D/22-15/CD du 29 décembre 2015** et indique une
prise d’effet des tarifs au **1er janvier 2016**. Pour l’électricité, le champ
HTA du document concerne une alimentation jusqu’à 30 kV et une puissance
maximale de 15 000 kW. Les montants ci-dessous sont hors taxes et le document
les présente comme uniformes sur le territoire.

Ce barème est une référence historique fournie par l’utilisateur ; sa validité
actuelle n’a pas été confirmée. Vérifier la facture et les conditions en vigueur
auprès de Sonelgaz/CREG avant une estimation budgétaire, un contrat ou une
décision d’exploitation.

## Électricité HTA — énergie active

Les prix énergétiques du PDF sont en centimes de dinar algérien (cDA). La
conversion utilisée est **100 cDA = 1 DA = 1 DZD**.

| Tarif | Poste horaire | Tarif du PDF · cDA/kWh | Conversion · DZD/kWh |
|---|---|---:|---:|
| 41 | Pointe | 872,02 | 8,7202 |
| 41 | Pleines | 193,76 | 1,9376 |
| 41 | Nuit | 102,40 | 1,0240 |
| 42 | Pointe | 872,02 | 8,7202 |
| 42 | Hors pointe | 180,64 | 1,8064 |
| 43 | Nuit | 102,40 | 1,0240 |
| 43 | Jour | 428,30 | 4,2830 |
| 44 | Poste unique | 375,62 | 3,7562 |

## Puissance, redevance fixe et réactif

Les coûts de puissance et la redevance fixe sont indiqués en DA, soit DZD.

| Tarif | PMD · DZD/kW/mois | PMA · DZD/kW/mois | Redevance fixe · DZD/mois |
|---|---:|---:|---:|
| 41 | 25,85 | 116,15 | 38 673,35 |
| 42 | 38,70 | 180,58 | 515,65 |
| 43 | 38,70 | 154,56 | 515,65 |
| 44 | 38,70 | 180,58 | 515,65 |

Le PDF indique une référence de réactif égale à 50 % de l’énergie active, un
malus de **45,53 cDA/kVArh** (0,4553 DZD/kVArh) au-delà et un bonus de
**9,11 cDA/kVArh** (0,0911 DZD/kVArh) en deçà. La formule de facture HT est
présentée comme la somme de la redevance fixe, des termes PMD et PMA, de
l’énergie active par poste horaire et de l’ajustement réactif, avant taxes.

Le simulateur Alluro répartit par défaut l’énergie uniformément entre les
postes, uniquement pour fournir un scénario initial. Il faut remplacer cette
hypothèse par les relevés du compteur. La consommation réactive est estimée à
partir du facteur de puissance saisi ; elle ne remplace pas une mesure.

## Gaz moyenne pression

Le PDF comprend également les tarifs de gaz suivants :

| Tarif | DMD · DZD/mois/thermie/h | Énergie · cDA/thermie | Énergie convertie · DZD/thermie | Redevance fixe · DZD/mois |
|---|---:|---:|---:|---:|
| 21 | 12,42 | 20,55 | 0,2055 | 7 882,73 |
| 22 | 3,02 | 42,63 | 0,4263 | 788,23 |

## Limites d’usage

- Les montants sont hors taxes ; cette synthèse ne reconstitue pas une facture
  complète ni les règles de fiscalité.
- La simulation intégrée à Énergie & OpEx est limitée à l’électricité HTA et
  aux tarifs 41 à 44 documentés ci-dessus.
- Les tarifs du document ne doivent pas être présentés comme les tarifs
  actuels sans vérification auprès de Sonelgaz/CREG.
- Les puissances, le cos φ et le profil de consommation de l’interface sont
  des hypothèses modifiables ; utiliser les données du site pour un chiffrage.
