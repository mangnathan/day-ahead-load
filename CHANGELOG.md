# Changelog

Les évolutions notables du projet sont notées ici, selon le format [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/). Chaque version correspond à une étape du projet et porte un tag Git (`v0.0`, `v0.1`, etc.).

## [Non publié]

### Modifié
- Page de démonstration plus lisible (journal des choix, entrée 35) : une phrase sous le titre dit ce que fait le projet, avec un lien vers le README ; l'historique montre les 7 jours les plus récents, les plus anciens restent sur la page, avec leur preuve, dans un bloc replié ; l'encadré sur la règle d'achat abandonnée devient une ligne de « À savoir ». La sécurité de la page ne change pas.

## [v1.1] — 2026-12-15

Chaîne autonome (ADR 0008). Les deux critères fixés avant le code sont atteints sur la semaine d'observation, jours livrés du 05 au 11/12/2026 : 7 prévisions sur 7 calculées par un départ programmé, de 2 h 07 à 2 h 28 avant midi, sans lancement manuel ni météo de secours ; pour chaque jour, une publication verrouillée identique au fichier et un ancrage OpenTimestamps complet en 1,6 à 7,8 heures. Les départs programmés continuent après la v1.1, sans vérification quotidienne. Le modèle, la fourchette et les résultats de la v1.0 ne changent pas.

### Ajouté
- Résultats de la semaine d'observation (`docs/v1.1-chaine/data/observation.json`) et vérification des preuves depuis une copie neuve du dépôt public, sans jeton, dernier critère de l'entrée 32 (`docs/v1.1-chaine/data/verification-copie-neuve.json`) : 13 jours livrés vérifiés, du 04 au 16/12/2026, aucun non conforme.
- ADR 0008 et rapport de la v1.1 : règles, semaine d'observation, verdicts, décision de garder les départs programmés, limites et points ouverts.
- Suivi des captures dans la Wayback Machine des fiches d'exécution des 8 jours livrés sans preuve durable, du 26/11 au 03/12/2026 (`docs/v1.1-chaine/captures-wayback.md`), demandé par la règle 7 de l'entrée 32. Le jour livré du 03/12, calculé avant la fusion de la v1.1, en fait partie.

- Preuve durable de l'heure de chaque fichier publié par la chaîne (journal des choix, entrée 32), parce que GitHub efface les fiches d'exécution après 90 jours : une publication GitHub verrouillée par jour livré, qui contient le fichier, et un ancrage OpenTimestamps de son empreinte dans `preuves/` sur la branche de données, complété par les exécutions suivantes. La preuve tourne après la publication et ne la bloque jamais ; au plus 10 appels aux calendriers par exécution. Script de vérification sans jeton (`scripts/pipeline/verify_proofs.py`) et tests sur un calendrier factice.

- Démarrage automatique de la chaîne (journal des choix, entrée 33 et son complément du 02/12/2026), parce que GitHub a retardé ses départs programmés de 8 à 21 h 38 : un départ programmé par heure, toute la journée. Chaque départ s'arrête si le jour est déjà traité ou s'il reste plus de 4 heures avant la limite, attend sinon la météo du jour en la vérifiant toutes les 10 minutes, et n'applique le calcul de secours qu'à la limite, 30 minutes avant midi, heure de Paris. Chaque prévision enregistre si son départ était programmé ou manuel, l'heure prévue du départ et la durée de l'attente.
- Bilan de la semaine d'observation de la v1.1 (`scripts/pipeline/observation_v1_1.py`) : pour chaque jour livré, le départ qui a calculé, son retard, l'attente, le statut, les deux preuves et le délai de l'ancrage complet, lu sur l'API publique de GitHub et jamais sur la date d'un commit ; puis les verdicts des entrées 32 et 33. Un jour sans fichier compte comme un échec des deux chantiers.

### Modifié
- Chaîne quotidienne : la distinction entre premier et second départ disparaît. Le 02/12/2026, un second départ arrivé à 6 h 53 UTC avait calculé la prévision du 03/12 avec la météo de secours, faute d'attendre la météo du jour.
- README relu selon les guides de rédaction de GitHub et de Make a README : chaque terme expliqué à sa première apparition (erreur moyenne, fourchette à 80 %, valeur centrale, ECMWF, UTC, CI, notes de décision), nouvelles sections « Utiliser les prévisions », avec un exemple vérifié sur un fichier publié, et « Signaler un problème », chiffres de la validation repliés, retards de GitHub corrigés (8 à 13 heures, le départ du 30/11/2026 compris), résumé anglais réorganisé en sections courtes. Schéma du README sans le volume d'achat, abandonné après le test. Aucun chiffre de résultat ne change.
- Page de démonstration (journal des choix, entrée 34) : chaque jour qui a son fichier de preuve mène à sa publication verrouillée, qui dure, au lieu de la fiche d'exécution que GitHub efface après 90 jours ; les 8 jours antérieurs à la preuve gardent leur fiche. La phrase sous l'historique, qui disait la chaîne lancée à la main, dit maintenant qu'elle démarre seule, avec ses deux preuves. La construction de la page ne fait toujours aucun appel réseau.
- README à la clôture de la v1.1 : état, verdicts de la semaine d'observation, fin de la vérification quotidienne, limites nouvelles (jour manqué sans alerte, départs coupés après 60 jours sans activité, 8 jours à capturer) et lien vers le rapport. La commande de vérification des preuves part du 04/12/2026, premier jour livré qui en a.

## [v1.0] — 2026-12-01

Ouverture unique de l'année de test (du 01/09/2025 au 31/08/2026) et verdict sur les quatre critères fixés avant tout modèle (ADR 0007). Précision de la prévision atteinte de justesse (3,14 %, 2,04 fois moins d'erreur que de répéter la semaine précédente) ; fourchette précise mais trop étroite (66,1 % et 86,3 % au lieu de 80 % et 95 %) ; règle d'achat plus chère que la prévision centrale, abandonnée. Étiquette de tous les résultats : météo prévue rejouée sur environ 8 mois sur 12, avantage possible.

### Ajouté
- Protocole d'ouverture du test (journal des choix, entrée 31), écrit avant le script et poussé avant toute ouverture, avec la formulation en clair des verdicts.
- Script d'ouverture du test (`scripts/evaluation/open_test.py`) : essai à blanc sur la validation qui retrouve exactement les chiffres publiés, puis exécution unique sur le test, qui refuse de réécrire son résultat. Résultat commité tel quel dans `docs/v1.0-test/data/ouverture-test.json`, avec les compléments par trimestre, saison, tranche horaire et l'écart à chaque référence.
- ADR 0007 et rapport de la v1.0 : déroulement de l'ouverture, verdicts, prédictions écrites avant le test (deux confirmées, une démentie), deux hypothèses sur la fourchette, ce que le projet peut affirmer.
- Page de démonstration (journal des choix, entrée 30) : la prévision du lendemain avec sa fourchette, le volume d'achat pour un fournisseur à 1 % de part de marché, l'historique des prévisions avec le lien vers leur preuve GitHub, et un tableau de fiabilité mois par mois en conditions réelles, vide tant que la consommation validée n'est pas publiée. Site fixe sur GitHub Pages, sans JavaScript ni cookie ; construit par un job sans droit d'écriture et publié par un job séparé. En ligne depuis le 30/11/2026 à l'adresse https://mangnathan.github.io/day-ahead-load/, lien en tête du README.

### Modifié
- Garde du test ouvert (`guard.TEST_OPEN`). Une fois le test ouvert, les mois du test déjà publiés entrent dans l'apprentissage des modèles mensuels, jamais au-delà de la fin du mois M − 4 ; un test le vérifie.
- Page de démonstration après le verdict : plus de volume d'achat, remplacé par « Règle d'achat invalidée sur l'année de test », avec son coût indicatif ; la couverture de la fourchette en hiver et en été sur le test ; la fiabilité citée sur le test (3,14 %), puis sur la validation. Le modèle figé et le format des fichiers publiés ne changent pas.
- Figure du README : le titre donne le message, les prévisions disponibles à midi sont séparées de celles de RTE, publiées après midi, et les libellés sont en mots simples. Elle montre désormais l'année de test (3,14 %, 2,04 fois moins d'erreur que de répéter la semaine précédente) au lieu de la validation.
- README : état de la v1.0, verdict du test en tête des résultats, limites et résumé anglais mis à jour.

### Corrigé
- La phrase en clair de la décision d'achat parlait d'« un gain de −14 794 € » quand tout l'intervalle est une perte. Le générateur de phrases est corrigé ; le fichier de résultats du test reste tel quel, et la phrase juste est dans l'ADR 0007.
- Premier lancement du test arrêté avant tout résultat : une sécurité refusait toute ligne du test à l'entraînement, contrairement au protocole. Corrigée sans toucher au modèle, à la fourchette ni à q.

## [v0.4] — 2026-11-30

Chaîne quotidienne, observée du 25 au 30/11/2026, test fermé (ADR 0006). Calcul fiable, 6 jours livrés sur 6 ; les départs planifiés de GitHub arrivent 8 à 10 heures trop tard, la chaîne est donc lancée à la main jusqu'à la v0.5.

### Ajouté
- Chaîne quotidienne de la v0.4 : un workflow prévoit chaque jour, avant midi heure de Paris la veille, les demi-heures du lendemain (prévision centrale, cinq quantiles, volume au quantile q étiqueté « règle de la v0.3, non validée ») et les écrit sur la branche `donnees/previsions`, avec l'identifiant de l'exécution, les heures enregistrées par GitHub, le statut « à l'heure » ou « en retard » et l'empreinte sha256 du contenu. Deux départs par jour, calcul de secours, une seule prévision par jour livré, absence motivée si une entrée manque, un seul ticket d'alerte à la fois.
- Artefacts figés à la fin de la validation (modèle entraîné jusqu'au 31/08/2025, fourchette tirée des 12 derniers mois de résidus de la validation), avec leurs empreintes et le commit qui les a fabriqués ; refabriqués à l'identique octet par octet.
- Garde du test : aucune erreur sur la période de test ne peut être calculée avant la v1.0 ; un test vérifie qu'empoisonner les consommations du test ne change ni le modèle figé, ni la fourchette, ni q, et que le niveau des 52 semaines est le seul chemin d'une consommation du test.
- Niveau mensuel des 52 semaines, publié comme une moyenne, recalculé les 2, 9, 16 et 23 du mois sans jamais réécrire une valeur publiée ni rattraper une décision passée.
- Repli du niveau (journal des choix, entrée 29) : si le consolidé attendu par la règle M+3 n'est pas publié, le niveau se calcule sur les 52 semaines arrêtées au dernier mois consolidé publié, et la règle de chaque niveau est publiée avec lui et avec la prévision. C'est le cas de décembre 2026, le consolidé d'ODRÉ s'arrêtant encore au 31/08/2026.
- Bilan reproductible de la semaine d'observation (`scripts/pipeline/observation_summary.py`), lu sur l'API publique de GitHub ; ADR 0006 et rapport de la v0.4.
- Schéma du README en SVG, clair et sombre, à la place du diagramme Mermaid, que GitHub dessine avec un script qui peut ne pas se charger.

### Modifié
- README : état de la v0.4, résultats de la chaîne, nouvelles limites, mentions de source complètes (Open-Meteo et Copernicus pour ERA5, Insee, ENTSO-E avec les modifications apportées), intervalles des prévisions corrigées de RTE.

### Sécurité
- Le jeton d'écriture de GitHub n'est plus gardé dans la copie de la branche de données : seule l'étape qui pousse le reçoit, pas celles qui téléchargent des données externes. Cela vaut pour les trois workflows qui écrivent sur une branche de données, et la CI ne garde plus son jeton non plus.
- Un test vérifie les règles des workflows : actions référencées par l'empreinte de leur commit, aucun jeton gardé par un checkout, aucun déclencheur qui donne des droits d'écriture à du code de fork, valeurs extérieures passées par variables d'environnement.
- `SECURITY.md` : comment signaler une faille en privé, ce qui est exposé et les mesures en place.
- Durcissement après l'audit : la lecture des heures de GitHub est séparée du script qui réécrit la prévision, qui tourne sans jeton ; les sorties d'étape passent par des variables d'environnement ; les poussées ignorent les hooks de Git déposés dans la copie du dépôt ; `.gitignore` couvre les variantes du fichier de secrets ; pre-commit est épinglé par SHA.

### Corrigé
- Chaîne quotidienne : la première exécution sur GitHub, le 25/11/2026, a été annulée après 20 minutes, bloquée par des appels lents vers l'API d'Open-Meteo, sans ouvrir de ticket. Les appels de la chaîne ont maintenant un délai de 20 secondes et une seule nouvelle tentative après 30 secondes, un budget de temps de 10 minutes au-delà duquel la chaîne écrit une absence motivée, et l'alerte se déclenche aussi sur une annulation.

## [v0.3] — 2026-11-25

Décision d'achat mesurée sur la validation, test fermé (ADR 0005).

### Ajouté
- Décision d'achat de la v0.3 : prix des écarts d'ENTSO-E téléchargés (31 appels, aucun refus), quantile du vendeur de journaux selon le sens de l'écart (q = 0,46 sur janvier-août 2025), coût de chaque écart au prix de sa période de règlement. Avec un prix de référence fixe, acheter au quantile ne se distingue pas d'un achat à la prévision centrale ; la décision est très sensible à ce prix. ADR 0005 et rapport de la v0.3.
- Client des prix des écarts d'ENTSO-E (17.1.G, France) pour la v0.3 : 31 appels estimés avant tout appel, plafond local de 100 par jour, arrêt définitif au premier refus de quota, appel de contrôle avant le téléchargement, jeton lu dans `.env` et jamais écrit ni affiché (test dédié). `.env.example` documente la clé.

### Corrigé
- L'ADR 0001 avait pris le « processus unique Ecarts » de RTE du 05/10/2024, qui fusionne deux traitements des données de comptage, pour un passage à un prix d'écart unique. Les prix des écarts restent doubles ; la correction est écrite dans l'ADR 0005, sans réécrire l'ADR 0001.

## [v0.2] — 2026-11-24

Incertitude autour de la prévision, mesurée sur la validation, test fermé (ADR 0004).

### Ajouté
- Incertitude de la v0.2 : réentraînement mensuel appliqué à la validation (18 modèles, entraînement jusqu'à la fin du mois M − 4, garde-fou testé), quantiles 0,025 à 0,975 par les résidus passés de la demi-heure (Q1), retenu selon la règle écrite avant le calcul : couverture 77,5 % et 94,2 % sur l'évaluation, pinball 288 MW contre 831 MW pour la référence J-7. 13 comparaisons sur la validation.
- Limite constatée de la v0.1 : A17 a appris sur des consommations consolidées publiées après les premiers jours de validation (15/03 au 01/06/2024). Écart mesuré avec la procédure mensuelle sur mars-juin 2024 : −0,012 point de MAPE, non distinguable du bruit.
- ADR 0004 (incertitude de la v0.2) et rapport de la v0.2 en LaTeX, avec la couverture par saison et une prédiction écrite avant le test : couverture trop basse en hiver et trop haute en été.
- Test automatique : les résidus des 15 et 16/03/2024, sans température lissée sur 72 h au début de l'archive de météo prévue, n'entrent dans aucune fenêtre de calibration du test.

### Modifié
- Prévision ponctuelle officielle : A17 réentraîné chaque mois, MAPE de validation 2,667 % (2,617 % pour le modèle figé de la v0.1) et rapport à J-7 de 0,441. README mis à jour : état, résultats, figure, versions.

## [v0.1] — 2026-11-24

Prévision ponctuelle choisie sur la validation, test fermé (ADR 0003). L'étude de faisabilité (v0.0) n'a pas reçu de tag propre : ses entrées sont incluses dans cette version.

### Ajouté
- Table de données de la v0.1 à la demi-heure (ADR 0002) : cible consolidée ou définitive, calendrier (jours fériés par la bibliothèque `holidays`, lundi de Pentecôte, ponts, période de Noël), météo nationale passée à la demi-heure et vue à midi la veille (ERA5 à l'entraînement, calculs ECMWF de 00 UTC ensuite, y compris dans les lissages, avec calcul de secours dont chaque utilisation est enregistrée), niveau des 52 dernières semaines consolidées publiées. Cible du test masquée par défaut.
- Journal des choix de la v0.1 : modèle LightGBM figé (réglages par défaut, graine fixée), règles écrites avant chaque calcul, compteur des comparaisons faites sur la validation.
- Série IFS historique d'entraînement (2017 → 2024-03-14), pour la comparaison des sources météo.
- Comparaison des sources météo et de la durée de l'entraînement (5 modèles sur la validation) : test de bruit par différence appariée de MAPE et bootstrap par blocs d'une semaine, correction de l'écart moyen IFS − ERA5. ERA5 retenu, entraînement à partir du 01/01/2017.
- Comparaison des familles et des variantes du niveau sur la grille complète (régression linéaire avec interactions température × tranche horaire et × mois, LightGBM ; sans niveau, niveau en variable, rapport), 10 comparaisons au total sur la validation. LightGBM avec le niveau en variable retenu.
- Bilan de la v0.1 sur la validation, sans modifier le modèle : position face aux références de la v0.0 avec intervalles par blocs, rapport au naïf J-7 (indication, pas le critère), borne de la météo parfaite, erreurs par saison, température, heure et type de jour, pires jours, importance des variables. ADR 0003 (modèle de la v0.1) et rapport de la v0.1 en LaTeX.
- CI GitHub Actions bloquante sur chaque PR et chaque push sur `main` : installation depuis `uv.lock`, ruff, mypy strict et pytest. Actions épinglées sur un SHA de commit.
- Garde-fou des tests : toute connexion réseau pendant un test échoue ; les tests ne tournent que sur des données fictives.
- Étude de faisabilité : mesures de l'historique éCO2mix, diagnostic de la prévision J-1 de RTE (alignement, changements d'heure, biais mensuel), références simples sous la règle de midi la veille, choix des poids de l'indice national de température.
- Points météo : 12 points fixés sur les aires d'attraction des villes de l'INSEE, contrôle terrestre des mailles et de la convention du rayonnement.
- Téléchargement de la météo Open-Meteo (ERA5, IFS historique, calculs ECMWF de 00 UTC) sous plafond local de 8 000 appels par jour, avec arrêt définitif au premier refus de quota.
- Workflow planifié, séparé de la CI, qui mesure chaque jour l'heure de disponibilité du calcul ECMWF (un appel par jour au plus, arrêt définitif au premier refus de quota) et l'écrit sur la branche `donnees/disponibilite-ecmwf`.
- Clôture de l'étude de faisabilité : questions de Cagan, prémortem, décision de go dégradé, ADR 0001 (cible, règles de disponibilité, étiquettes, découpage, critères de réussite et d'échec, fonction de coût) et rapport de faisabilité en LaTeX.
- Résumé de travail de l'étude de faisabilité : choix de la pondération de l'indice de température, licences des données ENTSO-E (conditions de 2023, liste du 18/10/2023), options de la fonction de coût.

### Modifié
- Convention de la demi-heure : (t − 15 min, t + 15 min] retenue à la place de (t − 30 min, t] par une mesure dans l'entraînement seulement, selon la règle fixée avant le calcul (écart relatif de 2,1 %, signal fragile noté dans l'ADR 0002).
- Mesure quotidienne de la disponibilité ECMWF : elle vise le calcul de 00 UTC, celui de la règle de midi. Lecture de l'API à 9 h UTC avec le calcul lu et l'adresse du serveur atteint, et lecture du fichier propre au calcul de 00 UTC sur la copie AWS (heure de dépôt). Nouveau fichier `disponibilite-ecmwf-00utc.csv`.
- Règle de disponibilité de la météo prévue : dépôt sur AWS + 2 h, vérifiée sur 95 calculs de 00 UTC, en heure d'été comme en heure d'hiver.
- Mesure quotidienne de la disponibilité ECMWF : lecture de l'API (référence) et de la copie publique d'Open-Meteo sur AWS, dans une même ligne avec le statut de chacune, et écart entre les deux les jours où les deux répondent. Nouveau fichier `disponibilite-ecmwf.csv` ; l'ancien est gardé comme historique.

### Corrigé
- Mesure quotidienne de la disponibilité ECMWF : la première exécution planifiée a échoué sur un délai de connexion dépassé. Une coupure réseau ou une réponse 5xx donne maintenant lieu à une seule nouvelle tentative après 2 minutes ; un deuxième échec écrit une ligne « échec » datée au lieu de faire échouer le workflow.
