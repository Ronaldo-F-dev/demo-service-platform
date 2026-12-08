# Intégration continue et livraison

Fichier : `.github/workflows/ci.yml`. Principe : **la CI fabrique et publie, elle ne déploie pas.**

## Les trois jobs
```mermaid
flowchart LR
  push[push / pull request] --> test
  test -->|main seulement| publish
  publish --> propose[propose-release]
  publish -->|image + digest| ghcr[(GHCR)]
  propose -->|pull request| cfg[(vps-platform-gitops)]
```
| Job | Quand | Ce qu'il fait |
|---|---|---|
| `test` | pull request et push | installe les dépendances, lance `pytest api` puis `pytest worker`. Un test rouge arrête tout. |
| `publish` | push sur `main` | construit `api` et `worker`, les pousse dans GHCR avec le tag `sha-<7 premiers caractères du commit>` et récupère le **digest**. |
| `propose-release` | après `publish` | ouvre une pull request sur `vps-platform-gitops` qui met le tag et le digest dans l'overlay **dev**. |

## Pourquoi un tag ET un digest
Un tag peut être déplacé ; un digest (`sha256:...`) identifie le contenu exact de l'image. Le tag rend la
version lisible, le digest la rend **immuable et traçable**. `latest` n'est jamais utilisé.

## Pourquoi une pull request et pas un déploiement direct
- La CI n'a **aucun accès au cluster** et aucun kubeconfig n'est stocké dans GitHub.
- Argo CD, dans le cluster, tire la configuration depuis Git (modèle pull).
- Chaque version déployée est un commit relu : historique lisible, rollback par `git revert`.

## Secrets et permissions
| Élément | Usage | Portée |
|---|---|---|
| `GITHUB_TOKEN` (automatique) | publier dans GHCR | `packages: write`, seulement dans le job `publish` |
| `CONFIG_REPO_TOKEN` (à créer) | pousser une branche et ouvrir la PR | PAT fin, `vps-platform-gitops` uniquement, contenu + pull requests, expire (à renouveler) |

Les permissions par défaut du workflow sont en lecture seule (`contents: read`).

## Que faire si ça échoue
| Symptôme | Cause probable | Action |
|---|---|---|
| `test` rouge | un test casse | lire la trace du job ; corriger puis repousser |
| `publish` rouge | Dockerfile ou GHCR | lire l'étape de build ; vérifier `packages: write` |
| `propose-release` code 128 | `CONFIG_REPO_TOKEN` absent ou expiré | recréer le jeton (voir `vps-platform-infra/docs/projet3-guide.md`) |
| PR déjà ouverte pour ce tag | relance d'un run | fermer l'ancienne PR |

## À durcir au Projet 4
Épingler les actions par SHA de commit, signer les images, générer une SBOM, scanner les vulnérabilités.
