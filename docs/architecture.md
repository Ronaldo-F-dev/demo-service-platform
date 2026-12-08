# Architecture de l'application de démonstration

## À quoi sert cette application
Elle n'a pas de valeur métier : elle existe pour **faire circuler une modification** de GitHub jusqu'à
K3s avec une vraie chaîne de livraison. Elle a trois composants, comme l'exige le Projet 3, pour que la
démonstration montre un service exposé, un service interne et une dépendance de données.

## Les trois composants
```mermaid
flowchart LR
  client[Client HTTP] -->|POST /orders| api
  api -->|RPUSH orders:queue| redis[(Redis)]
  worker -->|BLPOP orders:queue| redis
  worker -->|HSET order:id total| redis
  client -->|GET /orders/id| api
  api -->|HGETALL order:id| redis
```
| Composant | Code | Rôle |
|---|---|---|
| `api` | `api/app.py` | Valide une commande, la met dans la file, expose son état. Sondes `/health` et `/ready`. |
| `worker` | `worker/worker.py` | Service métier : calcule le total TTC (`VAT_RATE`, 20 % par défaut) et écrit le résultat. |
| `redis` | image officielle | File de travail et stockage des résultats. **Sans persistance** : les commandes sont jetables. |

Le découplage par file explique pourquoi `api` peut répondre `202 Accepted` tout de suite : le calcul est
fait ensuite par le `worker`. Si le worker est arrêté, les commandes restent `pending` jusqu'à son retour.

## Pourquoi ces choix
- **Python + Flask + gunicorn** : petit, lisible, images légères. Le quota par environnement n'autorise que
  512 Mi de mémoire au total, application `whoami` comprise.
- **Utilisateur non-root (65532)** dans les images : le cluster impose `runAsNonRoot`.
- **Aucun secret** : l'application n'en utilise pas. Redis n'est joignable que depuis son namespace
  (NetworkPolicy du dépôt GitOps).
- **Versions épinglées** dans les `requirements*.txt` : un build doit être reproductible.

## Limites assumées
- Redis sans volume : un redémarrage perd les commandes en cours. Acceptable pour une démonstration, pas pour
  un vrai service.
- Un seul réplica de chaque composant : un VPS unique ne démontre pas la haute disponibilité.
- `GET /version` renvoie `dev` tant que la version n'est pas injectée dans le déploiement.
