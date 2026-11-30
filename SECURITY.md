# Sécurité

## Signaler une faille

Merci de **ne pas ouvrir d'issue publique** pour une faille. Utilisez le signalement privé de GitHub : onglet **Security**, puis **Report a vulnerability**. Une réponse est donnée sous sept jours.

*English: please do not open a public issue for a vulnerability; use GitHub's private vulnerability reporting (Security tab, "Report a vulnerability").*

## Ce qui est exposé

Le projet n'a ni comptes d'utilisateurs, ni base de données, ni serveur. Les surfaces d'attaque sont :

- **la page de démonstration**, un site fixe sur GitHub Pages, sans JavaScript ni formulaire ni cookie : chaque valeur venue d'un fichier y est échappée, une politique de sécurité du contenu n'autorise que sa propre feuille de style, et un test vérifie qu'une valeur piégée n'y devient jamais un script. Elle est construite par un job sans droit d'écriture et publiée par un autre, seul à avoir les droits de GitHub Pages. Limite acceptée : GitHub Pages ne permet pas d'en-tête interdisant l'affichage dans le cadre d'un autre site ; la page ne propose aucune action ;
- **la chaîne GitHub Actions**, qui écrit chaque jour sur les branches `donnees/previsions` et `donnees/disponibilite-ecmwf` ;
- **les branches de données**, qui servent de preuve qu'une prévision a été écrite avant la consommation qu'elle prévoit ;
- **le jeton ENTSO-E**, utilisé en local pour télécharger les prix des écarts.

## Mesures en place

- Le jeton ENTSO-E n'est lu que dans `.env`, qui n'est jamais versionné. Il est masqué dans les messages d'erreur, et un test vérifie qu'il n'apparaît dans aucune sortie ni aucun fichier.
- Les actions GitHub et les dépôts de pre-commit sont référencés par l'empreinte de leur commit, jamais par une étiquette qui pourrait être déplacée.
- Chaque workflow ne reçoit que les droits dont il a besoin. Le jeton d'écriture n'est jamais gardé dans la copie du dépôt : seules les étapes qui lisent les heures de GitHub ou poussent sur la branche de données le reçoivent, pas celles qui téléchargent ou traitent des données externes. La poussée ignore tout hook ou moniteur de fichiers que ces étapes auraient pu déposer.
- Aucune valeur venue de l'extérieur, ni aucune sortie d'une étape, n'est insérée directement dans un script shell, et aucun workflow ne donne de droits d'écriture à du code venu d'un fork.
- Les dépendances sont verrouillées par `uv.lock`, et la CI refuse un fichier de verrouillage désynchronisé.
- Le XML téléchargé est refusé s'il contient des déclarations de document ou d'entités.
- Les règles de sécurité de ruff (bandit) sont actives.

Un test (`tests/unit/test_workflows.py`) vérifie les règles portant sur les workflows.
