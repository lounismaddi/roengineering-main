SERVICE_PHASES = (
    {
        "number": "01",
        "name": "Faisabilité",
        "summary": "Cadrer le besoin, la ressource et les variantes avant de figer une solution.",
        "domains": (
            {
                "name": "Étude de faisabilité",
                "description": (
                    "Définition du besoin en eau, comparaison des sources et des "
                    "variantes, examen des contraintes de site et des facteurs "
                    "économiques avec leurs hypothèses."
                ),
            },
            {
                "name": "Eau brute et prétraitement",
                "description": (
                    "Examen des analyses disponibles, repérage des risques "
                    "d’entartrage et de colmatage, puis comparaison des filières "
                    "de prétraitement. Les données manquantes restent signalées."
                ),
            },
        ),
    },
    {
        "number": "02",
        "name": "Conception",
        "summary": "Coordonner le procédé et ses interfaces techniques à partir d’une base de conception validée.",
        "domains": (
            {
                "name": "Procédé et hydraulique",
                "description": (
                    "Bilans de matière, conversion, membranes, étagement, "
                    "pressions, pompes, énergie et hydraulique selon les données "
                    "d’entrée disponibles."
                ),
            },
            {
                "name": "Ouvrages et génie civil",
                "description": (
                    "Interfaces d’implantation, ouvrages, accès, rétention des "
                    "réactifs, réseaux et contraintes de terrain, avec les "
                    "vérifications relevant des professionnels habilités."
                ),
            },
            {
                "name": "Électricité, instrumentation et automatisme",
                "description": (
                    "Bilan de puissance, instrumentation, séquences de conduite, "
                    "alarmes, interverrouillages et interfaces de supervision."
                ),
            },
            {
                "name": "Environnement et conformité",
                "description": (
                    "Examen des impacts du prélèvement, du concentrat, des "
                    "réactifs et des déchets. Les exigences réglementaires "
                    "dépendent du lieu et doivent être vérifiées auprès des "
                    "autorités compétentes."
                ),
            },
        ),
    },
    {
        "number": "03",
        "name": "Achats",
        "summary": "Définir une consultation comparable et documenter les écarts des offres.",
        "domains": (
            {
                "name": "Appels d’offres",
                "description": (
                    "Préparation des exigences techniques et des critères "
                    "d’évaluation, clarification des limites de fourniture et "
                    "comparaison des offres. La décision d’attribution appartient "
                    "au maître d’ouvrage."
                ),
            },
        ),
    },
    {
        "number": "04",
        "name": "Réalisation",
        "summary": "Suivre l’exécution à partir de documents approuvés et de preuves de contrôle.",
        "domains": (
            {
                "name": "Supervision des travaux",
                "description": (
                    "Suivi de l’avancement, points de contrôle, comptes rendus "
                    "et registre des non-conformités. Aucun contrôle n’est déclaré "
                    "réussi sans preuve correspondante."
                ),
            },
        ),
    },
    {
        "number": "05",
        "name": "Mise en service",
        "summary": "Préparer les essais et établir des valeurs de référence avant la réception.",
        "domains": (
            {
                "name": "Essais et réception",
                "description": (
                    "Vérifications mécaniques, électriques et fonctionnelles, "
                    "essais progressifs, relevé et comparaison des performances, "
                    "réserves et documentation de fin de travaux."
                ),
            },
        ),
    },
    {
        "number": "06",
        "name": "Exploitation",
        "summary": "Surveiller les performances et organiser la maintenance selon les prescriptions applicables.",
        "domains": (
            {
                "name": "Exploitation et maintenance",
                "description": (
                    "Suivi des débits, pressions, conductivités, énergie et "
                    "réactifs; analyse des tendances, maintenance préventive et "
                    "nettoyages selon les procédures du fabricant."
                ),
            },
        ),
    },
)

PROJECT_MANAGEMENT = {
    "name": "Gestion de projet transversale",
    "description": (
        "Structuration des tâches et dépendances, suivi du planning et du budget, "
        "registre des risques et décisions attendues pendant les six phases."
    ),
}
