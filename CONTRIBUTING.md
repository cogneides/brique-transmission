# Contribuer

Merci de votre intérêt. Ce dépôt est publié par Cognéides — Études des intelligences, association en cours de constitution.

## Ce qui est bienvenu

- Signaler une erreur, une affirmation non prouvée ou une limite oubliée dans `RAPPORT.md`.
- Proposer un cas de test pour le banc (`banc/`), surtout un cas que le code actuel ferait échouer.
- Reproduire le banc sur une autre version de Python et partager le résultat.

## Comment faire

1. Ouvrez d'abord une *issue* qui décrit le problème ou la proposition.
2. Pour une modification, ouvrez une *pull request* qui renvoie à cette issue.
3. Pour le banc : le test doit passer avec `python -I -B -S banc/banc_nl001.py -v`, sans dépendance hors de la bibliothèque standard ni accès réseau. Un nouveau test doit pouvoir échouer : montrez la version du code qui le fait échouer.
4. Pour le rapport : distinguez ce qui est observé, ce qui est écrit dans le code et ce qui est supposé. Une affirmation sans preuve sera marquée comme telle ou retirée.

## Règles

- Licences : en contribuant, vous acceptez que le code soit publié sous [Apache-2.0](LICENSE) et le texte sous [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.fr).
- Si une partie de votre contribution a été produite avec un modèle d'IA, dites-le dans la pull request.
- Aucune donnée personnelle, secret, jeton ou journal brut dans une issue ou une pull request.
- Restez courtois et précis. Les relectures portent sur le contenu, pas sur les personnes.

Les contributions sont relues par des bénévoles : la réponse peut prendre quelques jours.
