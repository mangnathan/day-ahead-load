# ADR 0008 : preuve durable et démarrage automatique de la v1.1

- Statut : proposé le 15/12/2026, à accepter après relecture du rapport de la v1.1
- Date : 15 décembre 2026
- Version : v1.1

## Contexte

La v0.4 (ADR 0006) a laissé deux chantiers ouverts sur la chaîne quotidienne, que l'ADR 0007 a regroupés sous le nom de v1.1 :

- **la preuve de l'heure ne durait pas.** Chaque prévision publiée prouvait son antériorité par la fiche de son exécution sur GitHub. Depuis le 01/10/2026, GitHub supprime ces fiches 90 jours au plus après l'exécution, pour un dépôt public. Les prévisions ne seront évaluées qu'à la publication de la consommation consolidée, c'est-à-dire validée par RTE après coup, plusieurs mois après : leur preuve aurait disparu avant ;
- **la chaîne ne démarrait pas seule à l'heure.** Les départs programmés de GitHub arrivaient 8 à 10 heures en retard, et une personne lançait la chaîne chaque matin.

Les règles ont été écrites dans le journal des choix avant le code : entrée 32 pour la preuve, entrée 33 pour le démarrage, avec son complément du 02/12/2026 et l'ajout du 03/12/2026 qui fixe la semaine d'observation. La v1.1 ne touche ni au modèle, ni à la fourchette, ni à q : le compteur de comparaisons sur la validation reste à 13. Code : `src/day_ahead_load/proof.py`, `observation.py` ; scripts : `scripts/pipeline/verify_proofs.py`, `observation_v1_1.py` ; workflow : `.github/workflows/prevision-quotidienne.yml` ; résultats : `docs/v1.1-chaine/data/`.

## Décision

**Deux preuves pour chaque fichier publié** (entrée 32), ajoutées après la publication et qui ne la bloquent jamais :

- une **publication GitHub verrouillée** par jour livré, de tag `preuve-AAAA-MM-JJ`, qui contient le fichier publié octet pour octet. Une publication verrouillée ne peut plus être modifiée ni supprimée, et son tag ne peut être ni déplacé ni réutilisé. L'heure de dépôt de la pièce jointe, enregistrée par GitHub, est la preuve précise ;
- un **ancrage OpenTimestamps** de l'empreinte sha256 du fichier (une signature du contenu, qui change si un seul octet change). Des serveurs gratuits, sans compte, inscrivent cette empreinte dans un bloc de la chaîne Bitcoin : la preuve atteste que le fichier existait avant ce bloc, avec une précision de quelques heures, sans dépendre de GitHub. Elle est écrite dans `preuves/` sur la branche de données, puis complétée par une exécution suivante.

Un script lit, sans jeton, chaque fichier publié et vérifie ses deux preuves. La vérification du bloc dans la chaîne Bitcoin demande un nœud Bitcoin et n'est pas faite par le script.

**Un départ programmé par heure, toute la journée** (entrée 33 et complément du 02/12/2026). Chaque départ appelle « limite » l'instant situé 30 minutes avant midi, heure de Paris, la veille du jour livré. Il s'arrête si le jour est déjà traité, calcule si la météo du jour est disponible, s'arrête sans rien écrire s'il reste plus de 4 heures avant la limite, et sinon attend la météo en la vérifiant toutes les 10 minutes. La météo de secours, la prévision météo antérieure la plus récente, n'est utilisée qu'à la limite. Un seul calcul tourne à la fois. Le lancement manuel reste possible ; s'il faut y recourir, le jour compte comme un échec du démarrage automatique.

**Les départs programmés continuent après la v1.1** (décidé le 15/12/2026). La chaîne reste en service sans action quotidienne : la page de démonstration reste à jour, et les prévisions archivées alimentent le test prospectif de l'ADR 0001, c'est-à-dire l'évaluation en conditions réelles, faite mois par mois à la publication de la consommation consolidée. Les machines de GitHub Actions sont gratuites pour un dépôt public. La vérification quotidienne de 11 h s'arrête.

## Résultat de la semaine d'observation (jours livrés du 05 au 11/12/2026)

Chiffres lus dans l'historique Git de la branche de données et sur l'API publique de GitHub par `scripts/pipeline/observation_v1_1.py`, le 15/12/2026 (`docs/v1.1-chaine/data/observation.json`). Heures de Paris ; la limite de midi tombe à 11 h UTC en hiver.

| Jour livré | Départ réel (la veille) | Retard sur l'heure programmée | Attente de la météo | Fin du calcul | Marge avant midi | Ancrage complet après |
|---|---|---|---|---|---|---|
| 05/12 | 07 h 44 | 0,1 h (ou 24,1 h) | 110 min | 09 h 36 | 2 h 24 | 7,8 h |
| 06/12 | 09 h 21 | 7,7 h | 10 min | 09 h 31 | 2 h 28 | 2,5 h |
| 07/12 | 09 h 04 | 7,5 h | 30 min | 09 h 35 | 2 h 25 | 2,2 h |
| 08/12 | 09 h 52 | 8,2 h | 0 min | 09 h 53 | 2 h 07 | 1,6 h |
| 09/12 | 07 h 32 | 10,9 h | 120 min | 09 h 33 | 2 h 27 | 2,7 h |
| 10/12 | 08 h 06 | 8,5 h | 90 min | 09 h 38 | 2 h 22 | 3,3 h |
| 11/12 | 08 h 06 | 13,5 h | 90 min | 09 h 38 | 2 h 22 | 2,2 h |

- **Démarrage automatique : réussite, 7 jours sur 7.** Chaque prévision a été calculée par un départ programmé, avant midi, sans lancement manuel ni météo de secours. Le critère de réussite de l'entrée 33 est atteint.
- **Preuve durable : réussite.** Pour chaque jour, la publication est verrouillée, l'empreinte de sa pièce jointe égale celle du fichier publié, le dépôt suit la fin du calcul de quelques secondes, et l'ancrage OpenTimestamps est complet en 1,6 à 7,8 heures, sous la limite de 48 heures. Le script de vérification passe depuis une copie neuve du dépôt public, sans jeton : 13 jours vérifiés, du 04 au 16/12/2026, aucun non conforme (`docs/v1.1-chaine/data/verification-copie-neuve.json`). Tous les critères de réussite de l'entrée 32 sont atteints.
- **Jour hors semaine.** Le 04/12, lancé à la main pour la raison donnée par l'ajout du 03/12/2026, a ses deux preuves, complètes en 2,9 heures.
- **Départs reçus.** Pour 24 départs programmés par jour, GitHub en a lancé de 14 à 25 par jour du 03 au 11/12/2026 ; plus de 24 un jour signifie que des départs en retard de la veille arrivent ce jour-là. Les départs qui ont calculé avaient de 7,5 à 13,5 heures de retard, hors le cas ambigu du 05/12. 9 départs ont été annulés par GitHub sur la période, parce qu'un autre départ du même groupe tournait déjà : c'est le comportement attendu.

## Conséquences

- La chaîne produit chaque jour, sans intervention, une prévision publiée avant midi la veille, avec une preuve de son heure qui survit à la suppression des fiches d'exécution par GitHub.
- La preuve précise reste fournie par GitHub. Si le dépôt était supprimé, seul l'ancrage OpenTimestamps resterait, avec une précision de quelques heures.
- La prévision ne manque que si GitHub abandonne ou retarde fortement tous les départs qui tombent dans les 4 heures avant la limite. Le lancement manuel reste alors le recours. Personne ne vérifie plus la chaîne chaque matin : le ticket d'alerte s'ouvre quand une exécution échoue ou est arrêtée en cours de route, mais pas quand aucun départ n'arrive. Un jour manqué de cette façon ne serait vu qu'après coup, sur la page de démonstration ou dans le bilan.

## Points ouverts

1. **Départs coupés après 60 jours sans activité.** Dans un dépôt public, GitHub désactive les départs programmés après 60 jours sans activité, sans définir l'activité. Le dernier commit sur la branche principale date du 04/12/2026. On ne sait pas si les écritures quotidiennes sur la branche de données comptent, ni, faute de définition, si la fusion de cette clôture repousse l'échéance. À surveiller dans l'onglet Actions environ 50 jours après la dernière fusion.
2. **Captures des fiches d'exécution des jours livrés du 26/11 au 03/12/2026.** Ces 8 jours n'ont pas de preuve durable. Leur fiche d'exécution doit être capturée dans la Wayback Machine avant sa suppression, entre le 23/02 et le 02/03/2027. Une capture est faite (26/11), sept restent à faire, suivies dans `docs/v1.1-chaine/captures-wayback.md`. Le jour livré du 03/12 en fait partie : il a été calculé le 02/12 au matin, avant la fusion de la v1.1, donc sans preuve durable.
3. **Retard d'un départ connu à 24 heures près.** Le bilan mesure le retard depuis la dernière heure programmée qui précède le départ. Un départ très retardé peut donc porter un retard faux de 24 heures : c'est le cas possible du 05/12 (0,1 h ou 24,1 h). Les verdicts ne dépendent pas de ce retard.
4. **Séparation du calcul et de l'enregistrement** (ADR 0007, point 5) : non traitée par la v1.1.
5. **Héritages des versions précédentes** (ADR 0007, points 1 à 4) : fourchette sensible à la saison, biais saisonnier, règle d'achat abandonnée, test prospectif à évaluer à la publication de la consommation consolidée.
