# Transmettre une consigne à un agent : ce qui est prouvé, ce qui ne l'est pas

*Note technique NL-001, version courte. Novembre 2026. Rédigée avec des modèles d'IA (Gemini, Codex, Claude), sous la supervision et la responsabilité d'un humain. Ce n'est pas une publication évaluée par des pairs.*

## La question

Quand un humain, ou un agent coordinateur, confie une tâche à un agent d'IA, plusieurs choses doivent être vraies : la consigne est admise, elle est reçue, elle est exécutée, le résultat est remis, puis il est contrôlé. Chacune de ces étapes demande sa propre preuve. Cette note examine une petite chaîne de transmission réelle et sépare ce qui est observé de ce qui est seulement écrit dans le code ou dans les règles.

## Le système étudié

- Un script d'envoi (PowerShell) dépose une consigne pour un agent. Il vérifie d'abord qu'aucun tour de cet agent n'est déjà en cours. Si un tour est actif, il refuse, sauf demande explicite de mise en file. Sinon, il copie la consigne sous un nom horodaté, ajoute une ligne à un journal local, puis appelle le runtime d'agents.
- Les agents tournent dans un runtime local d'orchestration, avec des modèles distants.
- Des règles écrites séparent la capacité technique, la permission et le mandat, et réservent les actes sensibles à une approbation humaine explicite.

## Ce qui est établi

| Point | Comment | Statut |
|---|---|---|
| Le refus d'un tour concurrent précède toute écriture et tout appel à l'agent | lecture du script | Observé dans le code |
| Un envoi est reçu et le tour va jusqu'à sa fin | 18 envois réels relevés dans le journal local, puis retrouvés dans les fils de l'agent : 18 sur 18, chacun suivi d'un événement de fin de tour | Observé en réel, pour un agent servi par un seul runtime |
| L'échec du runtime se voit dans le code de sortie du script | défaut trouvé à la revue (le script sortait toujours en succès), puis corrigé et couvert par un test | Corrigé, testé sur doublure |
| Un contrôle d'exclusion mutuelle peut être vérifié par un test | simulateur fictif (dossier `banc/`) avec entrelacement forcé : 100 sur 100 avec verrou, 0 sur 100 sans verrou | Établi dans le simulateur seulement |

## Ce qui ne l'est pas

- **Le refus n'a jamais été observé en réel.** Le journal n'écrit qu'après le contrôle : un refus ne laisse pas de trace.
- **Le détecteur ne voit qu'un seul runtime.** Il juge un tour inactif après 20 minutes sans événement. Un agent servi par un autre runtime, ou un tour silencieux plus longtemps, n'est jamais refusé. Le script avertit désormais quand il ne peut pas faire le contrôle.
- **Le contrôle n'est pas atomique.** Un tour qui démarre entre le contrôle et l'appel n'est pas vu.
- **La remise et le contrôle du résultat** n'ont pas de preuve propre : une fin de tour ne dit pas que le résultat est juste, ni qu'il a été relu.
- **Les permissions effectives** du runtime n'ont pas été mesurées. Les règles écrites ne prouvent pas que les contrôles mécaniques les appliquent.

## Méthode et leçons

1. **Une trace n'est pas un effet.** Une copie de consigne et une ligne de journal prouvent un envoi préparé, pas une réception. Il faut corréler deux sources indépendantes (ici, le journal de l'émetteur et les fils de l'agent).
2. **Un test qui ne peut pas échouer ne prouve rien.** La première version du test concurrent passait 100 fois sur 100, mais une version sans verrou passait aussi. Seul un entrelacement forcé, avec un mutant qui échoue, distingue les deux.
3. **Analyser et observer le même chemin.** Au départ, le refus était établi par lecture d'un script, et l'essai réel portait sur un autre chemin. La conclusion ne valait pour aucun des deux.
4. **La revue indépendante paie.** Une seconde lecture, par un autre modèle, a trouvé deux défauts réels du script et un oracle aveugle. L'oracle et la sortie en échec sont corrigés ; le détecteur limité à un runtime est seulement signalé par un avertissement.

## Reproduire le banc

```
python -I -B -S banc/banc_nl001.py -v
```

Python 3.14, bibliothèque standard seulement, aucun accès réseau. SHA-256 du fichier : `0e7c9e2d0c50af41243fac4f4abf2550f2a9fe3979d9408b141b651050b1eecb`. Le banc modélise une réservation de salle fictive ; il n'exerce ni le script ni le runtime réels.
