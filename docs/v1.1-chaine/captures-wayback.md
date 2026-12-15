# Captures des fiches d'exécution des jours livrés sans preuve durable

Journal des choix, entrée 32, règle 7. Les jours livrés avant la mise en service de la preuve durable n'ont ni publication verrouillée ni ancrage OpenTimestamps : aucune preuve ne peut être datée après coup. Leur seule trace datée par un tiers est la fiche de leur exécution sur GitHub, qui est supprimée 90 jours au plus après l'exécution. Chaque fiche est donc capturée à la main dans la Wayback Machine de l'Internet Archive, depuis un navigateur, avant sa suppression.

Une capture est conforme si la page capturée montre l'identifiant de l'exécution et son heure de départ.

| Jour livré | Exécution | Fiche sur GitHub | À capturer avant | Capture |
|---|---|---|---|---|
| 26/11/2026 | 45614023473 | https://github.com/mangnathan/day-ahead-load/actions/runs/45614023473 | 23/02/2027 | faite, adresse à compléter |
| 27/11/2026 | 45803553174 | https://github.com/mangnathan/day-ahead-load/actions/runs/45803553174 | 24/02/2027 | à faire |
| 28/11/2026 | 45994494692 | https://github.com/mangnathan/day-ahead-load/actions/runs/45994494692 | 25/02/2027 | à faire |
| 29/11/2026 | 46148993413 | https://github.com/mangnathan/day-ahead-load/actions/runs/46148993413 | 26/02/2027 | à faire |
| 30/11/2026 | 46246155050 | https://github.com/mangnathan/day-ahead-load/actions/runs/46246155050 | 27/02/2027 | à faire |
| 01/12/2026 | 46402309452 | https://github.com/mangnathan/day-ahead-load/actions/runs/46402309452 | 28/02/2027 | à faire |
| 02/12/2026 | 46616111234 | https://github.com/mangnathan/day-ahead-load/actions/runs/46616111234 | 01/03/2027 | à faire |
| 03/12/2026 | 46828141741 | https://github.com/mangnathan/day-ahead-load/actions/runs/46828141741 | 02/03/2027 | à faire |

La date limite est le jour de l'exécution, la veille du jour livré, plus 90 jours. À partir du jour livré du 04/12/2026, chaque fichier a ses deux preuves durables, vérifiées par `scripts/pipeline/verify_proofs.py`.
