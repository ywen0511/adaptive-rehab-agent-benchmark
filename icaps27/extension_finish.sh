#!/usr/bin/env bash
# Final dependent job: recompute, archive, publish branch and stream-verify Release assets.
set -euo pipefail
export RESULTS_BRANCH=results/icaps27-replanning-extension
export RUN_ID=${RUN_ID:?Set a unique lowercase icaps27- tag}
export RELEASE_ASSETS=${RELEASE_ASSETS:?Set a dedicated artifact directory outside Git}
run=${1:?Supply run directory}; report="reports/runs/$RUN_ID"
cpu=${CPU_PY:-.venv/bin/python}
# Exact replay must use the numerical library that produced the worker records (record hashes include
# float sums that differ in the last bit across numpy releases); default to the CPU interpreter.
reduce_py=${REDUCE_PY:-$cpu}
[[ "$(git branch --show-current)" == "$RESULTS_BRANCH" ]]
test -s "$report/FINAL_REPORT.md"
test -s "$report/RESTORE.md"
test -s "$report/COMMANDS.md"
test -s "$report/TEST_OUTPUT.txt"
test -s paper/main.pdf
test -s paper/supplement.pdf
# Resume a sealed publication without regenerating archives or changing the tagged commit.
if git cat-file -e "HEAD:$report/RELEASE_SHA256SUMS" 2>/dev/null; then
    "$cpu" -m icaps27.deliver "$report" --verify
    git push origin "HEAD:refs/heads/$RESULTS_BRANCH"
    git fetch origin "refs/heads/$RESULTS_BRANCH:refs/remotes/origin/$RESULTS_BRANCH"
    export REPORT_COMMIT
    REPORT_COMMIT=$(git log -1 --format=%H -- "$report/RELEASE_SHA256SUMS")
    exec bash icaps27/publish_release.sh
fi
if [[ ! -s "$run/summary/host_cpu_comparison.json" ]]; then
    "$cpu" -m icaps27.extension_gpu crosscheck --run "$run"
fi
"$cpu" -c 'import json,sys; assert all(x["passed"] for x in json.load(open(sys.argv[1])).values())' "$run/summary/host_cpu_comparison.json"
"$reduce_py" -m icaps27.extension_gpu reduce --run "$run"
"$cpu" -m icaps27.extension_gpu package --run "$run" --report "$report" --assets "$RELEASE_ASSETS"
# Keep the committed bytes identical to their published digests on all hosts.
"$cpu" -c 'import pathlib,sys; [(p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n"))) for p in pathlib.Path(sys.argv[1]).rglob("*.csv")]' "$report"
"$cpu" -m icaps27.deliver "$report" --write
"$cpu" -m icaps27.deliver "$report" --verify
git add -- "$report" ICAPS27_REPLANNING_EXTENSION_HANDOFF.md
# The agent explicitly stages the revised TeX, PDFs, plot sources and any driver fixes first.
git diff --cached --check
if ! git diff --cached --quiet; then git commit -m "Deliver H1 paired reviewer extension $RUN_ID"; fi
git push origin "HEAD:refs/heads/$RESULTS_BRANCH"
git fetch origin "refs/heads/$RESULTS_BRANCH:refs/remotes/origin/$RESULTS_BRANCH"
# On retry, reuse the committed report rather than blindly creating a new tag.
export REPORT_COMMIT
REPORT_COMMIT=$(git log -1 --format=%H -- "$report/RELEASE_SHA256SUMS")
bash icaps27/publish_release.sh
