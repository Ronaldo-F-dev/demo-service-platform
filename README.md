# demo-service-platform

Application de démonstration du parcours DevOps Senior (Projet 3). Elle sert de source pour la chaîne
GitHub Actions -> GHCR -> Argo CD -> K3s ; sa configuration de déploiement vit dans `vps-platform-gitops`.

## Composants
| Composant | Rôle | Image |
|---|---|---|
| `api` | API HTTP : reçoit une commande, expose son état | `ghcr.io/ronaldo-f-dev/demo-api` |
| `worker` | Service métier : calcule le total TTC d'une commande | `ghcr.io/ronaldo-f-dev/demo-worker` |
| `redis` | File de travail et stockage des résultats | image officielle, épinglée |

Flux : `POST /orders` -> file Redis -> `worker` -> résultat lu via `GET /orders/<id>`.

## Lancer en local
```bash
docker compose up --build
curl -s -XPOST localhost:8080/orders -H 'content-type: application/json' -d '{"items":[{"price":10,"qty":2}]}'
curl -s localhost:8080/orders/<id>
```

## Tests
```bash
pip install -r api/requirements-dev.txt -r worker/requirements-dev.txt
pytest api worker
```

## Documentation
- `docs/architecture.md` : composants, flux et limites
- `docs/ci.md` : pipeline GitHub Actions, jetons, dépannage
