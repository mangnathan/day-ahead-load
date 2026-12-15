# day-ahead-load

[![CI](https://github.com/mangnathan/day-ahead-load/actions/workflows/ci.yml/badge.svg)](https://github.com/mangnathan/day-ahead-load/actions/workflows/ci.yml) [![Prévision quotidienne](https://github.com/mangnathan/day-ahead-load/actions/workflows/prevision-quotidienne.yml/badge.svg)](https://github.com/mangnathan/day-ahead-load/actions/workflows/prevision-quotidienne.yml) [![Licence MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE) [![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](pyproject.toml)

**Consommation électrique française du lendemain, prévue à midi la veille : 3,14 % d'erreur moyenne sur un an de test.**

**[Voir la prévision de demain, en ligne](https://mangnathan.github.io/day-ahead-load/)** : la courbe de la journée avec sa fourchette, l'historique des prévisions avec la preuve de leur heure, et ce que le test a montré de leur fiabilité. Page mise à jour à chaque prévision.

État : v1.1 terminée. L'année de test, tenue fermée depuis le début du projet, a été ouverte une seule fois le 01/12/2026. Verdict : la prévision tient son objectif, de justesse ; sa fourchette d'incertitude est précise mais trop étroite en hiver et en été ; la règle d'achat a coûté plus cher que d'acheter simplement la prévision, et elle est abandonnée. Chaque jour, une chaîne automatique publie la prévision du lendemain avec la preuve de son heure. Depuis la v1.1, elle démarre seule malgré les retards de GitHub, et la preuve de l'heure ne disparaît plus au bout de 90 jours : les 7 jours de la semaine d'observation ont été publiés à l'heure, sans intervention, avec leurs deux preuves.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/mape-test-sombre.svg">
  <img alt="Sur une année jamais vue, à midi, day-ahead-load fait 2,04 fois moins d'erreur que de répéter la semaine précédente. Erreur moyenne sur l'année de test : parmi les prévisions disponibles à midi, day-ahead-load 3,14 %, répéter la semaine précédente 6,42 %, répéter l'an dernier 6,29 % ; parmi celles de RTE, publiées après midi, 2,62 % brute, 1,87 % et 1,65 % corrigées" src="docs/images/mape-test-clair.svg">
</picture>

**Sommaire** : [Le problème](#le-problème) · [Résultats](#résultats) · [Utiliser les prévisions](#utiliser-les-prévisions) · [Comment ça marche](#comment-ça-marche) · [Méthode](#méthode) · [Limites](#limites) · [Versions](#versions) · [Technique](#technique) · [Lancer le projet](#lancer-le-projet) · [Structure du dépôt](#structure-du-dépôt) · [Données](#données) · [Signaler un problème](#signaler-un-problème) · [English summary](#english-summary) · [Auteur et licence](#auteur-et-licence)

## Le problème

Un fournisseur d'électricité achète la veille, avant midi, l'énergie que ses clients consommeront le lendemain. S'il achète trop ou trop peu, l'écart est réglé après coup au prix des écarts, souvent défavorable. Il lui faut donc, chaque matin, une prévision de la consommation pour chacune des 48 demi-heures du lendemain.

RTE, le gestionnaire du réseau électrique français, publie sa propre prévision du lendemain. Elle est très bonne, mais elle arrive après midi, trop tard pour cette décision, et sans fourchette d'incertitude.

Le projet se met à la place d'un fournisseur dont les clients consomment comme la France entière, à une échelle près. Il construit la prévision que ce fournisseur pourrait réellement avoir à midi et la mesure honnêtement. Pour chaque demi-heure, il donne une valeur centrale, la plus probable, et une fourchette autour d'elle.

## Résultats

Trois mesures servent partout :

- **l'erreur moyenne**, ou MAPE : l'écart moyen entre la prévision et la consommation réelle, en pourcentage de la consommation ;
- **la fourchette à 80 %** : l'intervalle qui devrait contenir la consommation réelle 8 fois sur 10. Celle à 95 % devrait la contenir 19 fois sur 20 ;
- **l'intervalle à 95 %**, entre crochets : ce que donneraient les mêmes données découpées autrement. L'année est rejouée 10 000 fois en tirant au hasard des semaines entières. Un écart est dit sûr quand tout son intervalle est du même côté de zéro.

### Sur l'année de test : le verdict de la v1.0

L'année de test, du 01/09/2025 au 31/08/2026, n'a servi à aucun choix. Elle a été ouverte une seule fois, le 01/12/2026, selon un protocole publié avant l'ouverture, et jugée sur quatre critères fixés avant tout modèle dans la [note de cadrage](docs/adr/0001-cadrage.md).

| Critère | Objectif fixé d'avance | Résultat sur le test | Verdict |
|---|---|---|---|
| Précision de la prévision | Au moins 2 fois moins d'erreur que de répéter la semaine précédente | 3,14 % contre 6,42 %, soit 2,04 fois moins [1,66 ; 2,51] | **Atteint, de justesse** |
| Fiabilité de la fourchette | La fourchette à 80 % contient la consommation 75 à 85 % du temps, celle à 95 %, 92 à 98 % | 66,1 % et 86,3 % | **Manqué** |
| Précision de la fourchette | Meilleure que la fourchette construite à partir de la semaine précédente, selon un score qui pénalise à la fois une fourchette trop large et une consommation qui en sort | 2,3 fois meilleure, écart sûr | **Atteint** |
| Décision d'achat | Coûter moins cher que d'acheter la valeur centrale de la prévision | 597 758 € de plus sur l'année [+14 794 ; +1 213 833] | **Manqué, perte sûre** |

- **La prévision** fait mieux que toutes les méthodes disponibles à midi, avec plus de deux fois moins d'erreur que de répéter la semaine précédente ou l'an dernier, mais sans marge : avec un autre découpage, le rapport pourrait tomber à 1,66. Elle se dégrade de janvier à mars (3,81 %) et en juillet et août (3,62 %), et prévoit en moyenne 298 MW (mégawatts) de trop. La prévision de RTE, publiée après midi, fait 2,62 %, soit 0,53 point de moins [0,06 ; 1,01] : un écart qui n'était pas mesurable sur la validation l'est sur le test.
- **La fourchette** est juste à l'automne et au printemps, mais elle n'a contenu la consommation que 44 % du temps en hiver et 55 % en été, pour 80 % promis. Sa largeur change peu d'une saison à l'autre alors que l'erreur double presque : elle ne s'élargit pas quand il le faudrait. Elle reste bien plus précise que la fourchette construite à partir de la semaine précédente, qui contient la consommation au bon taux mais est près de trois fois plus large. Le rapport avance deux explications possibles, non démontrées.
- **La règle d'achat** conseillait d'acheter un peu moins que la valeur centrale, d'après le coût comparé d'un manque et d'un surplus. Elle est abandonnée. Pour un fournisseur à 1 % de part de marché, le coût des écarts passe de 1,97 million d'euros en achetant la valeur centrale à 2,57 millions en suivant la règle, soit environ 0,13 € de plus par MWh consommé. Ces montants sont indicatifs : ils reposent sur un prix de référence fixe de 61,1 €/MWh. La page en ligne n'affiche plus de volume à acheter.

Réserve qui vaut pour tous ces chiffres : sur environ 8 mois sur 12, la météo prévue vient de calculs refaits après coup par ECMWF, le centre européen de prévision météorologique. Ils peuvent être un peu meilleurs que les prévisions publiées à l'époque. Le premier lancement du test s'est arrêté sur une erreur du script, avant tout résultat, et une phrase du fichier de résultats était fausse alors que les chiffres sont justes : les deux incidents sont décrits dans le [rapport de la v1.0](docs/pdf/day-ahead-load_v1.0_Rapport-test.pdf) et dans sa [note de décision](docs/adr/0007-test-v1-0.md).

<details>
<summary><b>Sur la validation : les chiffres qui ont servi aux choix (v0.1 à v0.3)</b></summary>

Mesurés sur la période de validation, du 15/03/2024 au 31/08/2025, avec la météo telle qu'elle était prévue la veille. Ces chiffres ont servi à choisir le modèle, la fourchette et la règle d'achat.

**La prévision**, réentraînée chaque mois sur les seuls jours déjà publiés :

| Prévision | Erreur moyenne | Erreur de la référence moins celle de ce projet, en points [intervalle à 95 %] |
|---|---|---|
| **day-ahead-load** | **2,67 %** | |
| Répéter la même demi-heure 7 jours avant | 6,04 % | +3,37 [+2,55 ; +4,25] |
| Répéter le même jour 52 semaines avant | 6,34 % | +3,68 [+2,84 ; +4,54] |
| RTE, prévision publiée la veille après midi | 2,58 % | −0,08 [−0,37 ; +0,20] |
| RTE, la même corrigée de son erreur récente, publiée après midi | 1,72 à 1,92 % | −0,95 [−1,18 ; −0,73] à −0,75 [−1,01 ; −0,50] |

Un écart positif veut dire que ce projet fait mieux que la référence.

- La prévision fait moins de la moitié de l'erreur des méthodes qui répètent la consommation d'une semaine ou d'un an plus tôt. Elle fait jeu égal avec la prévision de RTE, qui n'est pourtant pas disponible à l'heure de la décision, et reste derrière ses versions corrigées.
- Avec une météo parfaite, impossible en pratique, l'erreur ne baisse que de 0,03 point : à un jour, l'erreur vient surtout du modèle, pas de la prévision météo.
- Le modèle prévoit trop par temps froid, de 670 à 850 MW sous 10 °C, ainsi que les jours de pont et à Noël.
- Le modèle de la v0.1, entraîné une seule fois, faisait 2,61 % sur les mêmes demi-heures. L'écart avec la version réentraînée chaque mois n'est pas distinguable du hasard.

**La fourchette** contenait la consommation 77,5 % et 94,2 % du temps sur l'année de validation, pour 80 % et 95 % visés, mais seulement 65,8 % et 88,2 % en hiver. Mesurée du 02/09/2024 au 31/08/2025, premiers jours qui disposent de 90 jours d'erreurs publiées.

**La règle d'achat** ne se distinguait pas d'un achat de la valeur centrale sur la validation, et son résultat dépendait beaucoup du prix de référence choisi.

Ces chiffres étaient optimistes, comme prévu : treize modèles ont été comparés sur cette même période. Sur le test, l'erreur passe de 2,67 % à 3,14 %, et l'écart à la semaine précédente de 2,3 à 2,04 fois moins d'erreur.

</details>

### La chaîne quotidienne

Observée du 25 au 30/11/2026 : chacun des 6 jours a reçu sa prévision, sans absence ni erreur, en 31 secondes à 2 minutes 20 de calcul. Les départs programmés sur GitHub sont partis chaque jour avec 8 à 13 heures de retard : toutes les prévisions ont donc été lancées à la main, et 3 sur 6 sont arrivées après midi. Le 02/12/2026, un départ est même parti avec 21 h 38 de retard. La v1.1 répond à ces retards par un départ par heure.

Observée sur les jours livrés du 05 au 11/12/2026, la v1.1 a atteint ses deux critères, fixés avant le code :

| Critère | Résultat |
|---|---|
| Démarrage automatique : 7 jours sur 7 calculés avant midi, sans lancement manuel | **Atteint** : 7 sur 7, de 2 h 07 à 2 h 28 avant midi, sans météo de secours, malgré des départs arrivés avec 7,5 à 13,5 heures de retard |
| Preuve durable : publication verrouillée identique au fichier, ancrage complet en moins de 48 heures, vérification sans jeton depuis une copie neuve | **Atteint** : ancrage complet en 1,6 à 7,8 heures ; 13 jours vérifiés du 04 au 16/12, aucun non conforme |

La chaîne reste en service, sans vérification quotidienne : ses prévisions forment l'évaluation en conditions réelles, faite mois par mois à la publication de la consommation consolidée.

Le détail est dans les rapports de la [v0.1](docs/pdf/day-ahead-load_v0.1_Rapport-prevision-ponctuelle.pdf), de la [v0.2](docs/pdf/day-ahead-load_v0.2_Rapport-incertitude.pdf), de la [v0.3](docs/pdf/day-ahead-load_v0.3_Rapport-decision.pdf), de la [v0.4](docs/pdf/day-ahead-load_v0.4_Rapport-chaine-quotidienne.pdf), de la [v1.0](docs/pdf/day-ahead-load_v1.0_Rapport-test.pdf) et de la [v1.1](docs/pdf/day-ahead-load_v1.1_Rapport-chaine.pdf) (PDF).

## Utiliser les prévisions

Chaque prévision est un fichier JSON publié sur la branche [`donnees/previsions`](https://github.com/mangnathan/day-ahead-load/tree/donnees/previsions), sous le nom `previsions/AAAA-MM-JJ.json`, où la date est celle du jour prévu. Un fichier n'est jamais réécrit. Un jour sans prévision a un fichier `absences/AAAA-MM-JJ.json` qui en donne la cause. Tous les champs sont décrits dans le [README de la branche](https://github.com/mangnathan/day-ahead-load/blob/donnees/previsions/README.md).

Exemple, avec Python seul : les trois premières demi-heures du 02/12/2026, avec la valeur centrale et la fourchette à 80 %, en MW.

```python
import json
import urllib.request

url = (
    "https://raw.githubusercontent.com/mangnathan/day-ahead-load/"
    "donnees/previsions/previsions/2026-12-02.json"
)
with urllib.request.urlopen(url) as reponse:
    prevision = json.load(reponse)

for demi_heure in prevision["contenu"]["demi_heures"][:3]:
    fourchette = demi_heure["quantiles_mw"]
    print(
        demi_heure["heure_paris"],
        round(demi_heure["prevision_mw"]),
        f"[{round(fourchette['0.1'])} ; {round(fourchette['0.9'])}]",
    )
```

```text
2026-12-02 00:00 +0100 65190 [63323 ; 67036]
2026-12-02 00:30 +0100 64164 [62520 ; 65922]
2026-12-02 01:00 +0100 61659 [59781 ; 63250]
```

Les fichiers contiennent aussi un volume d'achat, gardé pour la trace : la règle qui le calcule a été invalidée par le test et ne doit pas servir à décider.

## Comment ça marche

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/schema-sombre.svg">
  <img alt="Schéma : éCO2mix, ERA5 pour l'entraînement et ECMWF de la veille pour la validation, le test et la production alimentent la table à la demi-heure, puis LightGBM, qui prévoit à midi la veille les 48 demi-heures du lendemain, avec leur fourchette" src="docs/images/schema-clair.svg">
</picture>

1. **Une table, une ligne par demi-heure.** La consommation nationale vient d'éCO2mix, le service de données de RTE. Le modèle n'apprend que sur la consommation dite consolidée, c'est-à-dire validée par RTE après coup, publiée avec plusieurs mois de retard. Le calendrier marque les fériés, le lundi de Pentecôte, les ponts et la période de Noël. Le niveau récent de la consommation est la moyenne des 52 dernières semaines déjà publiées à midi la veille.
2. **Une météo nationale.** La température, la nébulosité, le vent et le rayonnement sont lus en 12 points, un par grande région, puis pondérés par la consommation de chaque région. À l'entraînement, ils viennent de la réanalyse ERA5, une reconstitution de la météo observée. Ensuite, ils viennent de la prévision météo d'ECMWF lancée la veille à minuit en temps universel (UTC), soit 1 h du matin à Paris en hiver : c'est la dernière disponible à coup sûr avant midi.
3. **Rien de postérieur à midi la veille.** Un test remplace par une valeur absurde toute donnée publiée après l'heure de décision, et vérifie que la prévision ne change pas. Quand un calcul météo manque, le précédent prend le relais, et chaque cas est enregistré.
4. **Le modèle.** LightGBM, un modèle d'apprentissage automatique qui additionne 100 petits arbres de décision, avec ses réglages par défaut et une graine aléatoire fixée pour que chaque calcul soit reproductible, entraîné depuis 2017. Il est réentraîné au début de chaque mois sur les seuls jours déjà publiés en consolidé : le modèle du mois M apprend jusqu'à la fin du mois M − 4, et un test refuse toute ligne plus récente.
5. **La fourchette.** Elle est donnée par des quantiles : le quantile 0,1, par exemple, est la valeur sous laquelle la consommation ne devrait tomber qu'une fois sur dix. Chaque quantile ajoute à la valeur centrale le quantile des erreurs passées de la même demi-heure, publiées avant midi la veille, sur 12 mois au plus. Les fourchettes à 80 % et à 95 % vont des quantiles 0,1 à 0,9 et 0,025 à 0,975.
6. **La décision d'achat.** L'achat suivait la règle classique dite du vendeur de journaux : acheter la quantité qui équilibre le coût d'un MWh manquant et celui d'un MWh en trop, d'après les prix des écarts de RTE publiés par ENTSO-E, le réseau européen des gestionnaires de transport d'électricité, et un prix de référence fixe. Chaque écart est chiffré au prix de son quart d'heure. Le test a invalidé cette règle.
7. **La chaîne quotidienne.** Chaque jour, avant midi, une tâche exécutée par GitHub Actions, le service d'automatisation de GitHub, prévoit le lendemain avec un modèle et une fourchette figés à la fin de la validation. Elle publie une seule prévision par jour, jamais réécrite, ou une absence motivée si une donnée manque. GitHub ne garantit pas l'heure de ses départs programmés : ils ont eu de 8 à plus de 21 heures de retard. La chaîne est donc programmée une fois par heure, toute la journée. Chaque départ s'arrête si la prévision est déjà faite ou s'il est trop tôt, attend sinon la météo du jour, et ne se rabat sur la météo de la veille que 30 minutes avant midi.
8. **La preuve de l'heure.** La date d'un enregistrement dans l'historique du code se règle à la main et ne prouve rien. Chaque fichier porte donc l'identifiant et les heures de l'exécution enregistrés par GitHub, et son empreinte : une signature calculée sur le contenu, qui change si un seul caractère change. GitHub efface ses traces d'exécution après 90 jours ; chaque fichier reçoit donc aussi deux preuves durables. La première est une publication GitHub verrouillée, qui contient le fichier et ne peut plus être modifiée. La seconde est un ancrage OpenTimestamps : l'empreinte du fichier est inscrite dans la chaîne de blocs Bitcoin, ce qui prouve que le fichier existait avant une date donnée, sans dépendre de GitHub.

## Méthode

- **Un cadre fixé avant de modéliser.** Le besoin, les données, les références à battre, le découpage dans le temps et les critères de réussite et d'échec ont été écrits avant tout modèle, dans la [note de cadrage](docs/adr/0001-cadrage.md).
- **Un test ouvert une seule fois.** L'entraînement s'arrête au 14/03/2024, la validation au 31/08/2025. Le test, du 01/09/2025 au 31/08/2026, est resté fermé jusqu'au 01/12/2026 : un verrou dans le code refusait tout calcul d'erreur sur cette période. Son protocole a été écrit et publié avant l'ouverture, avec un essai à blanc sur la validation qui retrouve exactement les chiffres déjà publiés. Le résultat est enregistré tel quel, et rien n'a été réglé après l'ouverture.
- **Chaque choix a sa règle, écrite avant le calcul.** Le [journal des choix](docs/v0.1-prevision-ponctuelle/journal-des-choix.md) note, date et enregistre chaque règle avant le calcul qui la tranche. Il compte aussi les modèles évalués sur la validation, treize à ce jour, parce que chaque comparaison rend le score de validation un peu plus flatteur.
- **Un gain doit sortir du hasard.** Un modèle plus complexe n'est retenu que s'il gagne plus de 1 % et si l'intervalle à 95 % de la différence ne contient pas 0. Cette règle a écarté une correction de la météo qui gagnait 1,6 %.
- **Des références étiquetées.** Chaque référence est dite réaliste, optimiste ou avantagée selon les données qu'elle utilise. La prévision de RTE est comparée, jamais visée.

## Limites

- Le verdict repose sur une seule année de test. La précision de la prévision passe l'objectif sans marge : une autre année pourrait la placer juste en dessous.
- Les prévisions météo archivées de mars à novembre 2024 sont des calculs refaits par ECMWF, et rien n'établit que celles de novembre 2024 à mai 2026 soient les prévisions publiées à l'époque. Le test en dépend sur environ 8 mois sur 12.
- Le portefeuille est la consommation nationale mise à l'échelle. Un vrai portefeuille, plus petit, varie davantage.
- Les vacances scolaires et le calendrier propre à l'Alsace-Moselle ne sont pas dans le modèle.
- Le biais par temps froid n'a pas d'explication établie, et les deux pires jours de la validation tombent sur les deux premiers jours de l'archive de météo prévue, où la température lissée sur 72 heures manque.
- La fourchette n'est pas fiable en hiver ni en été. La prédiction écrite avant le test annonçait une fourchette trop étroite en hiver, ce qui s'est confirmé, mais trop large en été, ce qui a été démenti. La corriger serait un nouveau projet, à juger sur des données qui n'ont pas servi ici.
- La règle d'achat est invalidée : un prix de référence fixe ne suffit pas pour décider. Il faudrait au moins le prix du marché de la veille, sous une licence qui permette de le réutiliser.
- Le modèle de la chaîne quotidienne reste celui figé à la fin de la validation, avec sa fourchette : aucun réglage n'a suivi l'ouverture du test.
- Le démarrage automatique dépend des départs programmés de GitHub, qui n'ont aucune heure garantie et peuvent être abandonnés. Si aucun départ n'arrive, aucune alerte ne part : le jour manquant ne se voit qu'après coup, sur la page en ligne. Contournement : lancer la prévision quotidienne à la main depuis l'onglet Actions.
- GitHub coupe les départs programmés d'un dépôt public après 60 jours sans activité, sans définir l'activité. Contournement : vérifier dans l'onglet Actions, environ 50 jours après la dernière modification, que les départs tournent toujours.
- Les 8 jours livrés du 26/11 au 03/12/2026, avant la mise en service de la preuve durable, n'ont que la fiche de leur exécution, à capturer dans la Wayback Machine de l'Internet Archive avant sa suppression par GitHub ([suivi des captures](docs/v1.1-chaine/captures-wayback.md)). La vérification complète d'un ancrage OpenTimestamps demande un nœud Bitcoin.
- La consommation consolidée est publiée sur la plateforme ODRÉ plus tard que prévu. En décembre 2026, le niveau des 52 semaines s'arrête donc un mois plus tôt que celui avec lequel le modèle a été validé, et chaque prévision concernée le signale.

## Versions

| Version | Contenu | État |
|---|---|---|
| v0.0 | Étude de faisabilité : besoin, données, références, critères | [Rapport (PDF)](docs/pdf/day-ahead-load_v0.0_Rapport-de-faisabilite.pdf) |
| v0.1 | Prévision choisie et mesurée sur la validation | [Rapport (PDF)](docs/pdf/day-ahead-load_v0.1_Rapport-prevision-ponctuelle.pdf) |
| v0.2 | Incertitude : réentraînement mensuel, fourchettes à 80 % et 95 % | [Rapport (PDF)](docs/pdf/day-ahead-load_v0.2_Rapport-incertitude.pdf) |
| v0.3 | Décision d'achat et coût des écarts, avec les prix des écarts d'ENTSO-E | [Rapport (PDF)](docs/pdf/day-ahead-load_v0.3_Rapport-decision.pdf) |
| v0.4 | Chaîne quotidienne : prévision publiée chaque jour avant midi, avec sa preuve | [Rapport (PDF)](docs/pdf/day-ahead-load_v0.4_Rapport-chaine-quotidienne.pdf) |
| v1.0 | Ouverture unique du test et verdict sur les quatre critères | [Rapport (PDF)](docs/pdf/day-ahead-load_v1.0_Rapport-test.pdf) |
| v1.1 | Chaîne : preuve durable de l'heure et démarrage automatique, sans dépense | [Rapport (PDF)](docs/pdf/day-ahead-load_v1.1_Rapport-chaine.pdf) |

Chaque version a sa note de décision dans [docs/adr](docs/adr), appelée ADR (de l'anglais *Architecture Decision Record*). Le détail des changements est dans le [CHANGELOG](CHANGELOG.md).

## Technique

Python 3.12, uv, pandas, LightGBM, la bibliothèque `holidays` pour les jours fériés et la bibliothèque `opentimestamps` pour la preuve de l'heure. GitHub Actions fait tourner l'intégration continue (CI), qui relance tous les contrôles à chaque modification, ainsi que la chaîne quotidienne, le niveau mensuel et la mesure de l'heure de publication des calculs météo. Les rapports sont écrits en LaTeX et compilés avec Tectonic. Le code est vérifié par mypy en mode strict, qui contrôle les types de données, et par ruff, qui contrôle le style et les erreurs courantes. Plus de deux cents tests tournent sur des données fabriquées, et toute connexion réseau pendant un test le fait échouer. La CI bloque toute fusion qui ne passe pas. Le projet ne coûte rien : offres gratuites uniquement, avec un plafond d'appels inscrit dans le code.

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
<summary>Reproduire les mesures (téléchargements, table, comparaisons, bilan, preuves, rapports)</summary>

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

# v1.1 : vérification des preuves de chaque jour livré, sans jeton
# (une requête à l'API publique de GitHub par centaine de publications)
git fetch origin donnees/previsions
uv run python scripts/pipeline/verify_proofs.py --depuis 2026-12-04

# v1.1 : bilan de la semaine d'observation (une quinzaine de requêtes sans jeton)
uv run python scripts/pipeline/observation_v1_1.py --depuis 2026-12-05 --jusqu-au 2026-12-11 --hors-semaine 2026-12-04

# Figure et schéma de ce README, puis rapports
uv run python scripts/docs/readme_figure.py
uv run python scripts/docs/readme_diagram.py
cd docs/v0.0-faisabilite && tectonic -X compile v0.0-rapport-de-faisabilite.tex
cd ../v0.1-prevision-ponctuelle && tectonic -X compile v0.1-rapport-prevision-ponctuelle.tex
cd ../v0.2-incertitude && tectonic -X compile v0.2-rapport-incertitude.tex
cd ../v0.3-decision && tectonic -X compile v0.3-rapport-decision.tex
cd ../v0.4-chaine && tectonic -X compile v0.4-rapport-chaine.tex
cd ../v1.0-test && tectonic -X compile v1.0-rapport-test.tex
cd ../v1.1-chaine && tectonic -X compile v1.1-rapport-chaine.tex
```

En dehors des téléchargements, chaque script ne lit que le cache local. Les comparaisons relancées redonnent des fichiers de résultats identiques.

</details>

## Structure du dépôt

```
src/day_ahead_load/              code : téléchargements, table, météo, calendrier, modèles,
                                 références, mesures du bilan, quantiles, preuves
scripts/feasibility/             étude de faisabilité (v0.0)
scripts/modelling/               table, comparaisons et bilan de la v0.1, intervalles de la v0.2
scripts/decision/                prix des écarts et décision d'achat de la v0.3
scripts/pipeline/                chaîne quotidienne, niveau mensuel, artefacts figés, bilan, preuves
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
docs/v1.1-chaine/                rapport LaTeX, bilan de l'observation, vérification des preuves, suivi des captures
docs/pdf/                        rapports compilés
.github/workflows/               CI, prévision quotidienne, niveau mensuel, mesure de la disponibilité ECMWF
```

Les prévisions publiées et leurs preuves vivent sur la branche [`donnees/previsions`](https://github.com/mangnathan/day-ahead-load/tree/donnees/previsions), écrite seulement par les workflows.

## Données

Le projet n'utilise que des données publiques :

- **éCO2mix** (RTE) : consommation nationale et prévision J-1 de RTE, via la plateforme ODRÉ, sous [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/).
- **Open-Meteo** : calculs du modèle IFS d'ECMWF et réanalyse ERA5, sous licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Weather data by Open-Meteo.com](https://open-meteo.com/). ERA5 relève en plus de la licence de Copernicus : contient des informations modifiées du Copernicus Climate Change Service.
- **INSEE** : aires d'attraction des villes 2020, pour le choix des 12 points météo, sous Licence Ouverte 2.0. Source : Insee.
- **ENTSO-E Transparency Platform** : prix des écarts de la France (Imbalance Prices [17.1.G]), données ouvertes à la réutilisation sous licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (liste des données réutilisables du 18/10/2023). Modifications : agrégation et calcul d'un coût indicatif ; seuls des résultats agrégés sont publiés. ENTSO-E ne parraine ni n'approuve ce projet.

Le dépôt ne contient aucune série de consommation ni aucune courbe de RTE, seulement des chiffres agrégés calculés à partir de ces données. Ce projet est indépendant : il n'est ni soutenu ni validé par RTE, ECMWF, Open-Meteo ou ENTSO-E.

## Signaler un problème

Une erreur dans une prévision, un chiffre ou la documentation : ouvrez un ticket dans l'onglet [Issues](https://github.com/mangnathan/day-ahead-load/issues) du dépôt. Une faille de sécurité : suivez [SECURITY.md](SECURITY.md), qui passe par le signalement privé de GitHub, sans ticket public.

## English summary

**What it is.** day-ahead-load forecasts French national electricity consumption for each half-hour of the next day, using only the data available at noon the day before, when an electricity supplier must buy its energy. For each half-hour it gives a central value, the most likely one, and an uncertainty range around it. RTE, the French grid operator, publishes a better forecast, but only after noon, too late for this decision. The latest forecast is shown on a [public page](https://mangnathan.github.io/day-ahead-load/), in French.

**Does it work?** The project was judged once on a test year that played no part in any choice (September 2025 to August 2026), against four criteria set before any model was built. Error is the mean absolute percentage error (MAPE): the average gap between forecast and actual consumption, as a percentage of consumption. Ranges in brackets show what other cuts of the same data would give, by redrawing whole weeks at random 10,000 times.

- **Forecast accuracy: target met, just.** 3.14 % error against 6.42 % when repeating the previous week, so 2.04 times less error, for a target of at least 2 (range 1.66 to 2.51). RTE's forecast, published too late to buy, does better at 2.62 %.
- **Reliability of the uncertainty range: target missed.** The range meant to contain actual consumption 80 % of the time did so 66.1 % of the time, and only 44 % in winter and 55 % in summer. The 95 % range did so 86.3 % of the time.
- **Precision of the range: target met.** On a score that penalises both a range that is too wide and consumption falling outside it, the range is 2.3 times better than one built from the previous week, a clear gain.
- **Purchase rule: target missed, rule dropped.** The rule advised buying slightly less than the central value. For a supplier with a 1 % market share, it cost about 598,000 € more over the year than buying the central value, about 0.13 € per MWh consumed. These amounts are indicative: they rest on a fixed reference price.

One caveat applies to all results: for about 8 of the 12 test months, the weather forecasts are later re-runs by ECMWF, the European weather forecasting centre, which may be slightly better than those available at the time.

**How it works.** A LightGBM model, which adds up 100 small decision trees, is retrained every month on consumption figures already validated by RTE, with calendar features, the recent level of consumption and national weather from 12 points. The uncertainty range comes from the model's past errors at the same half-hour. A daily pipeline on GitHub Actions publishes each forecast once and never rewrites it. Each file carries proof of its time: the run times recorded by GitHub, a locked GitHub release that contains the file, and an OpenTimestamps record of the file's fingerprint in the Bitcoin blockchain, which does not depend on GitHub.

**Method.** Every choice follows a rule written and committed before the computation that settles it. A more complex model is kept only if its gain is clearly larger than chance. The test year was locked in the code until its single opening, and nothing was tuned afterwards.

**Status and limits.** Version 1.1 is complete. It adds the durable proof and an automatic start: GitHub's scheduled runs started 8 to more than 21 hours late, so the pipeline is scheduled every hour, and each run waits for the day's weather or stops if it is too early. Over the observation week (forecasts for 5 to 11 December 2026), all 7 forecasts were computed on time without any manual start, and every file's proofs were complete and checked from a fresh copy without a token. The pipeline keeps running without daily checks; its forecasts feed the real-conditions evaluation, month by month. The verdict rests on a single test year, the uncertainty range is unreliable in winter and summer, and the portfolio is national consumption scaled down.

**Run it.** With Python 3.12 and [uv](https://docs.astral.sh/uv/): `uv sync`, then `uv run pytest`. The forecasts can be read as shown in [Utiliser les prévisions](#utiliser-les-prévisions). Reports, decision records and the decision log are in French.

## Auteur et licence

Projet personnel de Nathan Mang. Code sous licence [MIT](LICENSE).
