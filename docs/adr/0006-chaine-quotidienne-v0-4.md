# ADR 0006 : chaîne quotidienne de la v0.4

- Statut : accepté le 30/11/2026, après relecture du rapport de la v0.4
- Date : 30 novembre 2026
- Version : v0.4

## Contexte

Les versions v0.1 à v0.3 ont mesuré la prévision, sa fourchette et la décision d'achat sur la validation. Elles ne disent pas si l'outil peut produire chaque jour, avant midi la veille, une prévision qu'on peut prouver antérieure à la consommation. La v0.4 construit cette chaîne et l'observe pendant une semaine, sans ouvrir la période de test (01/09/2025 au 31/08/2026), réservée à la v1.0.

Les règles ont été écrites dans le journal des choix avant le code (entrées 27, 28 et 29). Code : `src/day_ahead_load/daily.py`, `frozen.py`, `guard.py` ; scripts : `scripts/pipeline/` ; workflows : `.github/workflows/prevision-quotidienne.yml`, `niveau-mensuel.yml` ; artefacts figés : `artefacts/v0.4/` ; prévisions publiées : branche `donnees/previsions`.

## Décision

**Test fermé.** La chaîne tourne avec un modèle, une fourchette et un quantile d'achat figés à la fin de la validation : le modèle de configuration A17 entraîné du 01/01/2017 au 31/08/2025, la fourchette tirée des résidus de la procédure mensuelle du 01/09/2024 au 31/08/2025, et q = 0,4616 avec l'étiquette « règle de la v0.3, non validée ». Leurs empreintes sha256 et le commit qui les a fabriqués sont enregistrés ; ils sont refabriqués à l'identique, octet par octet. En empoisonnant les consommations de la période de test, ces trois artefacts restent identiques : le niveau des 52 semaines est le seul chemin par lequel une consommation du test entre dans la chaîne, et elle n'y est jamais comparée à une prévision. Les fonctions qui calculent une erreur refusent tout jour de la période de test tant que `guard.TEST_OPEN` est faux.

**Chaîne.** Chaque jour, la chaîne prévoit les 48 demi-heures du lendemain avec le calcul ECMWF de 00 UTC de la veille, une fois déposé depuis 2 h et servi par l'API d'Open-Meteo, sinon avec le calcul de secours de l'ADR 0002. Elle écrit une seule prévision par jour livré, jamais écrasée, ou une absence motivée si une entrée manque. Chaque fichier contient la prévision centrale, cinq quantiles, le volume au quantile q, les calculs météo utilisés, le niveau des 52 semaines et sa règle, les empreintes des artefacts et l'étiquette « prévisions produites par ce projet, pas des données RTE ».

**Preuve d'antériorité.** L'horodatage de Git ne prouve rien. Chaque fichier enregistre l'identifiant de l'exécution GitHub, son heure de départ et l'heure de fin de l'étape de prévision, lues par l'API de GitHub, ainsi que l'empreinte sha256 du contenu, aussi écrite dans le journal de l'exécution. Une prévision terminée après midi, heure de Paris, la veille, est « en retard ».

**Niveau des 52 semaines.** Calculé chaque mois à partir du consolidé d'ODRÉ (règle M+3), recalculé les 2, 9, 16 et 23 sans jamais changer une valeur publiée ni rattraper une décision passée (entrée 28). Quand le consolidé attendu n'est pas publié, repli sur les 52 semaines arrêtées au dernier mois consolidé publié, avec la règle écrite à côté de chaque niveau (entrée 29). C'est le cas de décembre 2026 : le consolidé s'arrête au 31/08/2026, et les 31 niveaux de décembre valent 51 026,9 MW, le niveau de novembre, même fenêtre.

**Sécurité.** Le jeton d'écriture de GitHub n'est jamais gardé dans la copie du dépôt et n'est donné qu'aux étapes qui lisent les heures de GitHub ou poussent sur la branche de données, jamais à celles qui téléchargent ou traitent des données externes. La poussée ignore les hooks de Git qu'une étape précédente aurait pu déposer. Actions et pre-commit sont référencés par SHA, et un test vérifie ces règles. Une panne ou une annulation ouvre un seul ticket, fermé au retour à la normale.

**Déclenchement : à la main jusqu'à la v0.5.** Voir le résultat ci-dessous.

## Résultat de la semaine d'observation (25/11 au 30/11/2026)

Chiffres lus sur GitHub (fichiers de la branche de données et liste des exécutions).

| Jour livré | Fin du calcul (heure de Paris) | Marge avant midi la veille | Statut |
|---|---|---|---|
| 26/11 | 25/11, 13 h 30 | −90 min | en retard (premier essai) |
| 27/11 | 26/11, 11 h 41 | +19 min | à l'heure |
| 28/11 | 27/11, 12 h 57 | −57 min | en retard |
| 29/11 | 28/11, 14 h 19 | −139 min | en retard |
| 30/11 | 29/11, 10 h 13 | +107 min | à l'heure |
| 01/12 | 30/11, 11 h 42 | +18 min | à l'heure |

- **Le calcul est fiable.** 6 jours livrés sur 6, 48 demi-heures chacun, aucune absence, aucun échec, aucun calcul de secours. L'étape de prévision dure de 31 à 140 secondes. La première exécution, le 25/11, avait été annulée au bout de 20 minutes par des appels lents vers Open-Meteo ; les délais courts et l'alerte sur annulation l'ont corrigé le jour même.
- **Le déclenchement planifié de GitHub ne tient pas l'échéance.** Les 8 départs planifiés de la prévision ont démarré entre 8,3 et 10,1 heures après l'heure prévue (de 17 h 55 à 19 h 58, heure de Paris), et les 5 de la mesure de disponibilité ECMWF entre 8,3 et 9,9 heures après. Aucun n'a servi : toutes les prévisions ont été lancées à la main, et 3 sur 6 sont arrivées après midi. La documentation de GitHub prévient que ces départs peuvent être retardés en période de forte charge, voire abandonnés.

**Choix du déclencheur.** Trois options ont été vérifiées puis écartées pour la v0.4 :

- un service externe gratuit qui lance le workflow par l'API de GitHub (cron-job.org) : ses propres conditions d'utilisation demandent de ne pas lui confier de secret dans les en-têtes, et son exploitant n'est pas identifié. Surtout, le jeton le plus limité qui puisse lancer un workflow permet aussi de supprimer des exécutions et leurs journaux, c'est-à-dire la preuve d'antériorité ;
- une tâche planifiée sur un ordinateur personnel : il n'est pas allumé tous les matins avant 10 h ;
- plus de départs planifiés sur GitHub : le retard mesuré touche tous les départs de la même façon.

La v0.4 garde donc un **déclenchement à la main** chaque matin, avant 11 h. Le calcul, la preuve et la publication restent automatiques.

## Conséquences

- La chaîne produit une prévision vérifiable chaque jour, à condition qu'une personne la lance. La part de prévisions à l'heure dépend de cette personne, pas du calcul.
- Les prévisions archivées par la chaîne, à partir du jour livré du 26/11/2026, forment le test prospectif : leurs erreurs seront calculées à la publication de leur consolidé, sans jamais toucher la période de test.
- Les prévisions de décembre 2026 utilisent un niveau de repli, repérable par sa règle dans chaque fichier.

## Points ouverts

1. **Déclencheur automatique fiable, en v0.5.** Comparer une exécution sur AWS en offre gratuite, si elle est possible sans carte bancaire (à vérifier), et un déclencheur local, avec la contrainte que la preuve reste établie par un tiers.
2. **Conservation de la preuve.** Depuis le 01/10/2026, GitHub supprime après 90 jours au plus, pour un dépôt public, les exécutions elles-mêmes, et pas seulement leurs journaux. Les heures enregistrées par GitHub ne seront donc plus vérifiables quand le consolidé permettra d'évaluer les prévisions. Il faut, avant l'expiration de la première exécution (vers le 23/02/2027), archiver la preuve par un moyen durable, par exemple un horodatage indépendant de l'empreinte de chaque prévision.
3. **Niveau de repli.** L'écart entre un niveau de repli et le niveau M+3 n'a pas été mesuré sur la validation.
4. **Héritages des versions précédentes.** La fourchette vient de modèles plus anciens que le modèle figé ; q reste une règle non validée ; la dérive saisonnière du biais (v0.3) n'est pas corrigée ; les prix des écarts d'ENTSO-E dans la chaîne sont reportés à la v0.5.
