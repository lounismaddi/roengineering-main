# Alluro Hydraulics Engineering

Plateforme Streamlit centrale en français pour les outils RO, l’hydraulique et
le pilotage EPC. Le site Django historique est conservé pendant la transition;
les modules de calcul RO, la maquette 3D d’un skid RO, le planning P6, l’EVM et
la méthodologie sont désormais accessibles depuis la navigation Streamlit.

Les coordonnées publiques sont centralisées dans `config/company.py`. Le
formulaire de contact est désactivé par défaut; l’e-mail et le téléphone restent
affichés comme moyens de contact. Le calculateur est une estimation indicative,
à valider par un ingénieur.

## Démarrer la plateforme centrale

Prérequis : Python 3.12 ou plus récent.

```bash
python -m venv .venv
python -m pip install -r requirements.txt
streamlit run app.py
```

Ouvrez ensuite <http://127.0.0.1:8501/>. Tous les modules sont accessibles
depuis la barre latérale et la page d’accueil.

Les entrées restent dans la session navigateur. Il n’y a pas encore de dossier
projet commun, de sauvegarde centralisée ou de partage de résultats entre
modules. Les versions Django sont maintenues temporairement et restent
disponibles séparément pendant la migration.

## Démarrer le site Django historique

Prérequis : Python 3.12 ou plus récent.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Générez une clé Django puis copiez-la dans `DJANGO_SECRET_KEY` de `.env` :

```bash
python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
```

Lancez les contrôles, tests et serveur local :

```bash
python manage.py migrate
python manage.py check
python manage.py test
python manage.py runserver
```

Ouvrez ensuite <http://127.0.0.1:8000/>.

Ne publiez jamais `.env`. GitHub Pages ne peut pas exécuter Django; une
publication en ligne de l’application nécessitera un hébergeur Python.

## Modules Streamlit et limites

La navigation centrale inclut l’osmose inverse, le calculateur RO, la simulation
3D, le planning P6, le tableau de bord et simulateur EVM, les analyses de
qualité d’eau et de prétraitement, l’énergie ERD, les risques/HSE, les achats
FAT/SAT, le calculateur hydraulique et la méthodologie. Les calculs déterministes
sont isolés dans `modules/` ou réutilisent les moteurs RO, EVM et P6 existants;
les vues sont dans `streamlit_pages/`. `modules/pdf_export.py` génère les fiches
et synthèses PDF.

Le planning Streamlit construit un brouillon générique séquentiel et un export
XER sans appel à Gemini. Le champ « Project ID P6 » est exporté dans
`PROJECT.proj_short_name`; choisissez un identifiant disponible dans Primavera.
Les identifiants numériques internes sont générés séparément. Le Project ID ne
garantit pas à lui seul l’import : vérifier la version XER, les journaux et les
contraintes de la base P6 en cas de rejet. Les pages Streamlit n’ont pas
d’authentification ni de stockage multi-utilisateur. Les valeurs initiales sont
des exemples de démonstration modifiables. Les calculs de qualité d’eau, énergie,
pertes de charge, risques et échéancier sont des présélections : confirmer les
seuils applicables, la chimie, les données constructeur et les critères du
projet avant toute décision. Les formulaires Services, Contact et À propos
restent uniquement sur le site Django historique pour l’instant.

Tous les coûts et tarifs affichés par les calculateurs et modules EVM sont en
DZD. Le taux indicatif fourni, `1 EUR ≈ 150 DZD`, sert uniquement à convertir
les valeurs de démonstration préremplies; les montants de projet saisis doivent
déjà être en DZD. Ce taux n’est pas une cotation de marché et doit être confirmé
avec sa source et sa date pour tout chiffrage réel.

La page **Taux de change** convertit USD/EUR/DZD à partir des observations de
référence Frankfurter v2 et trace l’historique de la paire sélectionnée. Les
taux ne sont pas intrajournaliers ; la source, la date d’observation et la
limite d’usage sont affichées dans l’interface et précisées dans
[`currency-rates.md`](static/docs/references/currency-rates.md).

La page **Énergie & OpEx** comprend une simulation de facture électrique
Sonelgaz HTA selon les tarifs 41 à 44 du document fourni. Le barème cité est
effectif au 1er janvier 2016, hors taxes, et sa validité actuelle doit être
confirmée avant usage contractuel. La synthèse et le PDF source figurent dans
[`sonelgaz-hta-tariffs.md`](static/docs/references/sonelgaz-hta-tariffs.md).

## Configuration du formulaire de contact

Le formulaire ne transmet ni ne stocke de demande tant que
`CONTACT_FORM_ENABLED=False`. Pour préparer l’envoi, configurez dans `.env` les
paramètres du fournisseur SMTP (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`,
`EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` ou `EMAIL_USE_SSL`) et une adresse
expéditrice autorisée dans `DEFAULT_FROM_EMAIL`. Gardez tout identifiant ou mot
de passe SMTP uniquement dans `.env`; ne les ajoutez jamais au dépôt.

Testez d’abord la connexion en envoyant un e-mail de vérification à l’adresse de
contact :

```bash
python manage.py shell -c "from config.company import COMPANY_CONTACT; from django.conf import settings; from django.core.mail import send_mail; print(send_mail('Test SMTP Alluro', 'Vérification de la configuration SMTP.', settings.DEFAULT_FROM_EMAIL, [COMPANY_CONTACT['email']], fail_silently=False))"
```

Le résultat doit être `1` et le message doit arriver à destination. Si le test
échoue, laissez le formulaire désactivé et corrigez la configuration. Après
confirmation de la réception, définissez `CONTACT_FORM_ENABLED=True` dans `.env`
puis redémarrez Django. L’application exige le backend SMTP Django, un hôte, un
port, une adresse expéditrice, un mode TLS ou SSL et des identifiants complets
ou tous deux absents.

Le formulaire applique une validation serveur, le jeton CSRF, un champ
honeypot et une limite de cinq tentatives par adresse réseau sur une heure. La
limite utilise le cache local Django par défaut; pour plusieurs processus ou
instances, configurez un cache partagé avant le déploiement. Une erreur SMTP
est signalée sans afficher de confirmation de succès.

## Simulation 3D et planning Primavera P6

Les pages sont accessibles à `/planning/simulation-3d/` et `/planning/`.
Après un calcul valide, le lien « Voir ces résultats dans la simulation 3D »
ouvre la maquette avec les débits, la récupération, le nombre d’éléments et
les estimations de puissance et d’énergie correspondants. Le résultat est
signé côté serveur et son lien expire après 24 heures. Les chiffres sont
affichés à côté du modèle; ils ne modifient pas sa géométrie ni l’animation
des flux. La scène reste illustrative et ne réalise aucun calcul hydraulique
ni dimensionnement.

Le planning en six phases est une estimation générée par Gemini. Les dates,
durées et rôles génériques doivent être vérifiés par l’équipe projet. Au clic
sur le bouton de génération, les informations de projet saisies sont envoyées
à l’API Google Gemini; n’y saisissez aucune information confidentielle. Gemini
retourne une proposition structurée, puis l’application construit le fichier
XER localement. La génération du planning Django reste désactivée par défaut
et la clé reste côté serveur.

La page Planning permet aussi de demander à Gemini une analyse préliminaire,
des recommandations et des pistes de pré-dimensionnement. Depuis le résultat
du calculateur, le lien « Analyser ce cas avec Gemini » joint les entrées et
résultats à la demande au moyen d’un jeton lié à la session, valable 24 heures;
les valeurs ne sont pas exposées dans l’URL. Les analyses de l’eau et le
contexte saisi sont transmis à Google Gemini lorsque l’utilisateur lance cette
action. Les références autorisées sont listées dans
`static/docs/references/ro-screening-basis.md`, également accessible depuis la
page Planning. Les recommandations ne remplacent ni les données constructeur
actuelles, ni une projection spécialisée, ni la validation d’un ingénieur.

Pour l’activer, configurez dans `.env` une clé API Gemini et activez
explicitement la fonction :

```dotenv
GEMINI_API_KEY=...
GEMINI_MODEL=gemini-3.8-flash
GEMINI_PLANNING_ENABLED=True
```

Vérifiez les conditions d’utilisation et la facturation Google avant
l’activation. La génération est limitée à trois appels par adresse réseau et
par heure; le cache local doit être remplacé par un cache partagé si plusieurs
instances sont déployées. L’aperçu signé du planning expire après 15 minutes.
Les ressources sont des rôles génériques sans coûts, et les charges peuvent
être surallouées. Revérifiez calendriers, relations, charges et dates dans P6.
L’export annonce le format XER 22.12; un import réel dans Primavera P6 22.12
reste à valider avant tout usage de production.

La barre d’application Streamlit propose aussi « Ask IA » depuis chaque
rubrique. Le mode Ask répond à une question; « Build with IA » prépare un
brouillon structuré de livrable ou de plan de travail. L’appel est déclenché
uniquement après l’envoi explicite. Le nom du module actif, la demande et les
six derniers messages au maximum sont transmis à Google Gemini; les champs des
calculateurs ne sont pas joints automatiquement. N’envoyez aucune donnée
confidentielle. Les réponses restent dans la session et sont limitées à trois
demandes par heure et par session. Elles ne constituent ni un dimensionnement
validé ni du code exécutable.

Pour l’application Streamlit locale, configurez `GEMINI_API_KEY` et, si besoin,
`GEMINI_MODEL` dans `.env`. Sur Streamlit Community Cloud, définissez ces mêmes
valeurs dans les secrets de l’application :

```toml
GEMINI_API_KEY = "votre-cle-api"
GEMINI_MODEL = "gemini-3.8-flash"
```

Le secret n’est jamais affiché dans l’interface. Sans clé, le panneau reste
consultable mais l’envoi est désactivé.

## Calculateur RO et rapport PDF

Le calculateur accepte maintenant des données de contexte sur l’eau brute
(température, pH, SDI15, turbidité, origine, prétraitement, fer, manganèse,
bore, COT, chlore libre et alcalinité), un TDS d’alimentation indépendant et
une analyse des principaux ions. Le contrôle ionique et l’estimation idéale de
pression osmotique ne sont calculés que si toutes les espèces demandées et la
température de calcul sont fournies. Ils n’incluent ni correction d’activité,
ni spéciation, ni projection membranaire.

Le nombre de tubes sous pression est un simple arrondi à partir du nombre
d’éléments estimé et du nombre d’éléments par tube saisi par l’utilisateur.
Aucun étagement ni équilibrage hydraulique n’est déduit. Le rapport PDF inclut
les entrées, résultats, équations et limites; ses données sont conservées dans
la session Django du navigateur d’origine, pendant au plus 24 heures. Le lien
ne transporte pas l’analyse d’eau en clair et ne constitue pas un archivage de
cas. Les liens ne sont pas partageables entre navigateurs.

Ces ajouts ne remplacent pas une projection élément par élément, la vérification
des sursaturations, le choix validé de membrane, l’analyse des pertes de charge,
les courbes et le NPSH des pompes, un ERD ou le bilan énergétique complet. Les
valeurs restent indicatives et doivent être validées par un ingénieur avec les
données constructeur actuelles.

## Pilotage EVM et méthodologie

Les pages sont accessibles à `/pilotage/evm/` et `/methodologie-limites/`.
Le formulaire EVM calcule `SPI = EV / PV`, `CPI = EV / AC`, `SV = EV - PV` et
`CV = EV - AC` à partir de valeurs cumulées saisies en DZD. L’unité est fixée
dans le formulaire; les saisies et résultats monétaires sont en DZD. L’utilisateur
saisit les seuils d’alerte et de cible qui régissent
les états rouge, orange et vert; aucune limite de couleur n’est imposée ou
enregistrée par défaut. Les données restent dans la requête et ne sont pas
archivées. Un indicateur EVM peut alimenter le suivi KRI, mais ne calcule pas
automatiquement un score P×G, un risque résiduel ou le chemin critique P6.

La page Méthodologie explique les calculs, les limites et l’architecture
actuelle. Les fichiers `.github/skills/` sont des documents de référence pour
un agent ou un opérateur; ils ne sont pas exécutés automatiquement par le site.
Gemini sert aux fonctions génératives activées explicitement. Les calculs du
module RO restent déterministes et séparés de ces propositions.

Les modules de benchmarking, d’étude de sensibilité (température, TDS,
passage en sel et bore), d’énergie/carbone avec ERD, de scénario chiffré de
mitigation et de liaison des risques aux activités P6 ne sont pas encore
validés. Leur réalisation attend des références vérifiables : cas d’étude et
conditions de conception, données membrane et projections, rendement/ fuite
ERD, tarif et facteur d’émission électrique, efficacité documentée des
mitigations et correspondance du planning/risques du projet. Aucun chiffre
démonstratif n’est à traiter comme résultat de conception avant cette validation.

## Préparation des sources et archives

Les skills métier sont regroupés sous `.github/skills/`; les dossiers qui
étaient sous `.github/skills/.github/skills/` ont été remis à plat. Le
`.gitignore` exclut déjà `.env` et `.venv/` tout en conservant
`.env.example`. Pour créer une archive de soutenance, exclure explicitement
`.env`, `.venv/`, `db.sqlite3`, les caches et les fichiers de développement;
ne jamais inclure de secret. Le dépôt de travail ne contenait pas d’archive ZIP
à nettoyer.

## Préparation de la production

Le développement local utilise SQLite et un cache mémoire. La configuration
refuse maintenant de démarrer en mode production (`DJANGO_DEBUG=False`) sans
hôtes autorisés, PostgreSQL (`DATABASE_URL`) et Redis (`DJANGO_CACHE_URL`).
Exemple de forme, à remplacer par les valeurs du fournisseur d’hébergement :

```dotenv
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=www.exemple.tld
DJANGO_CSRF_TRUSTED_ORIGINS=https://www.exemple.tld
DATABASE_URL=postgresql://utilisateur:mot-de-passe@hote:5432/base
DJANGO_CACHE_URL=redis://hote-redis:6379/0
DJANGO_SECURE_SSL_REDIRECT=True
DJANGO_SESSION_COOKIE_SECURE=True
DJANGO_CSRF_COOKIE_SECURE=True
DJANGO_SECURE_HSTS_SECONDS=0
```

Ne copiez pas des identifiants fictifs ou réels dans le dépôt. Utilisez le
gestionnaire de secrets de l’hébergeur et le mode TLS documenté par le
fournisseur PostgreSQL/Redis. Activez HSTS seulement après avoir confirmé le
HTTPS sur toutes les routes et sous-domaines concernés; définissez ensuite
une durée adaptée. `DJANGO_TRUST_X_FORWARDED_PROTO=True` est réservé aux
déploiements derrière un proxy de confiance qui remplace lui-même l’en-tête
`X-Forwarded-Proto`.

Avant le lancement, exécutez les migrations, `python manage.py check --deploy`
et les tests; configurez `collectstatic`, une stratégie de sauvegarde et la
livraison SMTP. Vérifiez ensuite un e-mail reçu, une génération réelle Gemini
sans données confidentielles et l’import du XER dans Primavera P6 22.12.
Ces vérifications auprès des fournisseurs et logiciels ne peuvent pas être
effectuées par les tests automatisés du dépôt.

La dépendance Three.js est embarquée dans `static/vendor/`; npm n’est pas
nécessaire pour lancer l’application. Après toute modification, vérifiez
l’application et ses tests avec les commandes de démarrage ci-dessus.

## Démo publique sur Render

Le dépôt contient un Blueprint Render dans `render.yaml`. Pour créer la démo :

1. Poussez la branche `main` sur GitHub.
2. Dans Render, choisissez **New > Blueprint**, connectez le dépôt et confirmez
   la lecture de `render.yaml`.
3. Vérifiez que les trois ressources gratuites sont créées dans la région de
   Francfort, puis lancez le déploiement.

Le Blueprint construit les fichiers statiques, applique les migrations, génère
une `DJANGO_SECRET_KEY` côté Render et lance Django avec Gunicorn. Le site sera
accessible à l’adresse Render attribuée au service. Django accepte
automatiquement le hostname Render fourni à l’exécution et son origine HTTPS
pour la protection CSRF. L’accès externe au cache Redis reste désactivé; le
service Django y accède par le réseau privé Render.

Cette configuration est une démo, pas un hébergement de référence durable :
les services web gratuits peuvent s’endormir après une période sans trafic et
la base PostgreSQL gratuite expire après 30 jours. Render supprime les données
si la base expirée n’est pas mise à niveau dans les 14 jours de grâce. Passez
les ressources à des plans persistants et vérifiez une sauvegarde avant toute
utilisation réelle ou annonce comme site de référence. Les services gratuits
peuvent aussi être soumis aux limites de quota de votre espace Render.

Le formulaire de contact et les fonctions Gemini restent désactivés tant que
leurs paramètres SMTP et API n’ont pas été configurés et vérifiés dans les
variables d’environnement Render. L’application Streamlit liée dans le menu
reste hébergée séparément sur Streamlit.
