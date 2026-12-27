# Taux de change USD, EUR et DZD

Le convertisseur Streamlit Alluro utilise l’API publique **Frankfurter v2** :
<https://api.frankfurter.dev/v2>. La liste v2 consultée comprend USD, EUR et
DZD. Aucune clé API n’est requise.

Frankfurter fournit des taux de référence compilés à partir de banques
centrales et d’autres sources officielles. Les observations sont publiées une
ou plusieurs fois par jour selon la source ; ce ne sont pas des cotations de
marché intrajournalières ni des prix garantis de transaction. L’interface
affiche la date de chaque observation et met les réponses en cache pendant une
heure.

Le graphique historique utilise les séries Frankfurter pour la paire choisie.
Une indisponibilité réseau est signalée à l’utilisateur ; aucun taux de secours
n’est présenté comme un cours réel.

La convention antérieure `1 EUR ≈ 150 DZD` reste uniquement un taux fixe de
conversion de certaines valeurs de démonstration préremplies. Elle ne remplace
pas le taux Frankfurter affiché, un cours bancaire, ni le taux requis pour un
usage comptable ou contractuel. Les coûts du projet restent saisis et affichés
en DZD.
