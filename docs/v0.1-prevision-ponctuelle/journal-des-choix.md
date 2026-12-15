# Journal des choix de la v0.1

Chaque choix fait en regardant des résultats est noté ici, daté, avec sa règle écrite avant le calcul. Le compteur « comparaisons sur la validation » donne le nombre de modèles déjà évalués sur la validation au moment de l'entrée : plus il grandit, plus le résultat de validation du modèle retenu devient optimiste, et le test, ouvert une seule fois en v1.0, sert à mesurer cet effet. Les mesures faites à l'intérieur de l'entraînement ne touchent pas à la validation et sont comptées à part.

## 1. Modèle figé pour les comparaisons — 17/11/2026

Comparaisons sur la validation : 0. Mesures dans l'entraînement : 0.

- LightGBM 4.7.0, interface native (`lightgbm.train`, sans scikit-learn), objectif de régression, réglages par défaut : 100 itérations, taux d'apprentissage 0,1, 31 feuilles, profondeur libre, 20 lignes au moins par feuille, aucun sous-échantillonnage, aucune régularisation, perte quadratique.
- Reproductibilité : graine 20261117, `deterministic=True`, `force_row_wise=True`, un seul fil d'exécution.
- Variables : demi-heure du jour, jour de la semaine, mois, férié, lundi de Pentecôte, pont, Noël, température, nébulosité, vent, rayonnement, températures lissées sur 24 h et 72 h, niveau des 52 dernières semaines. Les indicateurs valent 0 ou 1 ; les variables de calendrier entières sont lues comme des nombres, réglage par défaut. Les valeurs manquantes sont laissées à LightGBM.
- Cible : la consommation, en MW. Les variantes du niveau (rapport consommation / niveau, sans niveau) sont mesurées plus tard, chacune comptée.

Ce modèle ne change pas d'une comparaison à l'autre. Code : `src/day_ahead_load/modelling.py`.

## 2. Début de l'entraînement de la régression linéaire — 17/11/2026

Comparaisons sur la validation : 0. Mesures dans l'entraînement : 0.

Le niveau des 52 semaines manque pour les jours livrés du 01/01/2012 au 01/03/2013. LightGBM gère ces valeurs manquantes, la régression linéaire non : son entraînement commence au 02/03/2013. Dans la comparaison des deux familles, LightGBM est lui aussi entraîné à partir du 02/03/2013, pour que les deux familles soient comparées sur les mêmes jours.

## 3. Convention de la demi-heure — règle écrite le 17/11/2026, avant le calcul

Comparaisons sur la validation : 0. Mesures dans l'entraînement : 0 avant cette entrée.

- Options : (t − 30 min, t], convention de l'ADR 0002, et (t − 15 min, t + 15 min]. L'interpolation des valeurs instantanées au milieu de l'intervalle, le rayonnement pondéré par la durée de recouvrement de chaque heure et la fin des fenêtres de lissage suivent l'option.
- Données : entraînement seulement (jours livrés jusqu'au 14/03/2024), météo ERA5, modèle de l'entrée 1.
- Validation croisée temporelle : chaque année de 2019 à 2023 est mise de côté à tour de rôle ; le modèle est entraîné sur tous les jours livrés antérieurs au 1er janvier de cette année, depuis le 01/01/2012. Critère : moyenne des cinq MAPE annuelles, sur les demi-heures où la cible existe.
- Décision : l'option à la plus faible MAPE moyenne. Si l'écart relatif entre les deux est inférieur à 1 %, on garde (t − 30 min, t], qui suit l'alignement mesuré en v0.0.

Résultat, le 17/11/2026 (`docs/v0.1-prevision-ponctuelle/data/convention-demi-heure.json`) :

| Année mise de côté | (t − 30, t] | (t − 15, t + 15] |
|---|---|---|
| 2019 | 2,490 % | 2,461 % |
| 2020 | 6,068 % | 6,116 % |
| 2021 | 3,210 % | 2,987 % |
| 2022 | 4,120 % | 4,168 % |
| 2023 | 6,049 % | 5,742 % |
| Moyenne | 4,387 % | 4,295 % |

Écart relatif −2,1 %, au-delà du seuil de 1 % : **(t − 15 min, t + 15 min] est retenue**, règle appliquée telle qu'écrite. Le signal est fragile : trois années sur cinq, l'écart moyen vient surtout de 2021 et de 2023. Les MAPE annuelles, de 2,5 % à 6,1 %, varient bien plus d'une année à l'autre que d'une option à l'autre : 2020 (confinements) et 2022-2023 (baisse de la consommation) pèsent sur le modèle quelle que soit la convention.

Mesures dans l'entraînement après cette entrée : 2. Comparaisons sur la validation : toujours 0.

Ce choix est définitif : on n'y revient pas, même si la comparaison des sources ou la suite le rendent gênant.

## 4. Source météo et durée de l'entraînement — règle écrite le 17/11/2026, avant le calcul

Comparaisons sur la validation : 0 avant cette entrée. Mesures dans l'entraînement : 2.

**Modèles.** Cinq modèles, tous avec le modèle de l'entrée 1 et la convention de l'entrée 3. Ils ne diffèrent que par la météo de l'entraînement et par le premier jour livré de l'entraînement (dernier jour : 14/03/2024) :

| Modèle | Météo de l'entraînement | Entraînement depuis |
|---|---|---|
| A12 | ERA5 | 01/01/2012 |
| A17 | ERA5 | 01/01/2017 |
| C12 | ERA5 corrigé de l'écart moyen IFS − ERA5 | 01/01/2012 |
| C17 | ERA5 corrigé de l'écart moyen IFS − ERA5 | 01/01/2017 |
| B17 | IFS historique (n'existe pas avant 2017) | 01/01/2017 |

La validation est la même pour les cinq : jours livrés du 15/03/2024 au 31/08/2025, météo des calculs ECMWF de 00 UTC vue à midi la veille, demi-heures où la cible existe. Critère : la MAPE. Chaque modèle est une entrée du journal, avec le total cumulé des comparaisons sur la validation : 5 à la fin de cette comparaison. Les familles de modèles et les variantes du niveau s'y ajouteront.

**Correction de C.** Pour chaque point, chaque mois civil et chaque heure UTC, l'écart moyen IFS − ERA5 est calculé sur les heures communes du 01/01/2017 au 14/03/2024, donc dans l'entraînement seulement. Il est ajouté aux valeurs ERA5 du point, de 2012 à 2024, avant le passage à l'indice national. Les valeurs corrigées sont ensuite ramenées dans leurs bornes physiques :

| Variable | Corrigée | Bornes |
|---|---|---|
| Température à 2 m | oui | aucune |
| Rayonnement | oui | ≥ 0 |
| Nébulosité | oui | entre 0 et 100 |
| Vent à 10 m | oui | ≥ 0 |
| Humidité relative | non | entre 0 et 100 si elle entre plus tard dans le modèle |

L'humidité n'est pas corrigée parce qu'elle n'entre pas dans le modèle de la v0.1 (ADR 0002) : la corriger ne changerait aucun des cinq modèles.

**Test de bruit.** Une différence de 1 % sur 17,5 mois peut venir du hasard des semaines. Pour chaque comparaison entre une option simple S et une option plus complexe K :

- on calcule l'erreur absolue en pourcentage de S et de K sur chaque demi-heure de la validation, puis la différence appariée MAPE(K) − MAPE(S) ;
- on calcule un intervalle de confiance à 95 % de cette différence par un bootstrap par blocs d'une semaine, pour respecter la dépendance dans le temps. Les blocs sont 7 jours livrés consécutifs à partir du 15/03/2024 : 76 blocs complets et un dernier bloc de 3 jours, du 29/08 au 31/08/2025. On fait 10 000 tirages avec remise de 77 blocs, avec la graine 20261117, et on prend les percentiles 2,5 et 97,5 ;
- on retient K seulement si elle fait mieux de plus de 1 % relatif, (MAPE(S) − MAPE(K)) / MAPE(S) > 1 %, **et** si l'intervalle exclut 0 (borne haute < 0). Sinon on garde S.

**Ordre de simplicité : A, puis C, puis B.** A n'a qu'une source et le plus long historique. C ajoute une étape de correction mais garde 2012-2016. B demande une seconde source et perd 5 ans.

**Décision 1 : la source, à durée égale (A17, C17, B17).** Option retenue au départ : A17. C17 lui est opposée avec la règle du test de bruit et la remplace si elle passe. B17 est ensuite opposée à l'option retenue, avec la même règle.

**Décision 2 : la durée, pour la source retenue.** Si la source est A ou C, 2012 est l'option de référence. 2017 la remplace seulement si elle passe la même règle : plus de 1 % relatif de mieux, et un intervalle qui exclut 0. Si la source est B, la durée est 2017, faute de données IFS avant.

## 5. Modèle A12 — 17/11/2026

ERA5, entraînement depuis le 01/01/2012 (213 888 demi-heures). MAPE de validation : 2,777 %. **Comparaisons sur la validation : 1.**

## 6. Modèle A17 — 17/11/2026

ERA5, entraînement depuis le 01/01/2017 (126 212 demi-heures). MAPE de validation : 2,617 %. **Comparaisons sur la validation : 2.**

## 7. Modèle C12 — 17/11/2026

ERA5 corrigé, entraînement depuis le 01/01/2012. MAPE de validation : 2,588 %. **Comparaisons sur la validation : 3.**

## 8. Modèle C17 — 17/11/2026

ERA5 corrigé, entraînement depuis le 01/01/2017. MAPE de validation : 2,575 %. **Comparaisons sur la validation : 4.**

## 9. Modèle B17 — 17/11/2026

IFS historique, entraînement depuis le 01/01/2017. MAPE de validation : 2,605 %. **Comparaisons sur la validation : 5.**

## 10. Décision : source et durée — 17/11/2026

Comparaisons sur la validation : 5. Règle de l'entrée 4 appliquée telle qu'écrite, sur 25 674 demi-heures de validation et 77 blocs d'une semaine (`docs/v0.1-prevision-ponctuelle/data/comparaison-sources.json`).

| Étape | Simple | Complexe | MAPE simple | MAPE complexe | Gain relatif | IC 95 % de la différence (points) | Complexe retenue |
|---|---|---|---|---|---|---|---|
| Source | A17 | C17 | 2,617 % | 2,575 % | 1,6 % | [−0,195 ; +0,116] | non : l'intervalle contient 0 |
| Source | A17 | B17 | 2,617 % | 2,605 % | 0,5 % | [−0,150 ; +0,123] | non : gain < 1 % |
| Durée | A12 | A17 | 2,777 % | 2,617 % | 5,8 % | [−0,269 ; −0,052] | oui |

**Retenu : A17, ERA5 à l'entraînement, à partir du 01/01/2017.**

- Source : C17 fait mieux que A17 de 1,6 %, mais l'intervalle va de −0,19 à +0,12 point. Ce gain est du même ordre que le hasard des semaines, et le test de bruit l'écarte. Sans ce test, le seuil de 1 % seul aurait retenu C. B ne passe même pas le seuil.
- Durée : l'entraînement depuis 2017 fait mieux, et l'intervalle exclut 0. Les années 2012-2016 dégradent la prévision de 2024-2025 avec ce modèle et ces variables. Cela peut venir d'un changement des usages de l'électricité, ou de l'absence du niveau des 52 semaines avant mars 2013 ; cette mesure ne permet pas de séparer les deux.
- Observation hors règle : à durée 2012, la correction C fait mieux qu'A de 6,8 % (2,588 % contre 2,777 %), alors qu'à durée 2017 l'écart n'est que de 1,6 % et reste dans le bruit. Cette comparaison ne faisait pas partie de la règle. Elle ne change rien à la décision.
- Correction de C : la nébulosité a été ramenée dans ses bornes pour 19,4 % des heures. Les valeurs ERA5 de 0 ou de 100 %, fréquentes, sont poussées au-delà par un écart moyen non nul. Pour C, cette variable est donc un mélange de correction et de troncature. Les autres variables sont peu touchées : rayonnement 1,3 %, vent 0,03 %, température 0 %.

Point ouvert, à trancher avant la comparaison des familles : l'entrée 2 fait commencer l'entraînement de la régression linéaire et de LightGBM au 02/03/2013. Avec une durée retenue au 01/01/2017, le niveau existe sur toute la période, et la contrainte de l'entrée 2 ne joue plus.

Comparaisons sur la validation après cette entrée : 5. Mesures dans l'entraînement : 2.

## 11. Remplace l'entrée 2 : début de l'entraînement des deux familles — 17/11/2026

Comparaisons sur la validation : 5. Mesures dans l'entraînement : 2.

Remplace l'entrée 2 : les deux familles partent du 01/01/2017, durée retenue en entrée 10. La contrainte du niveau avant le 02/03/2013 ne joue plus. L'entrée 2 reste écrite telle quelle : le journal ne fait que s'allonger.

Point ouvert, non tranché : pourquoi les années 2012-2016 dégradent la prévision de 2024-2025 (entrée 10). Les variantes du niveau touchent au même problème de changement de niveau et pourront apporter un élément de réponse.

## 12. Familles de modèles et variantes du niveau — règle écrite le 17/11/2026, avant le calcul

Comparaisons sur la validation : 5 avant cette entrée. Mesures dans l'entraînement : 2.

**Cadre commun.** Météo ERA5 à l'entraînement, jours livrés du 01/01/2017 au 14/03/2024 (entrées 10 et 11), convention de l'entrée 3. La validation et le test de bruit sont ceux de l'entrée 4, avec les mêmes réglages : différence appariée de MAPE, bootstrap par blocs d'une semaine, 10 000 tirages, graine 20261117. Un modèle plus complexe ne remplace le modèle retenu que s'il fait mieux de plus de 1 % relatif **et** si l'intervalle à 95 % de la différence exclut 0.

**Grille complète, pas d'étapes.** Choisir la famille avec le niveau en variable, puis le niveau pour la famille retenue, laisserait un trou : si la régression linéaire gagnait la première étape, LightGBM avec le rapport ne serait jamais essayé. C'est pourtant la variante qui doit corriger le défaut de LightGBM, qui ne sait pas prolonger une tendance au-delà des valeurs de l'entraînement. Les six combinaisons sont donc évaluées.

**Ordre total de simplicité.** La famille compte avant le niveau :

| Rang | Modèle | Famille | Niveau |
|---|---|---|---|
| 1 | L-sans | régression linéaire | sans niveau |
| 2 | L-niveau | régression linéaire | niveau en variable |
| 3 | L-rapport | régression linéaire | rapport |
| 4 | G-sans | LightGBM | sans niveau |
| 5 | G-niveau | LightGBM | niveau en variable : c'est A17 (entrée 6) |
| 6 | G-rapport | LightGBM | rapport |

- Famille : la régression a un nombre fixe de coefficients, qui se lisent directement, et aucun réglage d'apprentissage. LightGBM apprend des interactions et des seuils qu'on ne lui donne pas.
- Niveau : sans niveau, le modèle a une entrée de moins. Le niveau en variable ajoute une entrée. Le rapport change la cible et demande de remultiplier la prévision.

**Règle sur la grille.** On part du modèle de rang 1. Chaque modèle suivant, dans l'ordre des rangs, est comparé au modèle retenu jusque-là, avec la règle de l'entrée 4. S'il la passe, il devient le modèle retenu. Le dernier modèle retenu est le modèle de la v0.1.

**Compteur connu d'avance.** Cinq modèles nouveaux : L-sans (comparaison 6), L-niveau (7), L-rapport (8), G-sans (9), G-rapport (10). G-niveau est A17, déjà évalué en entrée 6, et n'est pas recompté. **Total cumulé à la fin : 10 comparaisons sur la validation.** Chaque modèle nouveau aura son entrée, avec le total cumulé.

**Variantes du niveau.**

- Sans niveau : l'entrée `niveau_52_semaines` est retirée, la cible reste la consommation.
- Niveau en variable : le niveau est une entrée, la cible est la consommation.
- Rapport : la cible devient consommation / niveau, et le niveau est retiré des entrées. La prévision est le rapport prévu multiplié par le niveau du jour livré, connu à midi la veille. La MAPE est toujours calculée sur la consommation.

**Régression linéaire.** Moindres carrés ordinaires (`numpy.linalg.lstsq`, sans scikit-learn), avec une constante et sans régularisation. Les interactions entre la température et l'heure suivent la référence linéaire classique des prévisions de consommation, le « vanilla benchmark » de Tao Hong dans la compétition GEFCom2012, qui croise la température avec l'heure et avec le mois. Sans elles, LightGBM gagnerait d'avance et la comparaison n'apprendrait rien : l'effet du chauffage n'est pas le même à 3 h du matin et à 19 h. Entrées :

- profil de la journée : une indicatrice par couple (demi-heure, type de jour), avec trois types de jour : ouvré, samedi, dimanche ou férié. Le lundi de Pentecôte reste un jour ouvré avec son indicatrice propre, comme pour LightGBM ;
- jour de la semaine, mois, férié, lundi de Pentecôte, pont, Noël, en indicatrices ;
- degrés de chauffage max(15 − T, 0) et de climatisation max(T − 18, 0). Le seuil de 15 °C vient de la v0.0, où la sensibilité de 2 313 à 2 345 MW par degré était mesurée sous 15 °C. Le seuil de 18 °C est fixé a priori, sans mesure : c'est un réglage de la famille linéaire, fixé ici pour ne pas être ajusté sur la validation ;
- pour la température de la demi-heure, les degrés de chauffage et de climatisation croisés avec 8 tranches horaires de 3 h (heure de Paris : 0 h-3 h, 3 h-6 h, …, 21 h-24 h), et les degrés de chauffage croisés avec le mois ;
- pour les températures lissées sur 24 h et sur 72 h, les degrés de chauffage et de climatisation, sans interaction ;
- nébulosité, vent et rayonnement, bruts ;
- niveau des 52 semaines, brut, selon la variante.

Colinéarité : les indicatrices du jour de la semaine et du férié sont en partie redondantes avec les couples (demi-heure, type de jour), et les degrés croisés avec les tranches et avec le mois se recouvrent. Une modalité de référence est retirée par groupe : le couple (00 h 00, ouvré), le lundi et janvier pour les indicatrices, et janvier pour le chauffage croisé avec le mois. L'effet moyen du chauffage et de la climatisation est déjà porté par les 8 tranches horaires, qui restent toutes. Les redondances qui restent sont laissées à `lstsq`, qui reste stable quand la matrice n'est pas de plein rang : les prévisions ne changent pas, et les coefficients restent interprétables. Le nombre de colonnes et le rang de la matrice d'entraînement sont écrits dans le résultat.

Une entrée manquante est remplacée par sa moyenne sur l'entraînement. Cela concerne la température lissée sur 72 h de 96 demi-heures de validation (15 et 16/03/2024). L'entraînement depuis 2017 n'a aucune entrée manquante (entrée 6).

## 13. Modèle L-sans — 20/11/2026

Régression linéaire sans niveau, ERA5 depuis le 01/01/2017 (126 212 demi-heures). 199 colonnes, rang 199. MAPE de validation : 4,176 %. **Comparaisons sur la validation : 6.**

## 14. Modèle L-niveau — 20/11/2026

Régression linéaire avec le niveau en variable. 200 colonnes, rang 200. MAPE de validation : 3,650 %. **Comparaisons sur la validation : 7.**

## 15. Modèle L-rapport — 20/11/2026

Régression linéaire sur le rapport consommation / niveau. 199 colonnes, rang 199. MAPE de validation : 3,846 %. **Comparaisons sur la validation : 8.**

## 16. Modèle G-sans — 20/11/2026

LightGBM sans niveau. MAPE de validation : 4,348 %. **Comparaisons sur la validation : 9.**

## 17. Modèle G-rapport — 20/11/2026

LightGBM sur le rapport consommation / niveau. MAPE de validation : 3,519 %. **Comparaisons sur la validation : 10.**

G-niveau est A17 (entrée 6) et n'est pas recompté. Le script retrouve exactement sa MAPE de 2,617 %.

## 18. Décision : famille et niveau — 20/11/2026

Comparaisons sur la validation : 10, comme annoncé en entrée 12. Règle de l'entrée 12 appliquée telle qu'écrite, sur 25 674 demi-heures de validation (`docs/v0.1-prevision-ponctuelle/data/comparaison-familles.json`).

| Retenu jusque-là | Candidat | MAPE retenu | MAPE candidat | Gain relatif | IC 95 % de la différence (points) | Candidat retenu |
|---|---|---|---|---|---|---|
| L-sans | L-niveau | 4,176 % | 3,650 % | 12,6 % | [−1,031 ; −0,017] | oui |
| L-niveau | L-rapport | 3,650 % | 3,846 % | −5,4 % | [+0,034 ; +0,348] | non : moins bon |
| L-niveau | G-sans | 3,650 % | 4,348 % | −19,1 % | [+0,088 ; +1,306] | non : moins bon |
| L-niveau | G-niveau | 3,650 % | 2,617 % | 28,3 % | [−1,383 ; −0,679] | oui |
| G-niveau | G-rapport | 2,617 % | 3,519 % | −34,5 % | [+0,591 ; +1,227] | non : moins bon |

**Retenu : G-niveau, LightGBM avec le niveau des 52 semaines en variable, ERA5 à l'entraînement depuis le 01/01/2017.** C'est le modèle A17 : le modèle figé de l'entrée 1, sans changement.

- Rang : la matrice de la régression est de plein rang dans les trois variantes. La redondance attendue entre le jour de la semaine, le férié et le type de jour ne se produit pas, parce que des fériés tombent un dimanche ou un samedi.
- Le rapport est moins bon que le niveau en variable dans les deux familles, nettement pour LightGBM (−34,5 %, intervalle loin de 0). Il ne corrige donc pas, sur cette validation, le défaut d'extrapolation qu'il visait. Cette mesure ne dit pas pourquoi.
- Observations hors règle : le niveau en variable améliore LightGBM de 39,8 % par rapport à LightGBM sans niveau (2,617 % contre 4,348 %). Sans niveau, LightGBM est moins bon que la régression linéaire sans niveau. Ces deux comparaisons ne faisaient pas partie de la règle. Elles ne changent rien à la décision.
- Point ouvert de l'entrée 11 (pourquoi 2012-2016 dégradent la prévision) : le niveau pèse lourd dans la qualité du modèle, ce qui va dans le sens d'un problème de changement de niveau. La mesure ne tranche pas : A12 avait le niveau à partir de mars 2013. La question reste ouverte.

Comparaisons sur la validation après cette entrée : 10. Mesures dans l'entraînement : 2.

## 19. Bilan de la v0.1 — règle écrite le 24/11/2026, avant le calcul

Comparaisons sur la validation : 10. Mesures dans l'entraînement : 2.

**Règle de fond.** Le bilan mesure, il ne choisit rien. Aucune de ses mesures ne modifie le modèle retenu (A17, entrée 18). Une piste qu'il fait apparaître va dans les points ouverts, et toute modification future du modèle sera une comparaison comptée. Le compteur reste à 10.

**Échantillon commun.** Jours livrés du 15/03/2024 au 31/08/2025. Ce sont les demi-heures où la cible, la prévision du modèle et les dix références de la v0.0 existent toutes. Les références sont celles du module `references` de la v0.0, recalculées sur cette période seule, sur leur grille en heure murale de Paris. RTE est alignée sur la moyenne f(t − 15), f(t), l'alignement principal de la v0.0. Les demi-heures du modèle y sont rattachées par leur heure de Paris. Toutes les mesures du bilan portent sur cet échantillon, sauf mention contraire. Biais : prévision − consommation, positif quand le modèle prévoit trop.

**1. Position face aux références.**

- MAPE du modèle et de chaque référence. Pour chaque référence, la différence appariée MAPE(modèle) − MAPE(référence), avec un intervalle à 95 % par bootstrap par blocs d'une semaine, avec les réglages de l'entrée 4 (10 000 tirages, graine 20261117).
- Rapport MAPE(modèle) / MAPE(naïf J-7), avec un intervalle à 95 % : à chaque tirage des mêmes blocs, rapport des deux MAPE de l'échantillon tiré. Il est placé face aux seuils de l'ADR 0001 (0,5 pour la réussite, 0,75 pour l'échec) avec l'étiquette **« indication sur la validation, pas le critère »**. Ce chiffre est probablement optimiste, pour trois raisons : 10 comparaisons ont été faites sur cette période ; la météo prévue est rejouée (cycle 49R1) ; J-7 lui-même est étiqueté « optimiste ».
- Les références RTE brute et corrigées sont étiquetées « avantagées » : elles sont publiées après la décision. Seules des erreurs agrégées sont publiées, jamais les courbes.

**2. Part de l'erreur qui vient de la météo prévue.** A17 est entraîné à l'identique. Il prévoit ensuite la validation avec la météo observée (ERA5) en entrée, à la place des calculs ECMWF de 00 UTC, y compris dans les lissages. On publie sa MAPE et la différence appariée avec A17, avec son intervalle. Étiquette : **« borne informative, météo parfaite, impossible en pratique »**. L'écart entre les deux MAPE mesure ce que coûte l'erreur de prévision météo.

**3. Où le modèle se trompe.** MAPE, biais en MW et biais en % :

- par trimestre civil ;
- par saison météorologique : hiver (décembre à février), printemps (mars à mai), été (juin à août), automne (septembre à novembre) ;
- par tranche de température : < 0 °C, 0-5, 5-10, 10-15, > 15 °C. C'est le contrôle direct du risque de 720 MW du prémortem, qui pèse surtout par temps froid. La température est celle de l'indice national ERA5 à la demi-heure : les tranches décrivent le temps qu'il a fait, indépendamment de l'erreur de la prévision météo ;
- par tranche de 3 h (heure de Paris), par type de jour (ouvré, samedi, dimanche ou férié), pour les ponts et pour la période de Noël.

**4. Les 10 pires jours.** Ce sont les 10 jours livrés de plus forte MAPE journalière, publiés avec leur date, leur MAPE et leur biais. Une explication n'est écrite que si elle se vérifie dans nos données :

- calendrier : férié, lundi de Pentecôte, pont, Noël, changement d'heure ;
- froid ou chaleur marqués : température moyenne du jour (indice ERA5) à plus de 5 °C sous ou au-dessus de la moyenne de son mois civil sur l'entraînement 2017-2024 ;
- erreur de la météo prévue : écart moyen du jour de plus de 2 °C entre la température vue à midi la veille et l'indice ERA5.

Ce sont des constats, pas des causes démontrées. Sans aucun de ces constats : **« cause non établie »**.

**5. Importance des variables.**

- Gain de LightGBM sur l'entraînement, publié avec sa réserve : il favorise les variables qui offrent beaucoup de coupures possibles.
- Importance par permutation sur la validation : hausse de la MAPE quand une variable est mélangée entre les demi-heures. On fait 5 permutations par variable, avec la graine 20261117, et on publie leur moyenne. Réserve : mélanger une variable fortement liée à d'autres, comme la température et ses lissages, sous-estime son importance, puisque les autres portent encore l'information.

**6. Calcul de secours.** On rappelle son nombre d'utilisations sur la validation : 0 (ADR 0002).

## 20. Résultats du bilan de la v0.1 — 24/11/2026

Comparaisons sur la validation : 10, inchangé. Règle de l'entrée 19 appliquée telle qu'écrite ; le modèle n'a pas changé. Une seconde exécution redonne le même fichier (`docs/v0.1-prevision-ponctuelle/data/bilan-v0-1.json`).

**Échantillon commun** : 25 607 demi-heures sur 25 674 avec cible. MAPE du modèle : 2,614 %.

**Rapport à J-7 — indication sur la validation, pas le critère** : 0,433, intervalle à 95 % [0,375 ; 0,503], face aux seuils de 0,5 (réussite) et de 0,75 (échec). Ce chiffre est probablement optimiste : 10 comparaisons ont été faites sur cette période, la météo prévue est rejouée (cycle 49R1), et J-7 lui-même est étiqueté « optimiste ».

**Références** (modèle − référence, en points, intervalle à 95 %) :

| Référence | Catégorie | MAPE | Différence | Intervalle |
|---|---|---|---|---|
| Naïf J-7 | optimiste | 6,036 % | −3,422 | [−4,303 ; −2,594] |
| Naïf J-2 | optimiste | 8,433 % | −5,819 | [−6,253 ; −5,381] |
| Veille le matin, J-2 l'après-midi | optimiste | 6,746 % | −4,131 | [−4,485 ; −3,768] |
| Moyenne des 4 mêmes jours | optimiste | 6,464 % | −3,850 | [−4,784 ; −2,968] |
| Dernier même jour publié | réaliste | 18,757 % | −16,142 | [−19,013 ; −13,359] |
| Même jour 52 semaines avant | réaliste | 6,343 % | −3,728 | [−4,597 ; −2,893] |
| RTE J-1 brute | avantagée | 2,580 % | +0,034 | [−0,238 ; +0,309] |
| RTE corrigée, retard réel | avantagée | 1,918 % | +0,696 | [+0,450 ; +0,959] |
| RTE corrigée, même mois l'an dernier | avantagée | 1,720 % | +0,894 | [+0,679 ; +1,126] |
| RTE corrigée, 4 semaines idéales | borne | 1,579 % | +1,035 | [+0,825 ; +1,265] |

Le modèle est indiscernable de la prévision brute de RTE, publiée après la décision, et reste derrière les versions corrigées.

**Météo parfaite — borne informative, météo parfaite, impossible en pratique** : 2,583 % avec ERA5 en entrée, contre 2,614 % avec la météo prévue, soit −0,032 point, intervalle [−0,167 ; +0,088]. L'erreur de la prévision météo à J-1 ne coûte presque rien ici : l'erreur vient surtout du modèle.

**Découpages** (biais : prévision − consommation) :

- biais global d'environ +210 MW ; par saison, de −200 MW (été) à +536 MW (hiver) ;
- par température de l'indice ERA5 : +845 MW sous 0 °C (214 demi-heures), +764 MW de 0 à 5 °C, +673 MW de 5 à 10 °C, +455 MW de 10 à 15 °C, −177 MW au-dessus de 15 °C. C'est le signe et l'ordre de grandeur du risque de 720 MW du prémortem. La mesure de la météo parfaite montre pourtant que la source météo pèse peu : la cause n'est pas établie ;
- par tranche de 3 h : la pire est 6 h-9 h (MAPE 3,336 %, +940 MW), puis 3 h-6 h (3,002 %) ; biais négatif de 12 h à 15 h (−455 MW) ;
- par type de jour : 2,453 % en jour ouvré, 2,765 % le samedi, 3,137 % le dimanche ou un jour férié ; ponts 3,146 % (+897 MW), période de Noël 3,547 % (+1 508 MW) ;
- par trimestre : de 2,246 % à 2,873 %, sauf 2024-T1 (4,455 %, 811 demi-heures).

**Les 10 pires jours** : 16/03/2024 (17,7 %), 15/03/2024 (14,2 %), 02/01/2025 (9,6 %), 09/04/2024 (9,1 %), 15/09/2024 (8,9 %, froid marqué), 25/12/2024 (8,6 %, férié et période de Noël), 14/09/2024 (7,6 %, froid marqué), 06/10/2024 (7,5 %), 08/04/2024 (7,3 %), 03/01/2025 (7,2 %). Sans autre mention : cause non établie.

**Importance des variables.** Par permutation, la demi-heure arrive en tête (+8,65 points), puis la température lissée sur 72 h (+6,45), le jour de la semaine (+3,90), la température lissée sur 24 h (+2,38) et le mois (+1,36). Par gain, la température lissée sur 72 h compte pour 53 %. Le calcul de secours n'a servi à aucune demi-heure de validation.

**Observations hors règle**, constatées après le calcul et qui ne changent rien au modèle :

- Les deux pires jours, les 15 et 16/03/2024, sont exactement les 96 demi-heures de validation où la température lissée sur 72 h manque (entrée 12). Le cache des calculs ECMWF commence trop tard pour couvrir leurs 72 heures. LightGBM envoie ces valeurs manquantes dans une branche qui surestime de 7 à 8 GW, alors que ce lissage est sa variable la plus forte. En production, le calcul de secours aurait pris le relais. C'est un artefact du début de la validation, qui gonfle la MAPE de validation (environ 0,06 point, par simple calcul sur les chiffres publiés) et le trimestre 2024-T1. La règle des constats ne prévoyait pas ce cas : la table des pires jours garde « cause non établie ».
- Le niveau n'apporte que +0,14 point par permutation, alors que la grille de l'entrée 18 montrait 39,8 % d'écart entre LightGBM avec et sans niveau. Ce n'est pas une contradiction. La permutation mesure ce qu'une variable apporte à l'intérieur de la validation, où le niveau varie peu. Son rôle est de décaler toute la période par rapport à l'entraînement, ce que la permutation ne voit pas.

**Points ouverts** ajoutés :

- Faut-il interdire les valeurs d'entrée manquantes dans LightGBM (calcul de secours ou refus de prévoir), plutôt que de les laisser à une branche apprise sur d'autres cas ?
- D'où vient le biais par temps froid (+0,67 à +0,85 GW sous 10 °C) ?

Toujours ouvert depuis l'entrée 11 : pourquoi les années 2012-2016 dégradent la prévision de 2024-2025.

Comparaisons sur la validation après cette entrée : 10. Mesures dans l'entraînement : 2.

## 21. Incertitude de la v0.2 — règle écrite le 24/11/2026, avant le calcul

Comparaisons sur la validation : 10 avant cette entrée. Mesures dans l'entraînement : 2.

### Limite constatée de la v0.1 : un avantage de date

A17 a été entraîné une fois, sur les jours livrés jusqu'au 14/03/2024. Avec la règle M+3, les consommations consolidées de janvier, février et mars 2024 ne sont publiées que le 1er avril, le 1er mai et le 1er juin 2024. Pour les jours de validation du 15/03 au 01/06/2024, A17 a donc appris sur des données qu'un fournisseur n'aurait pas encore eues à midi la veille. Les variables, niveau compris, respectent toutes la règle de midi. Le bilan de la v0.1 n'est pas réécrit. Le tag v0.1 étant posé, cette limite est mentionnée dans le rapport de la v0.2 et dans le CHANGELOG. Elle est mesurée plus bas : écart de MAPE entre A17 figé et la procédure mensuelle, du 15/03 au 30/06/2024.

### Réentraînement mensuel appliqué à la validation

La procédure de l'ADR 0001, prévue pour le test, est appliquée dès maintenant à la validation. Ce n'est pas une comparaison : aucun choix n'en dépend.

- **Dix-huit modèles**, de mars 2024 à août 2025. Le modèle du mois M prévoit tous les jours de validation du mois M.
- **Fin de l'entraînement : dernier jour du mois M − 4.** Le modèle du mois M doit exister à midi la veille du 1er de M, c'est-à-dire le dernier jour de M − 1. À cette heure, le consolidé publié s'arrête à la fin de M − 4 : le mois M − 3 ne paraît que le 1er de M. Un test automatique échoue si une ligne d'entraînement d'un modèle est datée après la fin de M − 4, donc a fortiori après la fin de M − 3.
- **Début de l'entraînement** : 01/01/2017, comme A17 (entrées 10 et 11).
- **Configuration figée** : les réglages de l'entrée 1 (LightGBM par défaut, objectif de régression), 100 itérations comme A17, qui n'a pas d'arrêt anticipé, la graine 20261117 pour chaque entraînement, une exécution déterministe sur un seul fil, et les 14 variables d'A17.
- **Météo** : ERA5 pour toutes les lignes d'entraînement, y compris les jours de validation une fois entrés dans l'entraînement. ERA5 paraît avec environ 5 jours de retard : il est disponible bien avant la fin de M − 4. Les jours prévus gardent la météo vue à midi la veille (ADR 0002).
- **Niveau** : la moyenne des 52 semaines de consolidé respecte déjà la règle M+3 pour chaque jour livré, ce que vérifie un test de la table. Pour la ligne d'entraînement la plus récente d'un modèle, le niveau ne lit donc que du consolidé publié avant cette ligne, donc avant la fin de M − 4.
- **On garde la procédure quel que soit le résultat.** Si sa MAPE de validation est moins bonne que celle d'A17 figé, la procédure ne change pas, et A17 figé ne revient pas. Les deux MAPE sont publiées côte à côte, pour information : sur toute la validation, sur l'évaluation, et du 15/03 au 30/06/2024 pour mesurer l'avantage de date.
- **Traçabilité** : pour chaque modèle, le mois, la date de la dernière ligne d'entraînement, le nombre de lignes et l'empreinte sha256 de la configuration. Le tableau des 18 modèles est publié avec les résultats.

### Résidus et fenêtre de calibration

- **Résidu** : consommation − prévision du modèle de son mois, avec la météo prévue. Chaque résidu est hors échantillon par construction : le jour n'était pas dans l'entraînement de son modèle.
- **Disponibilité** : à midi la veille d'un jour livré D, on dispose des résidus des jours publiés en consolidé, c'est-à-dire jusqu'à la fin du mois M − 3, où M est le mois de la décision (la veille de D). On garde ceux des 12 derniers mois civils disponibles. Il n'y a que des résidus calculés avec la météo prévue, donc postérieurs au 15/03/2024, et aucun complément par ERA5.
- **Jours jugés** : seuls les jours qui disposent d'au moins 90 jours de résidus. Le 01/09/2024 se décide le 31/08, avec les résidus du 15/03 au 31/05/2024, soit 78 jours : il n'est pas jugé. Les jours suivants se décident en septembre, avec 108 jours. **Période d'évaluation : du 02/09/2024 au 31/08/2025.**
- **Fenêtre réduite** : moins de 12 mois de résidus pour les décisions antérieures à juin 2025. Étiquette « fenêtre de calibration réduite avant juin 2025 ».
- **Hiver sans résidus d'hiver** : les jours de décembre 2024 à février 2025 sont calibrés sur des résidus de mars à novembre 2024 au plus, sans aucun mois d'hiver. Risque connu : couverture probablement basse en hiver sur la validation. Ce défaut n'existe pas sur le test, dont la fenêtre contient l'hiver 2024-25. On ne corrige rien. La couverture est publiée par saison, et aussi sur l'évaluation hors hiver 2024-25, à titre d'information seulement. L'admissibilité reste jugée sur les 12 mois entiers.

### Candidats

Chaque quantile est la prévision du modèle du mois plus le quantile empirique (interpolation linéaire de `numpy.quantile`) des résidus du groupe de la demi-heure prévue, aux niveaux 0,025, 0,1, 0,5, 0,9 et 0,975. Intervalle à 80 % : de q0,1 à q0,9. Intervalle à 95 % : de q0,025 à q0,975.

| Ordre | Candidat | Groupes de résidus |
|---|---|---|
| 1 | Q1 | demi-heure de la journée (48 groupes) |
| 2 | Q2 | tranche de 3 h (heure de Paris) × type de jour (24 groupes) |
| 3 | Q3 | Q2 × température prévue de la demi-heure, sous 10 °C ou à 10 °C et plus (48 groupes) |

- **Types de jour** : ouvré ; samedi ; dimanche, jour férié, pont ou période du 24/12 au 01/01. Le lundi de Pentecôte reste un jour ouvré, comme dans le modèle.
- **Repli de Q3** : un groupe qui compte moins de 100 résidus à la date de calibration prend les résidus de son groupe Q2. La règle s'applique à chaque date de calibration. Le nombre de groupes et de demi-heures concernés est publié.
- **La médiane n'est pas la prévision ponctuelle.** La prévision ponctuelle reste celle du modèle. q0,5 est une sortie à part : son biais et sa MAPE sont publiés à titre d'information, sans comparaison à A17 et sans effet sur aucun choix.

### Référence

C'est la référence de l'ADR 0001 : J-7, plus les quantiles empiriques des erreurs passées de J-7 par demi-heure de la journée, sur les 12 derniers mois de consolidé disponibles à midi la veille, aux mêmes cinq niveaux, sur les mêmes demi-heures jugées. Elle n'a pas besoin de la météo prévue et dispose donc d'emblée de 12 mois d'erreurs, ce qui l'avantage au début de l'évaluation. Elle n'est pas une option et n'est pas comptée.

### Règle de décision

1. **Admissibilité** : sur toute la période d'évaluation, l'intervalle à 80 % couvre entre 75 et 85 % des demi-heures, **et** l'intervalle à 95 % entre 92 et 98 %, bornes des intervalles comprises. Un candidat non admissible n'est jamais retenu, même avec un meilleur pinball.
2. **Choix** : le premier candidat admissible dans l'ordre Q1, Q2, Q3 est retenu au départ. Chaque candidat admissible suivant le remplace seulement s'il fait mieux de plus de 1 % relatif sur le pinball moyen des cinq niveaux **et** si l'intervalle à 95 % de la différence appariée exclut 0. L'intervalle est calculé par bootstrap par blocs de 7 jours livrés consécutifs à partir du 02/09/2024, avec 10 000 tirages et la graine 20261117.
3. **Aucun candidat admissible** : on ne règle rien pour forcer la couverture. Le résultat est écrit tel quel, et toute correction devient une nouvelle comparaison, avec sa règle écrite avant.

**Compteur** : Q1, Q2 et Q3 sont les comparaisons 11, 12 et 13. La procédure mensuelle et la référence J-7 ne sont pas comptées. **Total à la fin : 13.**

### Ce qui est publié

- Pour chaque candidat et pour la référence : la couverture à 80 et à 95 %, le pinball par niveau et en moyenne (en MW), et la largeur moyenne des intervalles à 80 et à 95 % (en MW). Le tout sur l'évaluation entière, par saison et par tranche de 3 h. Une couverture juste avec des intervalles très larges ne vaut rien, et la largeur se lit plus facilement que le pinball.
- La couverture sur l'évaluation hors hiver 2024-25 et sur juin-août 2025 (fenêtre complète), à titre d'information.
- Le biais et la MAPE de q0,5, à titre d'information.
- Les MAPE d'A17 figé et de la procédure mensuelle, et le tableau des 18 modèles.

**Étiquettes** : « météo prévue en partie rejouée » ; « période de validation déjà utilisée pour choisir A17 (10 comparaisons) » ; « fenêtre de calibration réduite avant juin 2025 ».

## 22. Résultats de l'incertitude de la v0.2 — 24/11/2026

Règle de l'entrée 21 appliquée telle qu'écrite (`docs/v0.2-incertitude/data/intervalles.json`). **Comparaisons sur la validation : 13** (Q1 : 11, Q2 : 12, Q3 : 13). Étiquettes : « météo prévue en partie rejouée » ; « période de validation déjà utilisée pour choisir A17 (10 comparaisons) » ; « fenêtre de calibration réduite avant juin 2025 ».

**Évaluation** : du 02/09/2024 au 31/08/2025, 17 464 demi-heures jugées, de 108 à 365 jours de résidus selon la date de décision.

### Procédure mensuelle

| Mois | Dernière ligne d'entraînement | Fin autorisée (M − 4) | Lignes |
|---|---|---|---|
| 2024-03 | 30/11/2023 | 30/11/2023 | 121 172 |
| 2024-04 | 31/12/2023 | 31/12/2023 | 122 660 |
| 2024-05 | 31/01/2024 | 31/01/2024 | 124 148 |
| 2024-06 | 29/02/2024 | 29/02/2024 | 125 540 |
| 2024-07 | 31/03/2024 | 31/03/2024 | 127 026 |
| 2024-08 | 30/04/2024 | 30/04/2024 | 128 466 |
| 2024-09 | 31/05/2024 | 31/05/2024 | 129 954 |
| 2024-10 | 30/06/2024 | 30/06/2024 | 131 394 |
| 2024-11 | 31/07/2024 | 31/07/2024 | 132 882 |
| 2024-12 | 31/08/2024 | 31/08/2024 | 134 370 |
| 2025-01 | 30/09/2024 | 30/09/2024 | 135 810 |
| 2025-02 | 31/10/2024 | 31/10/2024 | 137 296 |
| 2025-03 | 30/11/2024 | 30/11/2024 | 138 736 |
| 2025-04 | 31/12/2024 | 31/12/2024 | 140 224 |
| 2025-05 | 31/01/2025 | 31/01/2025 | 141 712 |
| 2025-06 | 28/02/2025 | 28/02/2025 | 143 056 |
| 2025-07 | 31/03/2025 | 31/03/2025 | 144 542 |
| 2025-08 | 30/04/2025 | 30/04/2025 | 145 982 |

Les 18 modèles ont la même empreinte de configuration (sha256 commençant par `89536f7563a5`, valeur complète dans le fichier de résultats).

MAPE, pour information (mensuelle − figée, en points, intervalle à 95 %) :

| Période | A17 figé | Procédure mensuelle | Différence |
|---|---|---|---|
| Toute la validation | 2,617 % | 2,667 % | +0,050 [−0,022 ; +0,122] |
| Évaluation | 2,563 % | 2,590 % | +0,027 [−0,047 ; +0,102] |
| 15/03 → 30/06/2024 (avantage de date) | 2,995 % | 2,983 % | −0,012 [−0,153 ; +0,179] |

La procédure mensuelle est gardée, comme écrit d'avance. Son écart avec A17 figé n'est pas distinguable du bruit, et l'avantage de date de la v0.1 n'a pas d'effet mesurable sur mars-juin 2024.

### Candidats et référence

| | Couverture 80 % | Couverture 95 % | Largeur 80 % | Largeur 95 % | Pinball moyen | Admissible |
|---|---|---|---|---|---|---|
| Q1 | 77,50 % | 94,20 % | 3 774 MW | 6 624 MW | 288,2 MW | oui |
| Q2 | 76,83 % | 93,98 % | 3 846 MW | 6 914 MW | 293,9 MW | oui |
| Q3 | 73,52 % | 92,43 % | 3 642 MW | 6 709 MW | 297,9 MW | **non** (80 % sous 75 %) |
| Référence J-7 | 78,40 % | 94,14 % | 11 280 MW | 20 362 MW | 830,5 MW | (référence) |

**Décision** : Q1 et Q2 sont admissibles, Q3 ne l'est pas. Q1 est retenu au départ. Q2 fait moins bien que Q1 (+5,7 MW de pinball, intervalle [+3,3 ; +8,3], soit −2,0 %) : **Q1 est retenu**. Q3 n'est jamais jugé sur le pinball, puisqu'il n'est pas admissible. Son repli vers Q2 a joué pour 125 couples (mois de décision, groupe), soit 3 808 demi-heures jugées.

**Face à la référence — indication sur la validation, pas le critère** : pinball de Q1 288,2 MW contre 830,5 MW pour J-7, soit −542,4 MW, intervalle [−676,0 ; −424,6]. Les intervalles de Q1 sont environ trois fois plus étroits que ceux de la référence pour une couverture voisine.

**Par saison (Q1)** :

| Saison | Couverture 80 % | Couverture 95 % | Largeur 95 % |
|---|---|---|---|
| Automne | 84,89 % | 95,97 % | 6 917 MW |
| Hiver | 65,81 % | 88,15 % | 6 395 MW |
| Printemps | 83,64 % | 98,78 % | 6 892 MW |
| Été | 75,59 % | 93,82 % | 6 294 MW |

Le risque connu se vérifie : en hiver, la couverture tombe à 65,8 % et 88,2 %, parce que les intervalles d'hiver sont calibrés sur des résidus sans hiver. Ils sont même plus étroits qu'au printemps et à l'automne. Hors hiver 2024-25, à titre d'information : 81,35 % et 96,19 %. Sur juin-août 2025, avec la fenêtre complète : 75,59 % et 93,82 %. La référence J-7 souffre du même défaut en hiver (56,9 % et 89,1 %) et couvre trop en été (96,5 % et 99,98 %).

**Par tranche de 3 h (Q1)** : la couverture à 80 % va de 73,9 % (12 h-15 h) à 81,5 % (6 h-9 h), celle à 95 % de 91,2 % (15 h-18 h) à 95,7 % (21 h-24 h).

**Médiane, pour information** : q0,5 de Q1 a un biais de +289 MW et une MAPE de 2,540 %.

### Observation hors règle

Les fenêtres de calibration qui contiennent mars 2024 incluent les résidus des 15 et 16/03/2024, gonflés de 7 à 8 GW par le lissage sur 72 h manquant (entrée 20). Ils peuvent élargir les quantiles extrêmes des décisions antérieures à juin 2025. L'effet n'est pas mesuré, et la règle n'est pas changée.

Comparaisons sur la validation après cette entrée : 13. Mesures dans l'entraînement : 2.

## 23. Précisions sur les résultats de la v0.2 — 24/11/2026

Comparaisons sur la validation : 13, inchangé. Aucune règle ne change ; les mesures ci-dessous sont des informations, sans effet sur la décision de l'entrée 22.

**Fin de l'entraînement des modèles mensuels.** L'entrée 21 fixe bien la fin de l'entraînement au dernier jour de M − 4, et non de M − 3. Le modèle du mois M prévoit dès le 1er du mois, donc il doit exister à midi le dernier jour de M − 1, quand le consolidé publié ne va que jusqu'à la fin de M − 4.

**Modèle et résidus ne sont pas alignés jour par jour.** Le modèle est réentraîné chaque mois, et la fenêtre des résidus est relue chaque jour, comme l'écrit l'entrée 21. Ce décalage est gardé ; ce n'est pas une nouvelle comparaison.

| Jour livré | Décision | Modèle : appris jusqu'à | Résidus : jusqu'à |
|---|---|---|---|
| 1er du mois M | dernier jour de M − 1 | fin de M − 4 | fin de M − 4 |
| du 2 au dernier jour de M | dans le mois M | fin de M − 4 (modèle figé pour le mois) | fin de M − 3 |

Aucune fuite : chaque résidu est publié à midi la veille et vient d'un modèle qui n'avait pas vu son jour.

**Cause des résidus gonflés des 15 et 16/03/2024.** L'archive de météo prévue commence au calcul du 14/03/2024. La première demi-heure du 15/03 (23 h UTC le 14/03) demande, pour sa température lissée sur 72 h, les heures à partir du 12/03 à 0 h UTC, qu'aucun calcul en cache ne contient. Les 96 demi-heures des 15 et 16/03 n'ont donc pas ce lissage ; le premier lissage complet arrive le 17/03 à 0 h, heure de Paris. Il ne manque aucun calcul, le calcul de secours n'a servi à rien sur la validation, et la prévision de ces deux jours n'a pas de valeur aberrante : écart moyen avec ERA5 de 0,97 °C pour la température (au plus 1,78 °C), 0,92 °C pour le lissage sur 24 h, 1,5 m/s pour le vent. Ce n'est pas un défaut des données mais la limite de début de l'archive : l'observation de l'entrée 22 est gardée telle quelle.

- Information, sans effet sur la décision : Q1 sans ces 96 demi-heures dans les fenêtres de résidus couvre 76,45 % et 93,58 %, avec des intervalles de 3 685 et 6 345 MW et un pinball de 289,0 MW (contre 77,50 %, 94,20 %, 3 774 et 6 624 MW, 288,2 MW).
- Ces 96 demi-heures n'entrent dans aucune fenêtre de résidus du test : la première commence le 01/06/2024. Un test automatique le vérifie.

**Prévision ponctuelle officielle.** C'est désormais A17 avec réentraînement mensuel : **MAPE de validation 2,667 %**. Le chiffre de 2,617 % reste dans l'historique de la v0.1, sous l'étiquette « modèle figé ». Rapport au naïf J-7 sur l'échantillon commun du bilan de la v0.1 (25 607 demi-heures), indication sur la validation et non critère : **0,441, intervalle [0,382 ; 0,512]**. Le modèle figé y retrouve son rapport de 0,433 [0,375 ; 0,503]. Sur le même échantillon, la prévision mensuelle fait 2,665 % ; son écart à RTE J-1 brute est de +0,084 point, intervalle [−0,200 ; +0,370], et à J-7 de −3,372 points, intervalle [−4,252 ; −2,548].

**Biais de la médiane et du modèle.** Sur l'évaluation, q0,5 prévoit trop de 289 MW en moyenne, et la prévision ponctuelle mensuelle de 259 MW. Le biais vient donc surtout du modèle ; le décalage de la fenêtre de résidus n'y ajoute qu'environ 30 MW. Point ouvert pour la v0.3 : la décision d'achat se prendra à un quantile, et ce biais coûtera directement des euros.

**Prédiction pour le test.** Sur le test, Q1 mélange les saisons dans chaque groupe : on s'attend à une couverture inférieure à la cible en hiver et supérieure en été. La couverture par saison du test sera lue au regard de cette prédiction. Une méthode qui tient compte de la saison sera une nouvelle comparaison, dans une version ultérieure ; elle ne pourra pas être jugée sur la validation, faute de résidus d'hiver dans les fenêtres de l'hiver 2024-25.

**Cibles absentes.** Les quatre demi-heures de validation sans cible sont celles du 27/10/2024 étiquetées 2 h 00 et 2 h 30, qui existent chacune deux fois le jour du passage à l'heure d'hiver et restent sans cible par construction (ADR 0002).

Comparaisons sur la validation après cette entrée : 13. Mesures dans l'entraînement : 2.

## 24. Décision d'achat de la v0.3 — règle écrite le 24/11/2026, avant le calcul

Comparaisons sur la validation : 13. Mesures dans l'entraînement : 2.

### Correction de l'ADR 0001 : le « régime d'écart unique » du 05/10/2024

L'ADR 0001 prévoyait d'estimer q « uniquement sur la partie de la validation postérieure au passage au régime d'écart unique (05/10/2024) ». La source de cette date est le chapitre 3 des Règles de marché de RTE (« Dispositif de Responsable d'Équilibre », version V02.1 en vigueur au 4 juillet 2026, délibération CRE 2026-109 du 26 mai 2026), section 3.A :

- la section décrit l'évolution des « processus de Reconstitution des Flux, à partir de la date du 5 octobre 2024 » : avant cette date, deux processus (Écarts et Réconciliation Temporelle) ; « A compter de la date du 5 octobre 2024 : un processus unique Ecarts » ;
- « Profilage permet de fusionner les processus Ecarts et Réconciliation Temporelle en un processus unique Ecarts ».

Ces citations viennent d'une extraction automatique du texte du PDF ; la phrase sur la situation d'avant le 5 octobre en est sortie abîmée et n'est donc donnée qu'en substance.

Il ne s'agit ni d'un prix unique ni d'une position unique, mais de la fusion de deux traitements des données de comptage dans la reconstitution des flux. L'ADR 0001 a pris ce changement de traitement pour un changement du prix. **Les prix restent doubles** :

- même chapitre, section 3.M.1 (« Règlement des Ecarts positifs ») : un prix s'applique aux écarts positifs, et dans le « cas contraire, le Prix de Règlement des Ecarts négatifs est alors appliqué » ;
- page de RTE « Le prix de règlement des écarts de responsable d'équilibre » : « le PRE est calculé en fonction de la tendance d'équilibrage, du prix moyen pondéré des activations (PMP), de la valeur applicable du coefficient « k », et du signe de l'écart du responsable d'équilibre (positif ou négatif) » ; « Le PRE positif ne peut pas être supérieur au PRE négatif ».

Sources non lisibles : le rapport de surveillance 2024 de la CRE et le rapport d'équilibrage 2024 de RTE (PDF illisibles par nos outils). L'ADR 0001 n'est pas réécrit ; la correction figurera dans l'ADR de la v0.3. Dès le jeton reçu, on vérifie dans les données d'ENTSO-E que les deux prix diffèrent, et à quelle fréquence.

**Coefficient k.** La page de RTE décrit, depuis le 1er janvier 2023, un pilotage dynamique ex ante du coefficient k, avec des paramètres fixes : « keq » 0,045, « kmin » 0, « kmax » 0,200, palier de 5 M€, pente de 0,0015 par M€. Aucun changement de ces paramètres entre 2025 et 2026 n'apparaît dans les pages lues. La valeur de k, elle, varie d'un mois à l'autre par construction. C'est une limite : q, estimé sur 2025, suppose que le niveau des pénalités reste comparable en 2025-26. Les valeurs mensuelles de k publiées par RTE n'ont pas été lues.

### Période d'estimation de q

Du 01/01/2025 au 31/08/2025 : deux prix et pas de 15 minutes, les mêmes règles que sur tout le test. Limite : cette période ne contient ni septembre, ni l'automne, ni la fin de l'année. Sont publiés à titre d'information : q mois par mois, et q sur toute la validation (du 15/03/2024 au 31/08/2025, pas de 30 minutes avant 2025).

### Formule de q (B), précision de l'ADR 0001

La prévision ponctuelle est la procédure mensuelle de la v0.2. Pour chaque période de règlement k de la période d'estimation, l'écart de la prévision ponctuelle vaut consommation − prévision. La demi-heure est coupée en deux quarts d'heure, de même écart de puissance, chacun avec son propre prix.

- Pénalité courte Cu : moyenne de (PRE négatif − P_ref) sur les périodes où la prévision ponctuelle nous laissait courts (consommation > prévision).
- Pénalité longue Co : moyenne de (P_ref − PRE positif) sur les périodes où elle nous laissait longs (consommation < prévision).
- q = Cu / (Cu + Co).
- Si Cu ou Co n'est pas strictement positif, la règle du vendeur de journaux ne s'applique pas : on l'écrit, et l'achat reste la prévision ponctuelle.

**L'achat au quantile q** est la prévision ponctuelle plus le quantile empirique de niveau q des résidus de la même demi-heure, avec la fenêtre et les règles de Q1 (entrée 21).

Deux réserves, écrites d'avance :

- B utilise le signe de l'écart de la prévision ponctuelle. Une fois qu'on achète à q, les signes changent un peu ;
- la couverture de la v0.2 n'a été contrôlée qu'aux cinq niveaux de l'ADR 0001. La couverture empirique de q (part des demi-heures où la consommation est sous le quantile q) est publiée sur la période d'estimation.

Sont publiés à titre d'information, sans choix possible et sans comparaison comptée :

- la formule A de l'ADR 0001 (moyennes sur toutes les périodes) ;
- la courbe du coût selon le quantile d'achat, de 0,05 à 0,95 par pas de 0,05, sur la période d'estimation. Elle montre si q tombe près du minimum. **La courbe n'est pas une option** : elle ne sert à rien choisir.

### Coût

Fonction de coût de l'ADR 0001. Pour chaque période k, l'écart vaut Δk = s × (consommation − achat), en MWh. Si Δk > 0 (court), le coût est Δk × (PRE négatif − P_ref). Si Δk < 0 (long), il vaut |Δk| × (P_ref − PRE positif). P_ref vaut 61,1 €/MWh. La sensibilité à 40 et à 100 €/MWh recalcule q et les coûts avec chaque P_ref. Les montants sont publiés pour s = 1 % et en euros par MWh consommé.

**Comparaison, indication sur la validation** : coût d'un achat au quantile q contre coût d'un achat à la prévision ponctuelle, sur la période d'estimation, avec la différence appariée et un intervalle à 95 % par bootstrap par blocs de 7 jours (10 000 tirages, graine 20261117). Le critère de l'ADR 0001 se juge sur le test. Étiquette : **« q estimé et jugé sur la même période : indication optimiste »**.

**Biais** : aucune correction en v0.3. Le coût est décomposé pour montrer la part due au biais. On publie le coût d'un achat au quantile q diminué du biais moyen de q0,5 sur la période d'estimation, à titre d'information. Étiquette : « borne informative, biais connu après coup, impossible en pratique ».

**Compteur** : q est calculé par une formule fixée d'avance, sans choix entre options. Le compteur reste à 13.

**Étiquettes** : « météo prévue en partie rejouée » ; « période de validation déjà utilisée pour choisir A17 et Q1 (13 comparaisons) » ; « q estimé et jugé sur la même période ».

### Données des prix des écarts

- ENTSO-E Transparency Platform, Imbalance Prices [17.1.G], zone France (code EIC 10YFR-RTE------C), du 15/03/2024 au 31/08/2026. Lire les prix du test ne l'ouvre pas : sa cible reste masquée. Licence CC BY 4.0, mention « ENTSO-E Transparency Platform ».
- API : `https://web-api.tp.entsoe.eu/api`, type de document A85, dates en UTC, au plus un an par requête. La documentation distingue deux champs, `PositiveImbalancePrice` et `NegativeImbalancePrice`. La limite publiée est de 400 requêtes par minute par jeton, avec un code 429 en cas de dépassement.
- Non vérifiés faute de lecture possible : le nom exact du paramètre de zone (documentation Postman illisible par nos outils) et le format de la réponse. Ils sont vérifiés par **un appel de contrôle** sur une seule journée avant tout téléchargement.
- **Estimation écrite avant le premier appel** : 1 appel de contrôle, puis une requête par mois civil (30 mois, du 03/2024 au 08/2026), pour rester loin de la limite de 200 documents par réponse. Soit 31 appels. **Plafond local : 100 appels par jour**, au plus un appel toutes les 2 secondes. **Arrêt définitif au premier code 429.** Une coupure réseau ou une réponse 5xx donne lieu à une seule nouvelle tentative, comptée.
- **Jeton** : lu dans `.env` uniquement, jamais affiché ni journalisé, jamais écrit dans un fichier du cache. Un test vérifie qu'il n'apparaît dans aucune sortie ni aucun fichier écrit.

## 25. Prix des écarts téléchargés et périodes sans prix — 25/11/2026, avant le calcul

Comparaisons sur la validation : 13. Mesures dans l'entraînement : 2.

### Constats de la vérification des données

- **Téléchargement** : 31 appels dans la journée du 25/11/2026, sur un plafond local de 100, sans aucun refus de quota. Un appel de contrôle sur le 15/01/2025, puis 30 requêtes mensuelles de mars 2024 à août 2026. L'appel de contrôle a confirmé le nom du paramètre de zone (`controlArea_Domain`) et le format de la réponse (archive zip contenant un document XML).
- **Deux prix par période** : ENTSO-E publie deux séries, l'une pour les écarts excédentaires (« Excess balance »), l'autre pour les écarts déficitaires (« Insufficient balance »). La première est le prix payé au fournisseur long (PRE positif), la seconde le prix payé par le fournisseur court (PRE négatif).
- **Le prix payé au fournisseur long n'est jamais supérieur au prix payé par le fournisseur court**, sur les 73 043 périodes téléchargées. Cela confirme la règle de RTE et la correspondance entre les deux séries et les deux prix.
- **Les deux prix diffèrent dans plus de 99,7 % des périodes** : ils sont égaux dans 0,2 % des périodes de la validation et de la période d'estimation de q, et dans 0,3 % de celles du test. Écart médian entre les deux prix : 6,42 €/MWh sur la validation, 6,32 €/MWh sur la période d'estimation, 9,18 €/MWh sur le test.
- **Le règlement au quart d'heure commence le 01/01/2025, heure de Paris.** ENTSO-E publie déjà au pas de 15 minutes le 31/12/2024 en temps universel, mais avec deux quarts d'heure égaux dans chaque demi-heure jusqu'à minuit, heure de Paris : ce sont des prix à la demi-heure, recopiés.
- **Périodes sans prix** (dates en heure de Paris) : 23 les 13 et 14/03/2024, avant la validation ; 37 demi-heures les 18, 21, 24, 25/03/2024 et le 14/04/2024 ; 1 quart d'heure le 21/05/2025, dans la période d'estimation ; aucune sur le test.

### Périodes sans prix : une exclusion appariée

- Une période sans prix est retirée à la fois du calcul de q, du coût de l'achat au quantile et du coût de l'achat à la prévision ponctuelle. Les deux stratégies sont toujours comparées sur exactement les mêmes périodes.
- Sont publiés, pour la période d'estimation de q, la validation et le test : le nombre de périodes exclues et leurs dates.
- La même règle vaut pour le test, écrite dès maintenant, même s'il est complet aujourd'hui.

### Le 31/12/2024

Ce jour relève encore du règlement à la demi-heure. Il est traité comme les jours d'avant : une seule période de 30 minutes par demi-heure, au prix recopié. Le code vérifie que les deux quarts d'heure de chaque demi-heure de ce jour ont le même prix, et un test automatique vérifie que ce jour n'est pas compté deux fois et que son coût est égal à celui d'un calcul à la demi-heure.

### Rattachement d'une demi-heure aux périodes de règlement

Avec la convention retenue en entrée 3, la demi-heure étiquetée t couvre l'intervalle (t − 15 min, t + 15 min]. Suivant l'ADR 0001 (« chaque demi-heure se coupe en deux quarts d'heure de même puissance moyenne »), elle se coupe en deux quarts d'heure qui commencent à t − 15 min et à t. Chacun porte le même écart de puissance, soit un quart d'heure d'énergie, et chacun est réglé au prix de la période de règlement qui le contient : un quart d'heure en 2025 et après, une demi-heure avant. Au pas de 30 minutes, une demi-heure de consommation se répartit ainsi pour moitié sur deux périodes de règlement voisines. Pour la formule B, chaque quart d'heure prend le signe de l'écart de la prévision ponctuelle de sa demi-heure.

## 26. Résultats de la décision d'achat de la v0.3 — 25/11/2026

Comparaisons sur la validation : 13, inchangé. Règles des entrées 24 et 25 appliquées telles qu'écrites ; aucune règle ne change et rien n'est corrigé en v0.3. Résultats : `docs/v0.3-decision/data/decision-achat.json`. Deux exécutions donnent le même fichier, d'empreinte sha256 `7f796dcbdcbc34863b26bc0d2ea5bc77402f4c567ee717da3d61748eda848873`.

Étiquettes : « météo prévue en partie rejouée » ; « période de validation déjà utilisée pour choisir A17 et Q1 (13 comparaisons) » ; « q estimé et jugé sur la même période : indication optimiste ».

**Période d'estimation** : du 01/01 au 31/08/2025, 11 662 demi-heures, soit 23 323 quarts d'heure jugés. Pour une part de marché de 1 %, l'énergie consommée est de 2 925 111 MWh.

### Résultat avec le prix de référence de 61,1 €/MWh

| | Valeur |
|---|---|
| Pénalité quand on est court (Cu) | 10,97 €/MWh, sur 9 774 quarts d'heure |
| Pénalité quand on est long (Co) | 12,80 €/MWh, sur 13 549 quarts d'heure |
| q | 0,4616 |
| Coût de l'achat à la prévision ponctuelle | 1 015 766 €, soit 0,3473 € par MWh consommé |
| Coût de l'achat au quantile q | 1 015 166 €, soit 0,3471 € par MWh consommé |
| Différence (quantile − prévision) | −599 € ; intervalle à 95 % de −123 888 € à +136 687 € |
| Différence par MWh consommé | −0,0002 € ; intervalle de −0,0424 € à +0,0467 € |

L'intervalle vient du bootstrap par blocs d'une semaine de la règle : la moyenne de la différence par quart d'heure et ses bornes, multipliées par le nombre de quarts d'heure jugés. Il couvre un gain ou une perte d'environ 13 % du coût : l'achat au quantile ne se distingue pas de l'achat à la prévision ponctuelle.

**Sensibilité au prix de référence.** Avec 40 €/MWh, la pénalité quand on est long devient négative (−8,30 €/MWh). Avec 100 €/MWh, c'est la pénalité quand on est court qui l'est (−27,93 €/MWh). Dans les deux cas, la règle ne s'applique pas, et l'achat reste la prévision ponctuelle, comme l'entrée 24 le prévoyait.

### Conclusion

Avec un prix de référence fixe, la règle du vendeur de journaux ne peut pas être jugée de façon fiable. Le signe des pénalités dépend de cette hypothèse, puisque 61,1 €/MWh tombe entre les moyennes des deux prix d'écart (54,2 et 64,1). Le coût réel d'un écart se mesure face au prix du marché de la veille de la même période, qui n'est pas disponible sous licence ouverte.

**Prédiction écrite pour le test** : le critère de décision a de fortes chances d'être indiscernable, ou d'échouer, pour les raisons ci-dessus.

### Le biais

Q1 recentre déjà la prévision sur la médiane des résidus passés, et il reste pourtant +311 MW de biais moyen sur q0,5. L'erreur médiane de q0,5 est de +324 MW : le biais ne vient pas de quelques valeurs extrêmes. La prévision ponctuelle a elle-même un biais moyen de +298 MW.

| Mois | Prévision ponctuelle | q0,5 | Recentrage par Q1 |
|---|---|---|---|
| Janvier 2025 | +364 MW | +472 MW | +108 MW |
| Février | +831 MW | +903 MW | +72 MW |
| Mars | +1 017 MW | +1 074 MW | +57 MW |
| Avril | +381 MW | +436 MW | +55 MW |
| Mai | +352 MW | +347 MW | −5 MW |
| Juin | +794 MW | +770 MW | −24 MW |
| Juillet | −1 140 MW | −1 217 MW | −77 MW |
| Août | −141 MW | −221 MW | −80 MW |

Le biais dérive : il va de +1 017 MW en mars à −1 140 MW en juillet. Le recentrage de Q1, entre −80 et +108 MW, ne suit pas cette dérive, probablement à cause du retard de sa fenêtre (3 à 4 mois) et de la variation du biais selon les saisons. Une correction constante ne suffirait donc pas.

Borne calculée avec le biais de la période elle-même, impossible en pratique : l'achat au quantile q diminué du biais moyen de q0,5 coûterait 974 284 €, soit 0,3331 € par MWh consommé.

### Pour information

- **Formule A** (moyennes sur toutes les périodes) : Cu = 2,99 €/MWh, Co = 6,92 €/MWh, q = 0,30.
- **Courbe du coût selon le quantile d'achat, qui n'est pas une option** : le coût est le plus bas entre les quantiles 0,30 et 0,40 (de 999 375 € à 1 003 535 €), et remonte nettement au-dessus de 0,5 (1 037 865 € à 0,5, 1 618 711 € à 0,9). q = 0,46 en est proche.
- **Couverture empirique de q** : 54,69 % des demi-heures ont une consommation sous le quantile q, pour une cible de 46,16 %, à cause du biais.
- **q mois par mois** : non défini en janvier, février, mai, juillet et août (Cu ou Co non positif) ; 0,78 en mars, 0,001 en avril, 0,57 en juin.
- **q sur toute la validation** (du 15/03/2024 au 31/08/2025) : 0,29.

### Périodes sans prix

Quarts d'heure exclus des deux stratégies à la fois : 1 sur 23 324 pendant la période d'estimation (21/05/2025) ; 75 sur 51 356 pendant la validation (les 18, 21, 22, 24, 25 et 26/03/2024, le 14/04/2024 et le 21/05/2025) ; aucun sur le test. Les dates des 22 et 26/03/2024 apparaissent ici et non dans l'entrée 25, parce qu'un quart d'heure est rattaché ici au jour livré de sa demi-heure.

Comparaisons sur la validation après cette entrée : 13. Mesures dans l'entraînement : 2.

## 27. Chaîne quotidienne de la v0.4 — règle écrite le 25/11/2026, avant le code

Comparaisons sur la validation : 13, inchangé ; la v0.4 n'en ajoute aucune. Mesures dans l'entraînement : 2.

### Ne pas ouvrir le test avant la v1.0

**Règle : aucune erreur sur la période de test (du 01/09/2025 au 31/08/2026) n'est calculée, affichée ou utilisée avant la v1.0.** La chaîne tourne donc avec un modèle, une fourchette et un quantile d'achat figés, qui ne lisent aucune consommation du test :

- **Modèle figé** : un nouveau modèle, de même configuration qu'A17 (entrée 1 : LightGBM par défaut, 100 itérations, graine 20261117, 14 variables), entraîné sur tous les jours livrés du 01/01/2017 au 31/08/2025, avec la météo ERA5. Ce n'est pas une comparaison : la configuration est figée, seule la fin de l'entraînement change, et elle s'arrête à la fin de la validation.
- **Fourchette figée** : pour chaque demi-heure de la journée, les quantiles 0,025, 0,1, 0,5, 0,9 et 0,975 des résidus de la procédure mensuelle (v0.2) sur les jours livrés du 01/09/2024 au 31/08/2025, soit les 12 derniers mois de la validation, avec la météo prévue. Limite : ces résidus viennent de modèles plus anciens, hors échantillon. La fourchette décrit donc un modèle un peu moins bien informé que celui qui tourne.
- **Quantile d'achat figé** : q = 0,4616 (ADR 0005), avec l'étiquette **« règle de la v0.3, non validée »** dans chaque fichier de prévision et dans la documentation de la branche de données. Le volume au quantile q est la prévision plus le quantile de niveau q des mêmes résidus.
- **Traçabilité** : l'empreinte sha256 du fichier du modèle, l'empreinte de la configuration et le commit de création sont enregistrés avec les artefacts figés.
- **Le niveau des 52 semaines** reste calculé normalement, comme une entrée : à midi la veille, il lit le consolidé publié, qui contient des mois du test. C'est le seul chemin par lequel une consommation du test entre dans la chaîne, et elle n'y est jamais comparée à une prévision.

**Test de non-ouverture** : en empoisonnant les consommations de la période de test, le fichier du modèle figé, les écarts de la fourchette et q restent identiques octet par octet. Seule la variable de niveau peut changer, et le test vérifie qu'elle est le seul chemin. **Garde** : les fonctions qui calculent une erreur ou une comparaison appariée lèvent une erreur si on leur passe un jour de la période de test, tant que le test n'est pas ouvert. Un test le vérifie.

**Erreurs du test prospectif** : elles portent sur les jours livrés à partir du 01/09/2026, après la période de test. Elles ne seront calculées qu'à la publication de leur consolidé (règle M+3), et ne touchent jamais la période de test.

### La chaîne

- **Jour prévu** : le lendemain D, ses 48 demi-heures (46 ou 50 les jours de changement d'heure). Décision : midi, heure de Paris, la veille.
- **Deux départs planifiés**, sur GitHub Actions, à **8 h 20 et 9 h 15 UTC**. Sur 95 calculs mesurés en v0.0, le calcul de 00 UTC est disponible, dépôt sur la copie AWS plus 2 h de marge, entre 7 h 52 et 9 h 09 UTC. En été, midi à Paris est à 10 h UTC.
  - Chaque départ vérifie d'abord que le calcul de 00 UTC de la veille est disponible : dépôt sur la copie AWS d'Open-Meteo plus 2 h, et calcul effectivement servi par l'API. Sinon, le premier départ s'arrête proprement, sans erreur, et le second réessaie.
  - Si le second départ ne trouve toujours pas ce calcul, la règle du calcul de secours de l'ADR 0002 s'applique : chaque heure est prise dans le calcul antérieur le plus récent qui la couvre. Ce secours est enregistré comme tel.
- **Une seule prévision par jour livré** : si un fichier de prévision existe déjà pour D, la chaîne n'écrit rien. La première prévision faite l'emporte, et une seconde ne l'écrase jamais.
- **Pas de prévision si une entrée manque** après le calcul de secours : la chaîne enregistre l'absence et sa cause, sans prévision. En production, aucune valeur manquante n'est laissée au modèle.
- **Contenu d'un fichier de prévision** : pour chaque demi-heure, la prévision centrale, les cinq quantiles et le volume au quantile q. S'y ajoutent l'heure exacte (date et heure UTC) du calcul météo utilisé pour chaque variable, avec la mention d'un éventuel calcul de secours ; le niveau des 52 semaines utilisé ; les empreintes du modèle et de la configuration ; et les étiquettes.

### La preuve qu'une prévision précède la consommation

L'horodatage de Git ne prouve rien : les dates d'auteur et de commit se règlent à la main. La preuve vient de GitHub :

- chaque fichier de prévision enregistre **l'identifiant de l'exécution du workflow** et **son heure de départ**, telles que GitHub les fournit ;
- il enregistre aussi **l'empreinte sha256 de son contenu de prévision**, qui est aussi écrite dans le journal de l'exécution ;
- **le statut « à l'heure » ou « en retard »** se juge sur l'heure, enregistrée par GitHub, de la fin de l'étape qui produit la prévision, lue par l'API de GitHub dans l'étape suivante. Une prévision terminée après midi, heure de Paris, la veille, est « en retard ». La part de prévisions à l'heure est publiée.

**Limite** : la preuve dépend de la conservation des journaux d'exécution par GitHub, qui est limitée dans le temps. Le dépôt garde donc la prévision, son empreinte et l'identifiant de l'exécution.

### Données et appels

- **Open-Meteo** : le calcul ECMWF de 00 UTC aux 12 points, soit 12 appels par jour, et une lecture de l'heure de dépôt sur la copie AWS. Le dépôt ne garde que l'indice national horaire de chaque calcul, sous licence CC BY 4.0, avec la mention de la source.
- **éCO2mix** (ODRÉ) : un téléchargement par mois, deux fichiers, pour calculer le niveau des 52 semaines des décisions du mois. Seul ce niveau, une moyenne, est publié, jamais la série.
- **ENTSO-E** : reporté à la v0.5.
- Plafonds et arrêts au premier refus de quota : ceux des clients existants.

### La branche de données `donnees/previsions`

Un court README donne les sources et leurs licences (éCO2mix sous Licence Ouverte 2.0, Open-Meteo sous CC BY 4.0), le format des fichiers et l'étiquette **« prévisions produites par ce projet, pas des données RTE »**.

### Alerte

Un seul ticket GitHub ouvert à la fois. Une nouvelle panne ajoute un commentaire au ticket existant, et le retour à la normale ajoute un commentaire puis ferme le ticket.

### Garde-fous testés, sans réseau

- un test de bout en bout qui fait tourner la chaîne à une date donnée, avec de faux clients ;
- un test de fuite : tout ce qui est publié après midi la veille est empoisonné, et la prévision ne change pas ;
- le test de non-ouverture et le garde décrits plus haut ;
- un test d'idempotence : une seconde exécution le même jour n'écrase rien ;
- aucun appel réseau dans la CI.

## 28. Précision sur le niveau mensuel — 25/11/2026, avant toute exécution

Comparaisons sur la validation : 13, inchangé.

La règle M+3 suppose le consolidé du mois M publié le 1er du mois M+3. Or le 14/11/2026, l'export d'ODRÉ s'arrêtait encore au 31/08/2026. Si un mois n'est pas publié à temps, le niveau des 52 semaines reste vide, et la chaîne n'émet pas de prévision (entrée 27). Pour ne pas perdre un mois entier, le niveau est recalculé les 2, 9, 16 et 23 de chaque mois, avec deux limites :

- une valeur déjà publiée ne change jamais ;
- un niveau vide n'est rempli que si la décision de son jour livré (midi la veille) est encore à venir. Un jour passé sans niveau reste sans prévision : il n'est jamais rattrapé après coup.

Un test vérifie ces deux limites.

## 29. Repli du niveau quand le consolidé n'est pas publié à temps — 30/11/2026, avant tout calcul

Comparaisons sur la validation : 13, inchangé.

**Constat.** Le 30/11/2026, l'export consolidé d'ODRÉ s'arrête toujours au 31/08/2026 (vérifié sur l'API d'ODRÉ) : septembre n'existe qu'en données temps réel. La règle M+3 suppose le consolidé de septembre publié pour les décisions de décembre. Les 31 niveaux de décembre sont donc vides, et avec l'entrée 28 seule, la chaîne n'émettrait aucune prévision tant que septembre n'est pas publié, à une date que rien n'annonce.

**Règle, pour la chaîne quotidienne seulement :**

- le niveau reste celui de la règle M+3 chaque fois que sa fenêtre de 52 semaines est complète ;
- sinon, **repli** : les 52 semaines qui finissent à la fin du dernier mois entièrement couvert par le consolidé téléchargé, sans jamais finir après la fin prévue par la règle M+3, avec le même seuil de complétude (99 % des demi-heures) ;
- le téléchargement a lieu avant la décision : le repli n'utilise que des données publiées à midi la veille. Aucune donnée temps réel n'entre dans le niveau ;
- chaque niveau de repli est noté dans le fichier du mois, avec la fin de sa fenêtre, et chaque prévision publie la règle qui a donné son niveau ;
- l'entrée 28 s'applique toujours : une valeur publiée ne change jamais, et un niveau n'est rempli que pour une décision encore à venir. Quand septembre sera publié, seuls les niveaux encore vides prendront la valeur de la règle M+3 ;
- le modèle figé, la fourchette, q et la table d'entraînement ne changent pas.

**Limite.** Un niveau de repli finit un mois plus tôt que celui avec lequel le modèle a été validé. L'écart attendu est faible, puisque c'est une moyenne sur 52 semaines décalée d'un mois, mais il n'a pas été mesuré sur la validation. Les prévisions concernées sont repérables par leur règle, pour l'évaluation prospective.

## 30. Page de démonstration (v0.5, première étape) — 30/11/2026, avant le code

Comparaisons sur la validation : 13, inchangé ; la page n'en ajoute aucune.

**But.** Montrer en une page, à un lecteur non spécialiste, la prévision du lendemain, sa fourchette, la décision d'achat et la fiabilité de la chaîne. Décisions prises sur la maquette du 30/11/2026 : la structure de la maquette ; le volume d'achat exprimé pour un fournisseur à 1 % de part de marché, comme en v0.3 ; le français ; un hébergement sur GitHub Pages, gratuit pour un dépôt public. AWS est écarté pour la page : son offre gratuite s'arrête au plus tard 6 mois après l'ouverture du compte, puis le compte est suspendu (FAQ de l'offre gratuite d'AWS, lue le 30/11/2026).

**Contenu.**

- Quatre chiffres clés : le pic attendu, avec l'intervalle à 80 % ; le creux ; l'énergie du jour ; le volume d'achat proposé pour le fournisseur à 1 %.
- La courbe des 48 demi-heures, avec les intervalles à 80 % et à 95 %.
- La règle d'achat expliquée en une phrase, avec l'avertissement « règle de la v0.3, non validée ».
- La fiabilité : l'erreur de la validation, présentée comme mesurée sur des données passées ; l'historique de toutes les prévisions et absences, avec leur statut, leur marge avant midi et le lien vers leur exécution GitHub ; un tableau mois par mois de l'erreur en conditions réelles, comparée à « répéter la semaine précédente » et à la prévision de RTE publiée après midi. Ce tableau porte sur les mêmes jours et les mêmes demi-heures pour les trois colonnes, ne contient que des erreurs agrégées, et reste vide, avec une phrase qui le dit, tant que la consommation consolidée du mois n'est pas publiée.
- Si la chaîne a écrit une absence, la page l'affiche avec sa cause, au lieu d'une prévision.
- Les mentions « prévisions produites par ce projet, pas des données RTE », les limites et les sources avec leurs licences.

**Ce que la page ne contient jamais :** aucune série ni courbe de RTE (ni consommation réelle, ni prévision de RTE) ; aucune donnée de la période de test ; aucune donnée personnelle, aucun cookie, aucun outil de mesure d'audience, aucun script venu d'un autre site, aucun formulaire.

**Sécurité, selon la liste des failles classiques d'une mise en ligne.** La page est un site fixe (HTML, CSS et images SVG) régénéré par la chaîne : pas de serveur, pas de base de données, pas de compte ni de connexion, aucune clé envoyée au navigateur, aucun appel d'API depuis le navigateur, aucun téléversement, aucun prix ni quantité modifiable par le visiteur, aucun modèle de langage. Sont donc sans objet : l'accès administrateur, l'accès aux données d'un autre, l'injection SQL, les droits par ligne, les tâches en arrière-plan, la limitation des requêtes et le test de charge, la page étant servie par le réseau de diffusion de GitHub (limite souple de 100 Go de bande passante par mois). Restent :

- **l'injection de script** : chaque valeur insérée dans la page est échappée, et une politique de sécurité du contenu stricte, posée par une balise de la page, n'autorise que les fichiers de la page elle-même ; la page ne contient aucun JavaScript, et les liens externes s'ouvrent sans transmettre la page d'origine. Un test vérifie l'échappement d'une valeur piégée et l'absence de script ;
- **le transport** : HTTPS imposé par le réglage de GitHub Pages. Limite acceptée : GitHub Pages ne permet pas d'ajouter des en-têtes HTTP, dont celui qui interdit l'affichage de la page dans le cadre d'un autre site ; le risque est faible, la page ne permettant aucune action ;
- **la publication** : un job séparé, seul à recevoir les droits `pages: write` et `id-token: write`, dans l'environnement `github-pages` limité à la branche `main` ; le job qui construit la page n'a aucun droit d'écriture ; actions épinglées par SHA ; le test des workflows est étendu à ces règles ;
- **les conditions de GitHub Pages** : un site de moins de 1 Go, sans usage commercial ni transaction sensible ;
- **avant la mise en ligne** : un audit `/audit-securite` du dépôt ; après : une vérification en ligne de la page et de ses en-têtes.

**Limite.** La page n'est à jour que lorsque la chaîne a tourné, c'est-à-dire chaque matin à la main jusqu'au déclencheur automatique.

## 31. Protocole d'ouverture du test (v1.0) — 30/11/2026, avant le script et avant toute ouverture

Comparaisons sur la validation : 13, inchangé. L'ouverture du test n'est pas une comparaison : elle juge une procédure déjà choisie, sans rien choisir.

Cette entrée ne fixe rien de nouveau. Elle rassemble ce que les ADR 0001, 0004 et 0005 ont déjà décidé, pour que l'ouverture se fasse une seule fois, sans aucun choix après avoir vu un résultat.

### Données, vérifiées le 30/11/2026 sans aucune erreur calculée

- **Consommation** : éCO2mix téléchargé le 14/11/2026, empreintes sha256 dans `docs/v0.1-prevision-ponctuelle/data/table-resume.json`. Sur le test (01/09/2025 au 31/08/2026), 17 515 demi-heures consolidées sur 17 520.
- **Exclusions, les mêmes pour le modèle et pour toutes les références** : les 4 demi-heures de l'heure ambiguë du 26/10/2025 (écartées depuis la v0.1) et la demi-heure absente du 01/01/2026 à 00 h 00. Toute demi-heure où une référence n'est pas calculable est retirée de la comparaison avec cette référence, et le nombre retiré est publié.
- **Entrées** : météo, calendrier et niveau complets sur les 17 520 demi-heures ; calcul de secours de la météo sur 4 jours (24 au 27/06/2026), enregistré.
- **Prix des écarts** : 35 040 quarts d'heure sur 35 040. Un quart d'heure sans prix serait retiré des deux stratégies d'achat à la fois (ADR 0005).

### Procédure, figée par les ADR 0001 et 0004

- **Prévision** : chaque mois M du test, un modèle de configuration A17 (LightGBM, 100 itérations, graine 20261117, 14 variables, entraînement depuis le 01/01/2017 sur la météo ERA5) apprend jusqu'à la fin de M − 4, puis prévoit le mois avec la météo prévue de la veille (calcul ECMWF de 00 UTC). Fenêtre croissante : les mois du test déjà publiés en consolidé entrent dans l'apprentissage, comme dans la réalité.
- **Fourchette (Q1)** : prévision plus les quantiles 0,025, 0,1, 0,5, 0,9 et 0,975 des résidus de la même demi-heure, sur les jours publiés à midi la veille (jusqu'à la fin de M − 3, fin de M − 4 pour le 1er du mois), dans les 12 derniers mois civils disponibles, calculés avec la météo prévue ; au moins 90 jours de résidus.
- **Achat** : au quantile q = 0,4616 (ADR 0005), prix de référence fixe de 61,1 €/MWh, part de marché de 1 %, deux prix d'écart au pas de 15 minutes.

### Critères, ceux de l'ADR 0001, sans modification

| Critère | Réussite | Échec |
|---|---|---|
| MAPE par demi-heure | Au plus 0,5 × la MAPE du naïf J-7 sur les mêmes demi-heures | Plus de 0,75 × ; entre les deux, « insuffisant » |
| Couverture | 80 % entre 75 et 85 %, **et** 95 % entre 92 et 98 % | Une des deux hors de sa plage |
| Pinball moyen (niveaux 0,025 à 0,975) | Meilleur que la référence de quantiles (naïf J-7 plus quantiles empiriques de ses erreurs passées par demi-heure, 12 derniers mois de consolidé disponibles à midi la veille) | Égal ou moins bon |
| Décision | Coût de l'achat au quantile q inférieur au coût de l'achat à la prévision ponctuelle | Égal ou supérieur |

Le verdict suit le texte de l'ADR 0001. Les intervalles à 95 % par bootstrap par blocs d'une semaine (10 000 tirages, graine 20261117) sont publiés à côté de chaque écart, comme information ; ils ne changent pas le verdict.

**Formulation des verdicts (ajoutée le 01/12/2026, avant l'ouverture, après l'essai à blanc).** Sur la validation, l'achat au quantile q « réussit » le critère littéral avec 599 € de moins sur environ un million, alors que l'intervalle va d'un gain de 124 000 € à une perte de 137 000 €. Un verdict « réussite » seul serait trompeur. Le critère ne change pas ; seule sa présentation est précisée :

- chaque verdict porte en plus la mention **« gain démontré : oui »** seulement si tout l'intervalle à 95 % est du bon côté du seuil : pour la prévision, la borne haute du rapport au naïf J-7 au plus 0,5 (objectif atteint « avec une marge sûre », sinon « de justesse ») ; pour la fourchette et la décision, la borne haute de l'écart sous zéro. Sinon, « gain démontré : non ». La couverture, sans intervalle, n'a pas cette mention ;
- chaque verdict est accompagné d'une phrase en langage courant, sans sigle ni terme technique, qui dit ce que le chiffre signifie pour un acheteur d'énergie. Exemple pour la validation : « Objectif atteint sur le papier, mais aucun gain démontré : acheter selon la règle coûte 599 € de moins sur environ un million, un écart trop petit pour être distingué du hasard. »
- le rapport et le README de la v1.0 reprennent ces phrases ; une note de décision y est appelée « note de décision », et un score technique est désigné par ce qu'il mesure.

### Publications complémentaires, déjà prévues

MAPE par trimestre ; couverture par saison et par tranche horaire ; tous les résultats aussi séparés avant et après le 13/05/2026 (changement de cycle de la météo rejouée), sans présenter cet écart comme la mesure de l'avantage ; écart à la prévision J-1 de RTE, brute et corrigée, alignée par la moyenne de f(t − 15) et f(t), étiquetée « avantagée », jamais un critère ; coût en euros comme résultat indicatif. Toutes les sorties sont des chiffres agrégés, jamais une série.

### Prédictions écrites avant l'ouverture, à confirmer ou démentir

- Couverture trop basse en hiver et trop haute en été (v0.2, rapport et README).
- Critère de décision indiscernable, ou en échec (v0.3, rapport).

### Mécanique

1. Un script d'ouverture unique, commité avant l'ouverture. Essayé d'abord **à blanc sur la validation** : il doit y redonner les chiffres déjà publiés (MAPE 2,667 % ; couvertures 77,5 % et 94,2 % ; pinball 288 MW contre 831 MW ; écart de coût de l'achat au quantile q de −599 € sur janvier-août 2025) ; sinon, il est corrigé avant toute ouverture.
2. Un commit dédié passe `guard.TEST_OPEN` à `True`, sur accord explicite.
3. **Une seule exécution.** Sa sortie (chiffres agrégés) est commitée telle quelle, avec l'empreinte des données et le commit du script.
4. **Si une erreur de code est trouvée après l'ouverture** : elle est corrigée dans un commit qui l'explique, le script est relancé une fois, et les deux résultats sont publiés côte à côte, avec la raison. Aucun réglage du modèle, de la fourchette ou de q n'est permis après l'ouverture.
5. Le rapport et l'ADR de la v1.0 publient chaque critère, réussi ou non.

## 32. Preuve durable de l'heure des prévisions (v1.1, premier chantier) — 01/12/2026, avant le code

Comparaisons sur la validation : 13, inchangé. Cette entrée ne touche ni au modèle, ni à la fourchette, ni à q.

La v1.1 est l'étape appelée « v0.5 » dans l'ADR 0006 et le rapport de la v0.4 (voir l'ADR 0007).

**Constat.** Chaque fichier publié sur la branche `donnees/previsions` porte l'identifiant de son exécution et les heures enregistrées par GitHub. La preuve qu'une prévision précède la consommation repose aujourd'hui sur la fiche de cette exécution, consultable sur l'API publique de GitHub. Depuis le 01/10/2026, GitHub supprime les fiches d'exécution d'un dépôt public après 90 jours au plus, sans réglage possible (annonce de GitHub du 01/10/2026, lue le 01/12/2026). La première prévision, pour le 26/11/2026, perdra sa preuve vers le 23/02/2027. L'historique Git ne la remplace pas : ses dates se règlent à la main.

**Ce qu'il faut prouver.** Pour chaque fichier publié par la chaîne, prévision ou absence motivée : que ce fichier exact, identifié par son empreinte sha256 calculée sur ses octets tels que publiés, existait avant midi, heure de Paris, la veille du jour prévu, ou à défaut avant le début de ce jour. La preuve doit être enregistrée par un tiers, durer sans limite connue, ne rien coûter, et se vérifier sans jeton.

### Options vérifiées le 01/12/2026

- **Publication GitHub verrouillée** (« release » immuable). Une fois publiée, ses pièces jointes ne peuvent plus être modifiées ni supprimées, et son tag ne peut être ni déplacé ni réutilisé, même après suppression de la publication. La procédure recommandée est de créer un brouillon, d'y joindre les fichiers, puis de le publier. L'API publique donne, pour la publication, le champ `immutable`, et pour chaque pièce jointe son empreinte (`digest`) et son heure de dépôt (`created_at`) ; la requête de création n'accepte aucune date. GitHub produit aussi une attestation signée, vérifiable avec l'outil `gh`. Le verrouillage est un réglage du dépôt (Settings, section Releases). Sources : documentation de GitHub sur les publications immuables, sur leur vérification et sur l'API des publications. Non dit par la documentation, à mesurer au premier essai : que le réglage existe pour un dépôt personnel gratuit. Déjà mesuré : bond-terms crée des publications depuis un workflow avec le jeton fourni par GitHub et le droit `contents: write` (publication du 30/11/2026).
- **OpenTimestamps.** L'empreinte, et elle seule, est envoyée à des serveurs de calendrier gratuits, sans inscription ni clé, qui l'ancrent dans la chaîne de blocs Bitcoin. La preuve est complète après quelques heures (« upgrade ») et atteste que le fichier existait avant l'heure d'un bloc. Outil `opentimestamps-client` 0.8.0 du 27/10/2026, licence LGPL 3.0 ou ultérieure, Python 3.11 et plus. Aucune condition d'utilisation ni limite publiée n'a été trouvée pour les calendriers. La vérification complète demande un nœud Bitcoin, même allégé, chez le vérificateur. Sources : opentimestamps.org, dépôts et page PyPI du projet.
- **Écartées.** Un horodatage signé par une autorité (norme RFC 3161) : ni les conditions de FreeTSA ni la gratuité durable du service de DigiCert n'ont pu être confirmées. Une capture automatique par l'Internet Archive : aucune condition officielle trouvée pour un usage automatisé.

### Règle

1. **Deux preuves pour chaque fichier publié**, ajoutées à la chaîne quotidienne après la poussée sur la branche de données :
   - une **publication GitHub verrouillée** par jour livré, de tag `preuve-AAAA-MM-JJ`, qui contient le fichier publié, octet pour octet. C'est la preuve précise : l'heure de dépôt de la pièce jointe, enregistrée par GitHub ;
   - un **ancrage OpenTimestamps** de l'empreinte du même fichier. C'est la preuve indépendante de GitHub. Le fichier de preuve est écrit sur la branche de données (`preuves/AAAA-MM-JJ.json.ots`), puis complété par une exécution suivante de la chaîne, dès que les calendriers le permettent. Un fichier de preuve n'a pas besoin d'un stockage de confiance : il se vérifie seul, avec le fichier qu'il couvre.
2. **La preuve ne bloque jamais la prévision.** Elle tourne après la publication. Un échec écrit « preuve manquante » avec sa cause dans le journal de l'exécution, ouvre le ticket d'alerte existant, et ne modifie aucun fichier publié.
3. **Pas de seconde chance trompeuse.** Une publication n'est créée que si l'empreinte du fichier sur la branche est celle de l'exécution qui l'a publié. Une preuve créée plus tard, par une autre exécution, garde sa propre heure : la vérification la classe alors comme tardive, jamais comme à l'heure.
4. **Droits.** Seule l'étape qui crée la publication reçoit le jeton, avec `contents: write`, comme l'étape qui pousse. L'appel aux calendriers se fait sans jeton. Le test des workflows est étendu à ces règles.
5. **Appels réseau.** Par exécution : une publication et une pièce jointe sur GitHub, et au plus 10 requêtes aux calendriers d'OpenTimestamps (ancrage du jour et complément des preuves des jours précédents). Aucun appel dans la CI ni dans les tests, qui utilisent un calendrier factice et une API GitHub simulée.
6. **Vérification.** Un script lit, sans jeton, chaque fichier de la branche de données et vérifie : la publication existe et est verrouillée ; l'empreinte de la pièce jointe égale celle du fichier ; son heure de dépôt est avant midi la veille, ou sinon avant le jour prévu, ou sinon tardive ; le fichier de preuve OpenTimestamps couvre cette empreinte et indique le bloc. La vérification de ce bloc avec un nœud Bitcoin est documentée, mais pas faite par le script.
7. **Jours déjà publiés** (du 26/11/2026 à la mise en service) : aucune preuve ne peut être datée après coup. Leur fiche d'exécution sera capturée à la main dans la Wayback Machine de l'Internet Archive, depuis un navigateur, avant le 23/02/2027, et chaque capture sera notée dans un fichier du dépôt. Une seule capture d'essai d'abord, pour vérifier que la page capturée montre bien les heures de l'exécution.

### Critères, jugés sur une semaine d'observation après la mise en service

- **Réussite** : pour chaque jour livré, la publication existe, est verrouillée, et son empreinte égale celle du fichier ; son heure de dépôt suit de moins de 10 minutes la fin de l'étape de prévision ; la preuve OpenTimestamps est complète en moins de 48 heures ; le script de vérification passe depuis une copie neuve du dépôt, sans jeton.
- **Échec** : un jour sans publication verrouillée, une empreinte différente, ou une preuve OpenTimestamps encore incomplète après 72 heures. Un échec se corrige avant de déclarer le chantier terminé, et il est publié.

**Limites.** La preuve précise reste fournie par GitHub, comme aujourd'hui ; si le dépôt était supprimé, seule la preuve OpenTimestamps resterait, avec une précision de quelques heures. Les jours livrés avant la mise en service n'ont que la capture de leur fiche d'exécution. Le démarrage de la chaîne reste manuel : c'est le second chantier de la v1.1.

## 33. Démarrage automatique de la chaîne (v1.1, second chantier) — 01/12/2026, avant le code

Comparaisons sur la validation : 13, inchangé. Cette entrée ne touche ni au modèle, ni à la fourchette, ni à q, ni à la preuve de l'entrée 32.

**Constat, mesuré le 01/12/2026 sur l'API publique de GitHub.** Les 25 départs programmés du dépôt sont tous partis en retard sur leur heure : de 8,3 à 13,2 heures pour la prévision quotidienne (10 départs, du 26 au 30/11/2026), de 7,6 à 12,9 heures pour la mesure de la disponibilité ECMWF (15 départs, du 16 au 30/11/2026), sauf le premier jour de cette mesure, 2,1 heures. Les deux départs d'un même jour sont décalés à peu près d'autant (30 à 60 minutes d'écart pour 55 minutes programmées). La prévision ne peut se calculer qu'une fois la météo du jour utilisable (dépôt sur la copie AWS d'Open-Meteo + 2 h, entre 7 h 52 et 9 h 09 UTC sur 95 calculs mesurés) et doit être finie avant midi à Paris, soit 11 h UTC en hiver et 10 h UTC en été.

**Ce que dit GitHub (documentation lue le 01/12/2026).** Un départ programmé peut être retardé en période de forte charge, surtout en début d'heure, et certains peuvent être abandonnés ; aucune heure n'est garantie. Les départs programmés partent seulement de la branche principale. Une tâche dure au plus 6 heures. Les machines standard sont gratuites pour un dépôt public. Dans un dépôt public, les départs programmés sont coupés après 60 jours sans activité, sans définition de l'activité.

**Options écartées.** Un service de déclenchement extérieur devrait garder un jeton capable de lancer la chaîne, qui permet aussi de supprimer des exécutions (cron-job.org, déjà écarté par l'ADR 0006) ; aucune autre offre gratuite sans carte n'a été vérifiée. Un ordinateur personnel n'est pas allumé chaque matin.

### Règle

1. **Dix départs programmés** chaque soir et chaque nuit, un par heure de 19 h 37 à 4 h 37 UTC, loin du début d'heure. Le départ manuel reste possible.
2. **Chaque départ, quand GitHub le lance :**
   - s'arrête aussitôt si la prévision ou l'absence du jour livré existe déjà ;
   - s'arrête aussitôt, sans rien écrire, s'il arrive avant 3 h 30 UTC : il ne pourrait pas attendre la météo dans la limite de durée d'une tâche ;
   - sinon, attend que la météo du jour soit utilisable, avec un contrôle toutes les 10 minutes, puis calcule ;
   - si la météo n'est toujours pas utilisable 30 minutes avant midi à Paris, calcule avec le calcul de secours, comme le second départ actuel.
3. **Un seul calcul par jour.** Les départs partagent un même groupe : un seul tourne à la fois, et celui qui suit trouve la prévision déjà écrite. La règle « une seule prévision par jour livré, jamais réécrite » ne change pas.
4. **Couverture attendue.** Avec ces dix départs, un départ au moins arrive entre 3 h 30 UTC et 30 minutes avant midi pour tout retard compris entre 0 et environ 14 heures en été, 15 heures en hiver. Cela couvre tous les retards mesurés.
5. **Recours manuel.** Si aucune prévision n'est publiée à 11 h, heure de Paris, la chaîne est lancée à la main, comme en v0.4, et le jour est compté comme un échec du démarrage automatique.
6. **Mesure.** Chaque exécution enregistre son heure de départ programmée et son heure de départ réelle dans son journal ; le bilan de l'observation publie, pour chaque jour, le retard du départ qui a calculé.

### Critères, jugés sur une semaine d'observation après la fusion sur la branche principale

- **Réussite** : 7 jours sur 7 calculés avant midi, heure de Paris, sans lancement manuel.
- **Insuffisant** : 5 ou 6 jours sur 7. Les retards mesurés décident d'un réglage des heures de départ, écrit avant d'être appliqué, et d'une nouvelle semaine.
- **Échec** : 4 jours sur 7 ou moins. L'option est abandonnée et le lancement manuel reste la règle, en attendant une autre solution gratuite.

**Limites.** Un retard de plus de 14 heures ou des départs abandonnés par GitHub font manquer la prévision ; le recours manuel reste alors nécessaire. Les départs qui attendent occupent une machine de GitHub pendant plusieurs heures, sans coût pour un dépôt public. La page de démonstration se reconstruit après chaque exécution, y compris celles qui s'arrêtent sans rien écrire. La règle des 60 jours d'inactivité reste à surveiller : la documentation ne dit pas si les écritures quotidiennes sur la branche de données comptent comme activité.

### Complément du 02/12/2026, avant le code

**Constat.** Le second départ programmé du 01/12/2026, prévu à 9 h 15 UTC, est parti le 02/12 à 6 h 53 UTC, avec 21 h 38 de retard. Arrivé avant que la météo du jour soit utilisable, il a appliqué la règle du second départ et calculé la prévision du 03/12 avec la météo de secours, celle de la veille. Cette prévision est publiée, « à l'heure », et ne sera pas réécrite. Deux points de la règle ci-dessus tombent : un retard de 21 h 38 dépasse la couverture du point 4, et un second départ très en retard dégrade la prévision au lieu de la sauver. Le lancement manuel du même matin, depuis la branche de la v1.1, a trouvé la prévision déjà écrite : la preuve de l'entrée 32 n'a donc pas pu être essayée.

**La règle devient**, à la place des points 1, 2 et 4 :

1. **Un départ programmé par heure, toute la journée**, à la 37e minute. Les départs d'un même jour arrivent à peu près avec le même retard (30 à 60 minutes d'écart mesuré pour 55 minutes programmées) : quel que soit ce retard, ils arrivent donc environ une fois par heure.
2. **Chaque départ, programmé ou manuel**, appelle « limite » l'instant situé 30 minutes avant midi, heure de Paris, la veille du jour livré, et :
   - s'arrête aussitôt si la prévision ou l'absence du jour livré existe déjà ;
   - calcule si la météo du jour est utilisable ;
   - sinon, s'arrête sans rien écrire s'il reste plus de 4 heures avant la limite : un départ suivant prendra le relais ;
   - sinon, attend la météo du jour, avec un contrôle toutes les 10 minutes, jusqu'à la limite au plus ;
   - à la limite, si la météo du jour n'est toujours pas utilisable, calcule avec la météo de secours.
   La distinction entre premier et second départ disparaît. La météo de secours n'est plus jamais utilisée avant la limite.
3. **Un départ qui arrive après midi** pour un jour encore sans prévision calcule quand même : la prévision est publiée « en retard », comme en v0.4.
4. **Couverture.** Il suffit qu'un départ arrive dans les 4 heures qui précèdent la limite, ou entre la limite et midi. Avec un départ par heure, environ quatre départs tombent dans cette fenêtre chaque jour, quel que soit le retard. La prévision ne manque que si GitHub abandonne ou retarde fortement tous ces départs.

Les points 3, 5 et 6, les critères et les limites ci-dessus restent valables. Limites ajoutées : 24 départs par jour, dont la plupart s'arrêtent en moins d'une minute ; la page de démonstration se reconstruit après chacun.

### Ajout du 03/12/2026, avant le résultat de tout jour concerné : la semaine d'observation

La règle fait commencer la semaine d'observation après la fusion sur la branche principale, faite le 02/12/2026 vers 10 h 40 UTC. Le jour livré du 04/12 ne pouvait pas être calculé par un nouveau départ : le premier, programmé le 02/12 à 11 h 37 UTC, ne pouvait arriver qu'avec le retard alors constaté, environ 24 heures (départ du niveau mensuel programmé le 02/12 et parti le 03/12 à 6 h 03 UTC), donc après la limite du 03/12 à 10 h 30 UTC. À 10 h UTC le 03/12, aucun nouveau départ n'était arrivé. La prévision du 04/12 a été lancée à la main, à 9 h 55 UTC, et ses deux preuves ont fonctionné.

**La semaine d'observation porte donc sur les jours livrés du 05 au 11/12/2026.** Le 04/12 en est exclu pour cette seule raison, mesurée, et non pour son résultat : il reste publié dans le bilan, avec la mention « hors semaine d'observation ». Cet ajout est écrit avant toute prévision de la semaine. Le bilan est lancé le 14/12/2026, quand l'ancrage du 11/12 a eu ses 72 heures. Les critères et les verdicts ne changent pas.

Cet ajout a été poussé sur GitHub le 04/12/2026, après la prévision du 05/12, qui a réussi. Son antériorité ne repose que sur l'historique local : la date d'un commit se règle à la main et ne la prouve pas.

## 34. Liens de preuve de la page de démonstration (clôture de la v1.1) — 15/12/2026, avant le code

Comparaisons sur la validation : 13, inchangé. Cette entrée ne touche ni au modèle, ni à la fourchette, ni aux fichiers publiés, ni aux preuves elles-mêmes.

**Constat, relevé sur la page en ligne le 15/12/2026.** Deux éléments de la page de démonstration (entrée 30) contredisent la v1.1 :

- chaque ligne de l'historique mène, par son lien « preuve GitHub », à la fiche de l'exécution, que GitHub efface 90 jours au plus après l'exécution. C'est la trace que l'entrée 32 a jugée insuffisante ; le premier lien cessera de fonctionner vers le 23/02/2027 ;
- la phrase sous l'historique dit encore que les prévisions sont lancées à la main chaque matin, alors que l'entrée 33 a réussi.

**Ce que sait la construction de la page.** Le job qui construit la page lit toute la branche de données, dossier `preuves/` compris, sans appel réseau et sans la liste des publications GitHub. Dans le workflow quotidien, l'ancrage OpenTimestamps tourne même si la création de la publication verrouillée a échoué : la présence du fichier de preuve ne garantit donc pas à elle seule que la publication existe. Mais un tel échec fait échouer l'exécution, ce qui ouvre le ticket d'alerte, et le script de vérification de l'entrée 32 le signale.

**Options.** (1) Le fichier de preuve décide du lien ; (2) une date fixe, le 04/12/2026, décide du lien : un jour sans publication donnerait un lien mort que rien ne signale ; (3) la construction de la page lit la liste des publications sur l'API de GitHub : exact, mais un appel réseau à chacune des quelque 24 constructions par jour, et une panne possible de la page. L'option (1) est retenue.

### Règle

1. **Lien de chaque jour de l'historique**, prévision ou absence : si `preuves/AAAA-MM-JJ.json.ots` existe sur la branche de données, le lien, intitulé « preuve durable », mène à la publication verrouillée `preuve-AAAA-MM-JJ` (`/releases/tag/preuve-AAAA-MM-JJ` du dépôt). Sinon, il mène à la fiche de l'exécution, intitulé « fiche d'exécution », comme avant, et seulement pour un identifiant fait de chiffres.
2. **Les jours livrés du 26/11 au 03/12/2026** n'ont pas de fichier de preuve : ils gardent le lien vers leur fiche d'exécution. Le remplacement de ce lien par la capture de la Wayback Machine, une fois faite (`docs/v1.1-chaine/captures-wayback.md`), sera une étape à part.
3. **La phrase sous l'historique** devient : « La chaîne démarre seule chaque jour. Chaque prévision a deux preuves de son heure : une copie déposée sur GitHub qui ne peut plus être modifiée, et une inscription dans la chaîne Bitcoin, par le service OpenTimestamps. »
4. **Sécurité inchangée** : la date du lien vient du nom d'un fichier de la branche de données ; elle n'est mise en lien que si elle a la forme d'une date valide. Toute valeur reste échappée, et la page ne contient toujours aucun script.
5. **Tests**, sans réseau : lien vers la publication quand le fichier de preuve existe, vers la fiche sinon ; identifiant non numérique ou date mal formée jamais mis en lien ; nouvelle phrase présente, ancienne absente.

**Limite.** Un jour dont le fichier de preuve existe mais dont la publication a échoué aurait un lien mort ; ce cas est signalé par le ticket d'alerte et par le script de vérification.

## 35. Lisibilité de la page de démonstration — 15/12/2026, avant le code

Comparaisons sur la validation : 13, inchangé. Cette entrée ne change aucun chiffre, aucun fichier publié ni aucune règle de l'entrée 34 sur les liens de preuve.

**Constat, relevé sur la page en ligne le 15/12/2026.** Un visiteur qui arrive sans le README ne sait pas qui fait la prévision ni pourquoi l'heure de midi compte. L'historique, qui s'allonge d'une ligne par jour, occupe déjà la moitié de la page avec 21 lignes. L'encadré « Et la décision d'achat ? » parle d'une règle que la page n'a jamais présentée.

**Options pour l'historique.** (1) Afficher les 7 derniers jours et renvoyer vers la branche de données : les liens de preuve des jours plus anciens disparaissent de la page ; (2) afficher les 7 derniers jours, puis les autres dans un bloc repliable `<details>`, qui fonctionne sans JavaScript : tous les liens de preuve restent sur la page ; (3) une page séparée pour l'historique : un second fichier à construire et à tester. L'option (2) est retenue.

### Règle

1. **Une phrase de présentation** sous le titre : « Un projet personnel prévoit ici la consommation électrique française du lendemain avec les seules données disponibles à midi la veille, l'heure où un fournisseur doit acheter son énergie. », suivie d'un lien « Comment ça marche » vers le README du dépôt. La phrase « Un fournisseur doit acheter son énergie la veille avant midi », qu'elle remplace, disparaît de la ligne de publication.
2. **L'historique** montre les 7 jours les plus récents, prévisions et absences confondues, puis les autres dans un bloc repliable intitulé « Les N jours précédents », N étant leur nombre. Sans jour plus ancien, pas de bloc. L'ordre, les colonnes et les liens de preuve ne changent pas.
3. **L'encadré sur l'achat** est retiré. Sa phrase devient une ligne de la liste « À savoir » : « Une règle d'achat tirée de la fourchette a été essayée puis abandonnée : sur l'année de test, elle a coûté plus cher qu'acheter la prévision centrale (environ X € par MWh consommé, chiffre indicatif). », X venant du résultat du test, comme aujourd'hui. Avant l'ouverture du test, rien ne change.
4. **Sécurité inchangée** : aucun script, la politique de sécurité du contenu reste la même, toute valeur venue d'un fichier reste échappée.
5. **Tests**, sans réseau : phrase de présentation et lien vers le README présents ; avec 9 jours, 7 lignes visibles et un bloc « Les 2 jours précédents » ; avec 7 jours ou moins, pas de bloc ; plus d'encadré d'achat, et la ligne d'achat présente dans « À savoir » après l'ouverture du test.
