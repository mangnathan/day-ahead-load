# day-ahead-load

[![CI](https://github.com/mangnathan/day-ahead-load/actions/workflows/ci.yml/badge.svg)](https://github.com/mangnathan/day-ahead-load/actions/workflows/ci.yml) [![Prévision quotidienne](https://github.com/mangnathan/day-ahead-load/actions/workflows/prevision-quotidienne.yml/badge.svg)](https://github.com/mangnathan/day-ahead-load/actions/workflows/prevision-quotidienne.yml) [![Licence MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE) [![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](pyproject.toml)

**Prévoir la consommation électrique française du lendemain, demi-heure par demi-heure, avec les seules données disponibles au moment où un fournisseur doit acheter.**

**[Voir la prévision de demain, en ligne](https://mangnathan.github.io/day-ahead-load/)** : la courbe de la journée avec sa fourchette, l'historique des prévisions avec la preuve de leur heure, et ce que le test a montré de leur fiabilité. Page mise à jour à chaque prévision.

État : v1.0 terminée. L'année de test, tenue fermée depuis le début du projet, a été ouverte une seule fois le 01/12/2026 et a donné son verdict : la prévision tient son objectif, de justesse ; sa fourchette est précise mais trop étroite en hiver et en été ; la règle d'achat a coûté plus cher que la prévision centrale et est abandonnée. Depuis le 25/11/2026, la chaîne quotidienne publie chaque jour la prévision du lendemain sur la branche [`donnees/previsions`](https://github.com/mangnathan/day-ahead-load/tree/donnees/previsions), avec la preuve qu'elle précède la consommation ; elle est lancée à la main en attendant un déclenchement automatique fiable.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/mape-test-sombre.svg">
  <img alt="Sur une année jamais vue, à midi, day-ahead-load fait 2,04 fois moins d'erreur que de répéter la semaine précédente. Erreur moyenne sur l'année de test : parmi les prévisions disponibles à midi, day-ahead-load 3,14 %, répéter la semaine précédente 6,42 %, répéter l'an dernier 6,29 % ; parmi celles de RTE, publiées après midi, 2,62 % brute, 1,87 % et 1,65 % corrigées" src="docs/images/mape-test-clair.svg">
</picture>

## Le problème

Un fournisseur d'électricité achète la veille, avant midi, l'énergie que ses clients consommeront le lendemain. S'il achète trop ou trop peu, l'écart est réglé après coup au prix des écarts, souvent défavorable. Il lui faut donc, chaque matin, une prévision de la consommation pour chacune des 48 demi-heures du lendemain.

RTE, le gestionnaire du réseau, publie sa propre prévision du lendemain. Elle est très bonne, mais elle arrive après midi, trop tard pour cette décision, et sans fourchette d'incertitude.

Le projet se met à la place d'un fournisseur dont les clients consomment comme la France entière, à une échelle près. Il construit la prévision que ce fournisseur pourrait réellement avoir à midi, la mesure honnêtement, puis la traduit en quantité à acheter et en coût.

## Résultats

L'erreur de la prévision est mesurée par la MAPE : l'écart moyen entre prévision et consommation réelle, en pourcentage de la consommation. Les intervalles à 95 % entre crochets disent ce que donneraient les mêmes données découpées autrement : l'année est rejouée 10 000 fois en tirant au hasard des semaines entières. Un écart est dit sûr quand tout son intervalle est du même côté de zéro.

### Sur l'année de test : le verdict de la v1.0

L'année de test, du 01/09/2025 au 31/08/2026, n'a servi à aucun choix. Elle a été ouverte une seule fois, le 01/12/2026, selon un protocole publié avant l'ouverture, et jugée sur quatre critères fixés avant tout modèle ([note de cadrage](docs/adr/0001-cadrage.md)).

| Critère | Objectif fixé d'avance | Résultat sur le test | Verdict |
|---|---|---|---|
| Précision de la prévision | Au moins 2 fois moins d'erreur que de répéter la semaine précédente | 3,14 % contre 6,42 %, soit 2,04 fois moins [1,66 ; 2,51] | **Atteint, de justesse** |
| Fiabilité de la fourchette | La fourchette à 80 % contient la consommation 75 à 85 % du temps, celle à 95 %, 92 à 98 % | 66,1 % et 86,3 % | **Manqué** |
| Précision de la fourchette | Meilleure que la fourchette construite à partir de la semaine précédente | 2,3 fois meilleure, écart sûr | **Atteint** |
| Décision d'achat | Coûter moins cher que d'acheter la prévision centrale | 597 758 € de plus sur l'année [+14 794 ; +1 213 833] | **Manqué, perte sûre** |

- **La prévision** fait mieux que toutes les méthodes disponibles à midi, avec plus de deux fois moins d'erreur que de répéter la semaine précédente ou l'an dernier, mais sans marge : avec un autre découpage, le rapport pourrait tomber à 1,66. Elle se dégrade de janvier à mars (3,81 %) et en juillet et août (3,62 %), et prévoit en moyenne 298 MW de trop. La prévision brute de RTE, publiée après midi, fait 2,62 %, soit 0,53 point de moins [0,06 ; 1,01] : un écart qui n'était pas mesurable sur la validation l'est sur le test.
- **La fourchette** est juste à l'automne et au printemps, mais elle n'a contenu la consommation que 44 % du temps en hiver et 55 % en été, pour 80 % promis. Sa largeur change peu d'une saison à l'autre alors que l'erreur double presque : elle ne s'élargit pas quand il le faudrait. Sa précision reste bien meilleure que celle d'une fourchette simple, qui est juste mais près de trois fois plus large. Le rapport avance deux explications possibles, non démontrées.
- **La règle d'achat** est abandonnée. Pour un fournisseur à 1 % de part de marché, le coût des écarts passe de 1,97 million d'euros en achetant la prévision centrale à 2,57 millions en suivant la règle, soit environ 0,13 € de plus par MWh consommé. Ces montants sont indicatifs : ils reposent sur un prix de référence fixe de 61,1 €/MWh. La page en ligne n'affiche plus de volume à acheter.

Réserve qui vaut pour tous ces chiffres : sur environ 8 mois sur 12, la météo prévue vient de calculs rejoués après coup par ECMWF, qui peuvent être un peu meilleurs que les prévisions publiées à l'époque. Le premier lancement du test s'est arrêté sur une erreur du script, avant tout résultat, et une phrase du fichier de résultats était fausse alors que les chiffres sont justes : les deux incidents sont décrits dans le [rapport de la v1.0](docs/pdf/day-ahead-load_v1.0_Rapport-test.pdf) et dans sa [note de décision](docs/adr/0007-test-v1-0.md).

### Sur la validation : les choix des versions v0.1 à v0.3

Mesurés sur la période de validation, du 15/03/2024 au 31/08/2025, avec la météo telle qu'elle était prévue la veille. Ces chiffres ont servi à choisir le modèle, la fourchette et la règle d'achat.

**La prévision**, réentraînée chaque mois sur les seuls jours déjà publiés :

| | MAPE | Référence − modèle, en points (intervalle à 95 %) |
|---|---|---|
| **Prévision de day-ahead-load** | **2,67 %** | |
| Même demi-heure 7 jours avant | 6,04 % | +3,37 [+2,55 ; +4,25] |
| Même jour, 52 semaines avant | 6,34 % | +3,68 [+2,84 ; +4,54] |
| RTE J-1 brute, publiée après midi | 2,58 % | −0,08 [−0,37 ; +0,20] |
| RTE J-1 corrigée de son biais récent, publiée après midi | 1,72 à 1,92 % | −0,95 [−1,18 ; −0,73] à −0,75 [−1,01 ; −0,50] |

- La prévision fait moins de la moitié de l'erreur des prévisions naïves, qui répètent la consommation d'une semaine ou d'un an plus tôt. Elle fait jeu égal avec la prévision brute de RTE, qui n'est pourtant pas disponible à l'heure de la décision, et reste derrière ses versions corrigées.
- Avec une météo parfaite, impossible en pratique, l'erreur ne baisse que de 0,03 point : à un jour, l'erreur vient surtout du modèle, pas de la prévision météo.
- Le modèle prévoit trop par temps froid, de 0,67 à 0,85 GW sous 10 °C, ainsi que les jours de pont et à Noël.
- Le modèle de la v0.1, entraîné une seule fois, faisait 2,61 % sur les mêmes demi-heures. L'écart avec la version réentraînée chaque mois n'est pas distinguable du bruit.

**La fourchette** : intervalles à 80 % et 95 % calibrés sur l'année de validation (77,5 % et 94,2 %), trop étroits en hiver (65,8 % et 88,2 %). Mesurée du 02/09/2024 au 31/08/2025, premiers jours qui disposent de 90 jours d'erreurs publiées.

**La décision d'achat** : avec un prix de référence fixe, acheter au quantile du vendeur de journaux ne se distinguait pas d'un achat à la prévision centrale sur la validation ; la décision est très sensible à ce prix.

Ces chiffres étaient optimistes, comme prévu : treize modèles ont été comparés sur cette même période. Sur le test, l'erreur passe de 2,67 % à 3,14 %, et l'écart à la semaine précédente de 2,3 à 2,04 fois moins d'erreur.

### La chaîne quotidienne

Observée du 25 au 30/11/2026 : chacun des 6 jours a reçu sa prévision, sans absence ni erreur, en 31 secondes à 2 minutes 20 de calcul. Le démarrage automatique programmé sur GitHub est parti chaque jour avec 8 à 10 heures de retard : toutes les prévisions ont donc été lancées à la main, et 3 sur 6 sont arrivées après midi.

Le détail est dans les rapports de la [v0.1](docs/pdf/day-ahead-load_v0.1_Rapport-prevision-ponctuelle.pdf), de la [v0.2](docs/pdf/day-ahead-load_v0.2_Rapport-incertitude.pdf), de la [v0.3](docs/pdf/day-ahead-load_v0.3_Rapport-decision.pdf), de la [v0.4](docs/pdf/day-ahead-load_v0.4_Rapport-chaine-quotidienne.pdf) et de la [v1.0](docs/pdf/day-ahead-load_v1.0_Rapport-test.pdf) (PDF).

## Comment ça marche

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/schema-sombre.svg">
  <img alt="Schéma : éCO2mix, ERA5 pour l'entraînement et le calcul ECMWF de 00 UTC de la veille pour la validation, le test et la production alimentent la table à la demi-heure, puis LightGBM, qui prévoit à midi la veille les 48 demi-heures du lendemain, avec leur fourchette et le volume à acheter" src="docs/images/schema-clair.svg">
</picture>

1. **Une table, une ligne par demi-heure.** La consommation nationale vient d'éCO2mix (RTE). Le modèle n'apprend que sur la consommation dite consolidée, c'est-à-dire validée par RTE après coup, publiée avec plusieurs mois de retard. Le calendrier marque les fériés, le lundi de Pentecôte, les ponts et la période de Noël. Le niveau récent de la consommation est la moyenne des 52 dernières semaines déjà publiées à midi la veille.
2. **Une météo nationale.** La température, la nébulosité, le vent et le rayonnement sont lus en 12 points, un par grande région, puis pondérés par la consommation de chaque région. À l'entraînement, ils viennent de la réanalyse ERA5, une reconstitution de la météo observée. Ensuite, ils viennent de la prévision météo du centre européen ECMWF lancée à minuit (00 UTC) la veille, la dernière disponible à coup sûr avant midi.
3. **Rien de postérieur à midi la veille.** Un test remplace par une valeur absurde toute donnée publiée après l'heure de décision, et vérifie que la prévision ne change pas. Quand un calcul météo manque, le précédent prend le relais, et chaque cas est enregistré.
4. **Le modèle.** LightGBM, un modèle d'apprentissage automatique qui additionne 100 petits arbres de décision, avec ses réglages par défaut et une graine aléatoire fixée pour que chaque calcul soit reproductible, entraîné depuis 2017. Il est réentraîné au début de chaque mois sur les seuls jours déjà publiés en consolidé : le modèle du mois M apprend jusqu'à la fin du mois M − 4, et un test refuse toute ligne plus récente.
5. **La fourchette.** Elle est donnée par des quantiles : le quantile 0,1, par exemple, est la valeur sous laquelle la consommation ne devrait tomber qu'une fois sur dix. Chaque quantile ajoute à la prévision le quantile des erreurs passées de la même demi-heure, publiées avant midi la veille, sur 12 mois au plus. Les intervalles à 80 % et à 95 % vont des quantiles 0,1 à 0,9 et 0,025 à 0,975.
6. **La décision d'achat.** Le niveau d'achat suit la règle du vendeur de journaux : il compare ce que coûte un MWh manquant et un MWh en trop, au vu des prix des écarts de RTE publiés par ENTSO-E et d'un prix de référence fixe. Chaque écart est ensuite chiffré au prix de sa période de règlement. Le test a invalidé cette règle : elle est gardée dans les fichiers publiés pour la trace, mais n'est plus présentée comme une aide à la décision.
7. **La chaîne quotidienne.** Chaque jour, avant midi, une tâche exécutée par GitHub Actions, le service d'automatisation de GitHub, prévoit le lendemain. Elle utilise un modèle, une fourchette et un quantile d'achat figés à la fin de la validation, qui ne lisent aucune consommation de l'année de test. Elle publie une seule prévision par jour, jamais réécrite, ou une absence motivée si une donnée manque. Pour prouver que la prévision précède la consommation, chaque fichier porte l'identifiant et les heures de l'exécution, enregistrés par GitHub et impossibles à modifier, ainsi que l'empreinte de son contenu, une signature qui change si un seul caractère change. La date d'un enregistrement dans l'historique du code, elle, se règle à la main et ne prouve rien.

## Méthode

- **Un cadre fixé avant de modéliser.** Le besoin, les données, les références à battre, le découpage dans le temps et les critères de réussite et d'échec ont été écrits avant tout modèle ([ADR 0001](docs/adr/0001-cadrage.md)).
- **Un test ouvert une seule fois.** L'entraînement s'arrête au 14/03/2024, la validation au 31/08/2025. Le test, du 01/09/2025 au 31/08/2026, est resté fermé jusqu'au 01/12/2026, protégé par un garde dans le code. Son protocole a été écrit et publié avant l'ouverture, avec un essai à blanc sur la validation qui retrouve exactement les chiffres déjà publiés ; le résultat est commité tel quel, et rien n'a été réglé après l'ouverture.
- **Chaque choix a sa règle, écrite avant le calcul.** Le [journal des choix](docs/v0.1-prevision-ponctuelle/journal-des-choix.md) note, date et commite chaque règle avant le calcul qui la tranche. Il compte aussi les modèles évalués sur la validation, treize à ce jour, parce que chaque comparaison rend le score de validation un peu plus flatteur.
- **Un gain doit sortir du bruit.** Un modèle plus complexe n'est retenu que s'il gagne plus de 1 % et si l'intervalle de confiance à 95 % de la différence, obtenu en tirant au hasard des semaines entières, ne contient pas 0. Cette règle a écarté une correction de la météo qui gagnait 1,6 %.
- **Des références étiquetées.** Chaque référence est dite réaliste, optimiste ou avantagée selon les données qu'elle utilise. La prévision de RTE est comparée, jamais visée.

## Limites

- Le verdict repose sur une seule année de test. La précision de la prévision passe l'objectif sans marge : une autre année pourrait la placer juste en dessous.
- Les prévisions météo archivées de mars à novembre 2024 sont des calculs rejoués par ECMWF, et rien n'établit que celles de novembre 2024 à mai 2026 soient les prévisions publiées à l'époque. Le test en dépend sur environ 8 mois sur 12.
- Le portefeuille est la consommation nationale mise à l'échelle. Un vrai portefeuille, plus petit, varie davantage.
- Les vacances scolaires et le calendrier propre à l'Alsace-Moselle ne sont pas dans le modèle.
- Le biais par temps froid n'a pas d'explication établie, et les deux pires jours de la validation tombent sur les deux premiers jours de l'archive de météo prévue, où la température lissée sur 72 heures manque.
- La fourchette n'est pas fiable en hiver ni en été. La prédiction écrite avant le test annonçait une fourchette trop étroite en hiver, ce qui s'est confirmé, mais trop large en été, ce qui a été démenti. La corriger serait un nouveau projet, à juger sur des données qui n'ont pas servi ici.
- La règle d'achat est invalidée : un prix de référence fixe ne suffit pas pour décider. Il faudrait au moins le prix du marché de la veille, sous une licence qui permette de le réutiliser.
- Le modèle de la chaîne quotidienne reste celui figé à la fin de la validation, avec sa fourchette : aucun réglage n'a suivi l'ouverture du test.
- La chaîne quotidienne ne démarre pas encore seule à l'heure : le démarrage programmé sur GitHub arrive trop tard, et une personne la lance chaque matin.
- GitHub supprime les traces d'exécution d'un dépôt public après 90 jours au plus. La preuve que chaque prévision précède la consommation devra être archivée autrement avant le 23/02/2027.
- La consommation consolidée est publiée sur la plateforme ODRÉ plus tard que prévu. En décembre 2026, le niveau des 52 semaines s'arrête donc un mois plus tôt que celui avec lequel le modèle a été validé, et chaque prévision concernée le signale.

## Versions

| Version | Contenu | État |
|---|---|---|
| v0.0 | Étude de faisabilité : besoin, données, références, critères | [Rapport (PDF)](docs/pdf/day-ahead-load_v0.0_Rapport-de-faisabilite.pdf) |
| v0.1 | Prévision ponctuelle choisie et mesurée sur la validation | [Rapport (PDF)](docs/pdf/day-ahead-load_v0.1_Rapport-prevision-ponctuelle.pdf) |
| v0.2 | Incertitude : réentraînement mensuel, intervalles à 80 % et 95 % | [Rapport (PDF)](docs/pdf/day-ahead-load_v0.2_Rapport-incertitude.pdf) |
| v0.3 | Décision d'achat et coût des écarts, avec les prix des écarts d'ENTSO-E | [Rapport (PDF)](docs/pdf/day-ahead-load_v0.3_Rapport-decision.pdf) |
| v0.4 | Chaîne quotidienne : prévision publiée chaque jour avant midi, avec sa preuve | [Rapport (PDF)](docs/pdf/day-ahead-load_v0.4_Rapport-chaine-quotidienne.pdf) |
| v1.0 | Ouverture unique du test et verdict sur les quatre critères | [Rapport (PDF)](docs/pdf/day-ahead-load_v1.0_Rapport-test.pdf) |
| suite | Chaîne : déclenchement automatique fiable et preuve durable, sans dépense | prochaine étape |

Chaque version a sa note de décision dans [docs/adr](docs/adr). Le détail des changements est dans le [CHANGELOG](CHANGELOG.md).

## Technique

Python 3.12, uv, pandas, LightGBM, la bibliothèque `holidays` pour les jours fériés, GitHub Actions pour la CI, la chaîne quotidienne, le niveau mensuel et la mesure de l'heure de publication des calculs météo, LaTeX (Tectonic) pour les rapports. Le code est typé (mypy strict) et vérifié par ruff. Plus de cent tests tournent sur des données fabriquées, et toute connexion réseau pendant un test le fait échouer. La CI bloque toute fusion qui ne passe pas. Le projet ne coûte rien : offres gratuites uniquement, avec un plafond d'appels inscrit dans le code.

## Lancer le projet

Prérequis : Python 3.12 et [uv](https://docs.astral.sh/uv/). Les rapports se compilent avec [Tectonic](https://tectonic-typesetting.github.io).

```bash
uv sync
uv run pytest
```

Les mêmes contrôles que la CI :

```bash
uv sync --locked
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync mypy
uv run --no-sync pytest
```

<details>
<summary>Reproduire les mesures (téléchargements, table, comparaisons, bilan, rapports)</summary>

Les données téléchargées vont dans `data/`, jamais versionné. Les scripts de la v0.1 lisent le téléchargement d'éCO2mix du 14/11/2026, dont l'empreinte sha256 est notée dans [table-resume.json](docs/v0.1-prevision-ponctuelle/data/table-resume.json) : un téléchargement fait un autre jour contient d'autres données consolidées.

```bash
# Consommation (éCO2mix, via ODRÉ) et références de la v0.0
uv run python scripts/feasibility/measure_eco2mix.py --date 2026-11-14
uv run python scripts/feasibility/measure_references.py --date 2026-11-14

# Météo (Open-Meteo) : environ 19 100 appels, plafond local de 8 000 par jour,
# arrêt définitif au premier refus de quota ; une nouvelle séance reprend où la précédente s'est arrêtée.
# Le contrôle des 12 points (étape « controle ») est déjà versionné dans docs/v0.0-faisabilite/data.
uv run python scripts/feasibility/download_weather.py estimation
uv run python scripts/feasibility/download_weather.py telecharger

# v0.1 : table, convention de la demi-heure, sources météo, familles de modèles, bilan
uv run python scripts/modelling/build_table.py
uv run python scripts/modelling/measure_half_hour_convention.py
uv run python scripts/modelling/compare_sources.py
uv run python scripts/modelling/compare_families.py
uv run python scripts/modelling/assess_v0_1.py

# v0.2 : réentraînement mensuel, quantiles et intervalles
uv run python scripts/modelling/compare_intervals.py

# v0.3 : prix des écarts d'ENTSO-E (jeton ENTSOE_TOKEN dans .env, voir .env.example),
# 31 appels, plafond local de 100 par jour, puis quantile d'achat et coûts
uv run python scripts/decision/download_imbalance_prices.py estimation
uv run python scripts/decision/download_imbalance_prices.py controle
uv run python scripts/decision/download_imbalance_prices.py telecharger
uv run python scripts/decision/compute_purchase.py

# v0.4 : artefacts figés (refabriqués à l'identique), puis bilan de la semaine d'observation,
# lu sur l'API publique de GitHub (environ 15 appels, sans jeton)
uv run python scripts/pipeline/freeze_artefacts.py
uv run python scripts/pipeline/observation_summary.py --jusqu-au 2026-11-30

# v1.0 : essai à blanc sur la validation, qui doit retrouver les chiffres publiés.
# L'ouverture du test (--periode test) a déjà eu lieu : le script refuse d'écraser
# docs/v1.0-test/data/ouverture-test.json.
uv run python scripts/evaluation/open_test.py --periode validation

# Figure et schéma de ce README, puis rapports
uv run python scripts/docs/readme_figure.py
uv run python scripts/docs/readme_diagram.py
cd docs/v0.0-faisabilite && tectonic -X compile v0.0-rapport-de-faisabilite.tex
cd ../v0.1-prevision-ponctuelle && tectonic -X compile v0.1-rapport-prevision-ponctuelle.tex
cd ../v0.2-incertitude && tectonic -X compile v0.2-rapport-incertitude.tex
cd ../v0.3-decision && tectonic -X compile v0.3-rapport-decision.tex
cd ../v0.4-chaine && tectonic -X compile v0.4-rapport-chaine.tex
cd ../v1.0-test && tectonic -X compile v1.0-rapport-test.tex
```

En dehors des téléchargements, chaque script ne lit que le cache local. Les comparaisons relancées redonnent des fichiers de résultats identiques.

</details>

## Structure du dépôt

```
src/day_ahead_load/              code : téléchargements, table, météo, calendrier, modèles,
                                 références, mesures du bilan, quantiles
scripts/feasibility/             étude de faisabilité (v0.0)
scripts/modelling/               table, comparaisons et bilan de la v0.1, intervalles de la v0.2
scripts/decision/                prix des écarts et décision d'achat de la v0.3
scripts/pipeline/                chaîne quotidienne, niveau mensuel, artefacts figés et bilan de la v0.4
scripts/evaluation/              ouverture unique du test et son essai à blanc (v1.0)
scripts/monitoring/              mesure quotidienne de l'heure de publication des calculs météo
scripts/docs/                    figure et schéma du README
artefacts/v0.4/                  modèle, fourchette et métadonnées figés, avec leurs empreintes
tests/                           tests unitaires sur des données fabriquées, sans réseau
docs/adr/                        notes de décision
docs/v0.0-faisabilite/           rapport LaTeX et chiffres de la v0.0
docs/v0.1-prevision-ponctuelle/  journal des choix (v0.1 et suivantes), rapport LaTeX et chiffres de la v0.1
docs/v0.2-incertitude/           rapport LaTeX et chiffres de la v0.2
docs/v0.3-decision/              rapport LaTeX et chiffres de la v0.3
docs/v0.4-chaine/                rapport LaTeX, bilan de l'observation et README de la branche de données
docs/v1.0-test/                  rapport LaTeX et résultats de l'ouverture du test, tels quels
docs/pdf/                        rapports compilés
.github/workflows/               CI, prévision quotidienne, niveau mensuel, mesure de la disponibilité ECMWF
```

Les prévisions publiées vivent sur la branche [`donnees/previsions`](https://github.com/mangnathan/day-ahead-load/tree/donnees/previsions), écrite seulement par les workflows.

## Données

Le projet n'utilise que des données publiques :

- **éCO2mix** (RTE) : consommation nationale et prévision J-1 de RTE, via la plateforme ODRÉ, sous [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/).
- **Open-Meteo** : calculs du modèle IFS d'ECMWF et réanalyse ERA5, sous licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Weather data by Open-Meteo.com](https://open-meteo.com/). ERA5 relève en plus de la licence de Copernicus : contient des informations modifiées du Copernicus Climate Change Service.
- **INSEE** : aires d'attraction des villes 2020, pour le choix des 12 points météo, sous Licence Ouverte 2.0. Source : Insee.
- **ENTSO-E Transparency Platform** : prix des écarts de la France (Imbalance Prices [17.1.G]), données ouvertes à la réutilisation sous licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (liste des données réutilisables du 18/10/2023). Modifications : agrégation et calcul d'un coût indicatif ; seuls des résultats agrégés sont publiés. ENTSO-E ne parraine ni n'approuve ce projet.

Le dépôt ne contient aucune série de consommation ni aucune courbe de RTE, seulement des chiffres agrégés calculés à partir de ces données. Ce projet est indépendant : il n'est ni soutenu ni validé par RTE, ECMWF, Open-Meteo ou ENTSO-E.

## English summary

day-ahead-load forecasts French national electricity consumption for the next day, for each half-hour, using only the data a supplier actually has at noon the day before, when it must buy. Version 0.1 selects a LightGBM model on a validation period (March 2024 to August 2025); version 0.2 retrains it every month on published data only, which gives 2.67 % MAPE, less than half the error of naive forecasts and on par with the grid operator's own raw day-ahead forecast, published after the decision time. Version 0.2 also adds 80 % and 95 % intervals from the model's past errors: they cover 77.5 % and 94.2 % of half-hours over the validation year, but are too narrow in winter (65.8 % and 88.2 %). Every modelling choice follows a rule committed before the computation, gains must clear a block-bootstrap noise test, and the test year stays closed until version 1.0. Version 0.3 prices the forecast errors with the French imbalance prices published by ENTSO-E: with a fixed reference price, buying at the newsvendor quantile cannot be told apart from buying the central forecast, and the decision is very sensitive to that price. Version 0.4 runs a daily pipeline on GitHub Actions that publishes the next day's forecast before noon, with frozen model and intervals that read nothing from the test year, and with GitHub-recorded run times as proof that each forecast precedes consumption. Over its first week (25-30 November 2026) it delivered 6 forecasts out of 6 without failure, but GitHub's scheduled runs started 8 to 10 hours late every day, so the pipeline is launched by hand until a reliable, free trigger and a durable proof are in place (GitHub deletes workflow runs of public repositories after at most 90 days). Version 1.0 opened the test year (September 2025 to August 2026) once, on 1 December 2026, under a protocol published beforehand, and judged the four criteria set before any model. The forecast meets its accuracy target with no margin: 3.14 % MAPE, 2.04 times less error than repeating the previous week (target: at least 2; 95 % interval 1.66 to 2.51), while the grid operator's raw forecast, published after noon, does better at 2.62 %. The intervals are sharp (pinball loss 2.3 times lower than the reference, a clear gain) but too narrow: 66.1 % and 86.3 % coverage instead of 80 % and 95 %, with only 44 % in winter and 55 % in summer at 80 %. The newsvendor purchase rule cost more than buying the central forecast (about 0.13 € per MWh consumed, a clear loss with a fixed reference price) and is dropped. For about 8 of the 12 test months, the weather forecasts are later re-runs by ECMWF, which may favour the model. The latest forecast is shown on a public page, in French: https://mangnathan.github.io/day-ahead-load/

## Auteur et licence

Projet personnel de Nathan Mang. Code sous licence [MIT](LICENSE).
