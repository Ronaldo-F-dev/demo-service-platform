#!/usr/bin/env bash
# Ouvre une pull request sur vps-platform-gitops : nouveau tag + digest de l'image pour l'overlay dev.
# Variables : GH_TOKEN, VERSION, API_DIGEST, WORKER_DIGEST. Ne touche jamais au cluster.
set -euo pipefail

repo="Ronaldo-F-dev/vps-platform-gitops"
overlay="apps/demo/overlays/dev/kustomization.yaml"
branch="release/dev-${VERSION}"

git clone --depth 1 "https://x-access-token:${GH_TOKEN}@github.com/${repo}.git" config
cd config
git config user.name "demo-service-platform CI"
git config user.email "ci@users.noreply.github.com"
git checkout -b "${branch}"

VERSION="${VERSION}" API_DIGEST="${API_DIGEST}" WORKER_DIGEST="${WORKER_DIGEST}" yq -i '
  (.images[] | select(.name == "demo-api")).newTag = strenv(VERSION) |
  (.images[] | select(.name == "demo-api")).digest = strenv(API_DIGEST) |
  (.images[] | select(.name == "demo-worker")).newTag = strenv(VERSION) |
  (.images[] | select(.name == "demo-worker")).digest = strenv(WORKER_DIGEST)
' "${overlay}"

git add "${overlay}"
git commit -m "chore(dev): release demo ${VERSION}"
git push origin "${branch}"
gh pr create --repo "${repo}" --head "${branch}" --base main \
  --title "chore(dev): release demo ${VERSION}" \
  --body "Image publiée par la CI : tag \`${VERSION}\`, digests \`${API_DIGEST}\` (api) et \`${WORKER_DIGEST}\` (worker)."
