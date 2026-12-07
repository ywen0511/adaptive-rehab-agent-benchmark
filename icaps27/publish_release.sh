#!/usr/bin/env bash
# Publish reviewed public assets from one flat folder. Run after pushing the report commit.
set -euo pipefail
repo=ywen0511/adaptive-rehab-agent-benchmark
branch=results/icaps27-budgeted-replanning
tag=${RUN_ID:?Set RUN_ID to the unique icaps27- identifier}
assets=${PUBLIC_ASSETS:?Set PUBLIC_ASSETS to the reviewed public asset directory}
[[ "$tag" =~ ^icaps27-[a-z0-9][a-z0-9-]*$ ]]
report="reports/runs/$tag"
commit=$(git rev-parse "${REPORT_COMMIT:-HEAD}^{commit}")
git merge-base --is-ancestor "$commit" "origin/$branch"
expected=$(mktemp)
trap 'rm -f "$expected"' EXIT
git show "$commit:$report/RELEASE_SHA256SUMS" > "$expected"
test -s "$expected"
# Use simple flat filenames so they are also valid, unambiguous release asset names.
names=()
while read -r hash name extra; do
    [[ "$hash" =~ ^[a-f0-9]{64}$ && "$name" =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*$ && -z "$extra" ]]
    [[ -f "$assets/$name" && ! -L "$assets/$name" ]]
    names+=("$name")
done < "$expected"
(cd "$assets" && sha256sum --strict -c "$expected")
[[ "$(gh repo view "$repo" --json visibility --jq .visibility)" == PUBLIC ]]
if [[ -n "$(git ls-remote --tags origin "refs/tags/$tag")" ]]; then
    [[ "$(gh api "repos/$repo/commits/$tag" --jq .sha)" == "$commit" ]]
fi
if ! gh release view "$tag" --repo "$repo" >/dev/null 2>&1; then
    gh release create "$tag" --repo "$repo" --target "$commit" --draft --latest=false \
        --title "$tag" --notes "Report and checksums: https://github.com/$repo/tree/$commit/$report"
fi
existing=$(gh release view "$tag" --repo "$repo" --json assets --jq '.assets[].name')
draft=$(gh release view "$tag" --repo "$repo" --json isDraft --jq .isDraft)
target=$(gh release view "$tag" --repo "$repo" --json targetCommitish --jq .targetCommitish)
if [[ "$draft" == true ]]; then [[ "$target" == "$commit" ]]; fi
# Reject an unexpected asset before exposing a draft.
while IFS= read -r name; do
    [[ -z "$name" ]] || printf '%s\n' "${names[@]}" | grep -Fxq -- "$name" || exit 1
done <<< "$existing"
for name in "${names[@]}"; do
    if ! grep -Fxq -- "$name" <<< "$existing"; then
        [[ "$draft" == true ]]
        gh release upload "$tag" "$assets/$name" --repo "$repo"
    fi
    # Stream the remote asset into the hash rather than creating a second local archive.
    id=$(gh api --paginate "repos/$repo/releases/$(gh release view "$tag" --repo "$repo" --json databaseId --jq .databaseId)/assets" \
        --jq ".[] | select(.name == \"$name\") | .id")
    [[ "$id" =~ ^[0-9]+$ ]]
    actual=$(gh api "repos/$repo/releases/assets/$id" -H 'Accept: application/octet-stream' | sha256sum)
    wanted=$(awk -v n="$name" '$2 == n {print $1}' "$expected")
    [[ "${actual%% *}" == "$wanted" ]]
done
if [[ "$draft" == true ]]; then gh release edit "$tag" --repo "$repo" --draft=false --latest=false; fi
[[ "$(gh api "repos/$repo/commits/$tag" --jq .sha)" == "$commit" ]]
gh release view "$tag" --repo "$repo" --json url --jq .url
